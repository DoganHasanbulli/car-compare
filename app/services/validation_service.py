"""
Araç verilerinin fiziksel, teknik ve KKTC piyasa mantığına uygunluğunu denetleyen
izole doğrulama (Sanity Check) katmanı.
"""

VALID_TRIMS = ("Normal", "Hybrid", "GT / Sport")
VALID_SEVERITIES = ("Düşük", "Orta", "Yüksek")


def validate_car_payload(payload: dict) -> dict:
    """
    Yeni araç kaydı öncesinde tüm alanları doğrular ve fiziksel tutarsızlıkları engeller.
    Hatalı veya imkansız bir veri varsa açıklayıcı Türkçe ValueError fırlatır.
    """
    brand = str(payload.get("brand", "")).strip()
    model = str(payload.get("model", "")).strip()
    trim_type = str(payload.get("trim_type", "Normal")).strip() or "Normal"
    generation_code = str(payload.get("generation_code", "")).strip()[:40]

    if len(brand) < 2 or len(brand) > 50:
        raise ValueError("Marka adı 2 ile 50 karakter arasında olmalıdır.")
    if len(model) < 1 or len(model) > 120:
        raise ValueError("Model adı 1 ile 120 karakter arasında olmalıdır.")
    if trim_type not in VALID_TRIMS:
        trim_type = "Normal"

    # Sayısal dönüşüm kontrolü
    try:
        year = int(payload["year"])
        horsepower = int(round(float(payload["horsepower"])))
        top_speed = int(round(float(payload["top_speed"])))
        zero_to_hundred = round(float(payload["zero_to_hundred"]), 1)
        fuel_consumption = round(float(payload["fuel_consumption"]), 1)
        price = int(round(float(payload["price"])))
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("Tüm teknik veriler (yıl, HP, hız, 0-100, yakıt, fiyat) geçerli sayısal değer olmalıdır.") from exc

    # 1. Temel alt/üst sınır kontrolleri
    if not (1990 <= year <= 2030):
        raise ValueError("Üretim yılı 1990 ile 2030 arasında olmalıdır.")
    if not (45 <= horsepower <= 1500):
        raise ValueError("Motor gücü 45 HP ile 1500 HP arasında olmalıdır.")
    if not (120 <= top_speed <= 420):
        raise ValueError("Maksimum hız 120 km/s ile 420 km/s arasında olmalıdır.")
    if not (1.8 <= zero_to_hundred <= 25.0):
        raise ValueError("0-100 km/s hızlanma süresi 1.8 sn ile 25.0 sn arasında olmalıdır.")
    if not (1.0 <= fuel_consumption <= 28.0):
        raise ValueError("Yakıt tüketimi 1.0 L ile 28.0 L / 100 km arasında olmalıdır.")
    if not (2000 <= price <= 450000):
        raise ValueError("KKTC piyasa fiyatı £2.000 ile £450.000 arasında olmalıdır.")

    # 2. Fiziksel ve piyasa tutarlılık kontrolleri (Sanity Check)
    if horsepower <= 115 and zero_to_hundred < 7.5:
        raise ValueError(
            f"Tutarsız veri: {horsepower} HP gücündeki bir aracın 0-100 hızlanması {zero_to_hundred} sn olamaz."
        )
    if horsepower <= 115 and top_speed > 215:
        raise ValueError(
            f"Tutarsız veri: {horsepower} HP gücündeki bir aracın maksimum hızı {top_speed} km/s olamaz."
        )
    if horsepower >= 300 and zero_to_hundred > 10.5:
        raise ValueError(
            f"Tutarsız veri: {horsepower} HP gücündeki bir aracın 0-100 süresi {zero_to_hundred} sn olamaz."
        )
    if horsepower >= 250 and top_speed < 185:
        raise ValueError(
            f"Tutarsız veri: {horsepower} HP gücündeki bir aracın maksimum hızı {top_speed} km/s olamaz."
        )
    if year >= 2020 and price < 5500:
        raise ValueError(
            f"Tutarsız KKTC fiyatı: {year} model bir araç için £{price:,} piyasa gerçekleriyle uyuşmuyor."
        )
    if trim_type == "Hybrid" and fuel_consumption > 12.5:
        raise ValueError(
            f"Tutarsız hibrit verisi: Hibrit bir aracın yakıt tüketimi {fuel_consumption} L/100km olamaz."
        )

    # 3. Kronik sorunların temizlenmesi ve subjektif/uydurma yorumların ayıklanması
    subjective_banned = (
        "arka koltuk dar", "bagaj küçük", "bagaj dar", "sert süspansiyon",
        "multimedya eski", "ekran eski", "plastik kalitesi", "iç mekan dar",
        "ses yalıtımı", "şarj altyapısı", "yedek parça bekleme", "touchpad",
        "run-flat", "yaprak yay", "arka yaşam alanı",
    )
    clean_issues = []
    raw_issues = payload.get("chronic_issues", [])
    if isinstance(raw_issues, list):
        for item in raw_issues[:5]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title", "")).strip()[:120]
            desc = str(item.get("description", "")).strip()[:400]
            sev = str(item.get("severity", "Orta")).strip()
            if sev not in VALID_SEVERITIES:
                sev = "Orta"
            combined_l = f"{title} {desc}".lower()
            if any(bad in combined_l for bad in subjective_banned):
                continue
            if title and desc:
                clean_issues.append({"title": title, "description": desc, "severity": sev})

    return {
        "brand": brand,
        "model": model,
        "trim_type": trim_type,
        "generation_code": generation_code,
        "year": year,
        "horsepower": horsepower,
        "top_speed": top_speed,
        "zero_to_hundred": zero_to_hundred,
        "fuel_consumption": fuel_consumption,
        "price": price,
        "selected_image_url": str(payload.get("selected_image_url", "")).strip(),
        "image_search_query": str(payload.get("image_search_query", "")).strip(),
        "chronic_issues": clean_issues,
    }


def validate_report_payload(payload: dict) -> dict:
    """Kullanıcıdan gelen hata veya fiyat güncelleme bildirimini doğrular."""
    valid_types = ("fiyat", "teknik", "fotograf", "kronik")
    report_type = str(payload.get("report_type", "fiyat")).strip().lower()
    if report_type not in valid_types:
        report_type = "fiyat"

    message = str(payload.get("message", "")).strip()
    if len(message) < 5 or len(message) > 500:
        raise ValueError("Bildirim açıklaması 5 ile 500 karakter arasında olmalıdır.")

    suggested_price = None
    raw_price = payload.get("suggested_price")
    if raw_price not in (None, ""):
        try:
            suggested_price = int(raw_price)
        except (TypeError, ValueError) as exc:
            raise ValueError("Önerilen fiyat geçerli bir sayı olmalıdır.") from exc
        if not (2000 <= suggested_price <= 450000):
            raise ValueError("Önerilen KKTC fiyatı £2.000 ile £450.000 arasında olmalıdır.")

    return {
        "report_type": report_type,
        "message": message,
        "suggested_price": suggested_price,
    }
