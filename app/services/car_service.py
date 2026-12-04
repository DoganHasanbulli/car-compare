from sqlalchemy import or_
from app.models.car import Car


def get_all_cars(
    search_query: str = "",
    brand_filter: str = "",
    year_filter: int | None = None,
    trim_filter: str = "",
) -> list[dict]:
    """
    Tüm araçları listeler; arama metni, marka, model yılı ve versiyon tipine
    (Normal / Hybrid / GT / Sport) göre filtreler.
    """
    # Katalogda yalnızca yönetici/AI onaylı araçlar listelenir
    query = Car.query.filter(Car.status == "approved")

    # Marka filtresi
    if brand_filter:
        query = query.filter(Car.brand.ilike(brand_filter.strip()))

    # Yıl filtresi
    if year_filter:
        query = query.filter(Car.year == year_filter)

    # Versiyon tipi filtresi (Normal / Hybrid / GT / Sport)
    if trim_filter:
        query = query.filter(Car.trim_type == trim_filter.strip())

    # Serbest arama metni (marka, model, versiyon tipi veya yıl)
    if search_query:
        cleaned = search_query.strip()
        pattern = f"%{cleaned}%"
        filters = [
            Car.brand.ilike(pattern),
            Car.model.ilike(pattern),
            Car.trim_type.ilike(pattern),
        ]
        if cleaned.isdigit():
            filters.append(Car.year == int(cleaned))
        query = query.filter(or_(*filters))

    # Araçları marka, model ve en yeni yıl üstte olacak şekilde sıralar
    cars = query.order_by(Car.brand.asc(), Car.model.asc(), Car.year.desc()).all()
    return [car.to_dict() for car in cars]


def get_all_brands() -> list[str]:
    """Veritabanındaki benzersiz araç markalarını alfabetik liste olarak döndürür."""
    brands = Car.query.filter(Car.status == "approved").with_entities(Car.brand).distinct().order_by(Car.brand.asc()).all()
    return [b[0] for b in brands]


def get_all_years() -> list[int]:
    """Veritabanındaki benzersiz üretim yıllarını yeniden eskiye sıralı döndürür."""
    years = Car.query.filter(Car.status == "approved").with_entities(Car.year).distinct().order_by(Car.year.desc()).all()
    return [y[0] for y in years]


def _clamp_percent(value: float) -> int:
    """Bar doluluk yüzdesini görsel okunabilirlik için 18 ile 100 arasında sınırlar."""
    return max(18, min(100, round(value)))


def _build_comparison_summary(
    car_dicts: list[dict],
    stat_bars: dict[str, dict],
    winner_counts: dict[str, int],
) -> dict:
    """
    Karşılaştırılan araçlar için genel kazananı, performans liderini,
    ekonomi/bütçe liderini ve otomatik Türkçe karar özetini üretir.
    """
    # Genel puana, eşitlikte kategori galibiyetine ve bütçeye göre lideri seçer
    ranked_overall = sorted(
        car_dicts,
        key=lambda c: (
            stat_bars[str(c["id"])]["overall"],
            winner_counts[str(c["id"])],
            -c["price"],
        ),
        reverse=True,
    )
    overall_winner = ranked_overall[0]
    overall_id = str(overall_winner["id"])

    # Performans lideri (HP + Maksimum Hız + 0-100 ortalaması)
    perf_leader = max(
        car_dicts,
        key=lambda c: (
            stat_bars[str(c["id"])]["horsepower"]
            + stat_bars[str(c["id"])]["top_speed"]
            + stat_bars[str(c["id"])]["zero_to_hundred"]
        ),
    )

    # Ekonomi & Bütçe lideri (Yakıt + KKTC Bütçe ortalaması)
    eco_leader = max(
        car_dicts,
        key=lambda c: (
            stat_bars[str(c["id"])]["fuel_consumption"]
            + stat_bars[str(c["id"])]["price"]
        ),
    )

    # Karşılaştırma sonucunu özetleyen anlaşılır Türkçe değerlendirme metni
    if perf_leader["id"] == eco_leader["id"]:
        verdict_text = (
            f"{overall_winner['full_name']}, hem performans hem de yakıt/bütçe dengesinde "
            f"rakiplerinin önüne geçerek bu karşılaştırmanın açık ara lideri oldu."
        )
    else:
        verdict_text = (
            f"Genel dengede {overall_winner['full_name']} öne çıkıyor. "
            f"Sürüş performansı ve güç önceliğinse {perf_leader['full_name']}, "
            f"daha düşük yakıt tüketimi ve bütçe avantajı arıyorsan {eco_leader['full_name']} daha mantıklı bir tercih."
        )

    return {
        "overall_winner_id": overall_winner["id"],
        "overall_winner_name": overall_winner["full_name"],
        "overall_winner_score": stat_bars[overall_id]["overall"],
        "overall_winner_wins": winner_counts[overall_id],
        "total_metrics": 5,
        "performance_leader": {
            "id": perf_leader["id"],
            "name": perf_leader["full_name"],
            "detail": f"{perf_leader['horsepower']} HP • 0-100: {perf_leader['zero_to_hundred']} sn",
        },
        "economy_leader": {
            "id": eco_leader["id"],
            "name": eco_leader["full_name"],
            "detail": f"{eco_leader['fuel_consumption']} L/100km • £{eco_leader['price']:,}",
        },
        "verdict_text": verdict_text,
    }


def compare_cars_by_ids(car_ids: list[int]) -> dict:
    """
    Seçilen araç ID'lerini veritabanından çeker; her teknik metrik için
    en iyi (kazanan) değeri, bar yüzdelerini ve genel sonuç özetini döndürür.
    """
    if not car_ids:
        return {"cars": [], "highlights": {}, "stat_bars": {}, "winner_counts": {}, "summary": {}}

    cars = Car.query.filter(Car.id.in_(car_ids)).all()
    car_dicts = [car.to_dict() for car in cars]

    # Kullanıcının seçtiği sırayı korumak için sıralama yapar
    order_map = {cid: idx for idx, cid in enumerate(car_ids)}
    car_dicts.sort(key=lambda c: order_map.get(c["id"], 999))

    if len(car_dicts) < 2:
        return {"cars": car_dicts, "highlights": {}, "stat_bars": {}, "winner_counts": {}, "summary": {}}

    # Her kriter için en avantajlı değeri hesaplar
    max_hp = max(c["horsepower"] for c in car_dicts)
    max_speed = max(c["top_speed"] for c in car_dicts)
    min_zero_100 = min(c["zero_to_hundred"] for c in car_dicts)
    min_fuel = min(c["fuel_consumption"] for c in car_dicts)
    min_price = min(c["price"] for c in car_dicts)

    highlights = {
        "horsepower": max_hp,
        "top_speed": max_speed,
        "zero_to_hundred": min_zero_100,
        "fuel_consumption": min_fuel,
        "price": min_price,
    }

    # Her araç için tüm metriklerin bar doluluk yüzdesini (0-100) ve genel puanı hesaplar
    stat_bars = {}
    winner_counts = {}

    for car in car_dicts:
        cid = str(car["id"])

        hp_pct = _clamp_percent((car["horsepower"] / max_hp) * 100)
        speed_pct = _clamp_percent((car["top_speed"] / max_speed) * 100)
        accel_pct = _clamp_percent((min_zero_100 / car["zero_to_hundred"]) * 100)
        fuel_pct = _clamp_percent((min_fuel / car["fuel_consumption"]) * 100)
        price_pct = _clamp_percent((min_price / car["price"]) * 100)

        overall_score = round((hp_pct + speed_pct + accel_pct + fuel_pct + price_pct) / 5)

        stat_bars[cid] = {
            "horsepower": hp_pct,
            "top_speed": speed_pct,
            "zero_to_hundred": accel_pct,
            "fuel_consumption": fuel_pct,
            "price": price_pct,
            "overall": overall_score,
        }

        winner_counts[cid] = sum(1 for key, best_val in highlights.items() if car[key] == best_val)

    summary = _build_comparison_summary(car_dicts, stat_bars, winner_counts)

    return {
        "cars": car_dicts,
        "highlights": highlights,
        "stat_bars": stat_bars,
        "winner_counts": winner_counts,
        "summary": summary,
    }


def get_car_by_id(car_id: int) -> Car | None:
    """ID'ye göre tek bir araç model nesnesi döndürür."""
    return Car.query.get(car_id)


def get_car_by_image_slug(slug_key: str) -> Car | None:
    """Görsel rotası (/car-image/<slug_key>) ile eşleşen araç kaydını döndürür."""
    return Car.query.filter_by(image_url=f"/car-image/{slug_key}").first()


def create_car(
    payload: dict,
    is_admin: bool = False,
    ai_auto_mode: bool = False,
) -> dict:
    """
    Yeni bir aracı Mantık & Fizik Doğrulama Kalkanından (validation_service) geçirerek,
    doğrulanmış fotoğrafı ve kronik sorunlarıyla birlikte veritabanına kaydeder.
    - Admin eklerse doğrudan 'approved' + 'official' yayınlanır.
    - Sıfır girişli AI Otomatik Ekleme ile gelirse ve AUTO_APPROVE_AI_CARS açıksa 'approved' + 'ai_verified' yayınlanır.
    - Topluluk manuel eklerse yanlış bilgiyi önlemek için 'pending' (Onay Kuyruğu) durumuna alınır.
    """
    from flask import current_app
    from app import db
    from app.models.car import ChronicIssue
    from app.services.image_service import slugify_car, build_generation_slug_key, save_custom_car_image, ensure_car_image
    from app.services.validation_service import validate_car_payload

    # 1. Mantık ve fizik sınırlarını denetler (imkansız değerleri reddeder)
    clean = validate_car_payload(payload)

    # 2. Aynı marka, model ve yıl tekrar eklenemez
    duplicate = Car.query.filter(
        Car.brand.ilike(clean["brand"]),
        Car.model.ilike(clean["model"]),
        Car.year == clean["year"],
    ).first()
    if duplicate:
        raise ValueError(f"{clean['brand']} {clean['model']} ({clean['year']}) zaten sistemde kayıtlı.")

    base_new_slug = slugify_car(clean["brand"], clean["model"], clean["year"]).rsplit("-", 1)[0]
    slug_key = build_generation_slug_key(base_new_slug, clean["generation_code"], clean["year"])

    # 3. Fotoğraf indirme ve doğrulama
    saved = False
    if clean["selected_image_url"]:
        saved = save_custom_car_image(slug_key, clean["selected_image_url"])

    if not saved:
        ensure_car_image(
            slug_key=slug_key,
            brand=clean["brand"],
            model=clean["model"],
            year=clean["year"],
            trim_type=clean["trim_type"],
            generation_code=clean["generation_code"],
            custom_query=clean["image_search_query"],
        )

    # 4. Yayın durumu ve kaynak etiketi belirlenir
    auto_approve_ai = current_app.config.get("AUTO_APPROVE_AI_CARS", True)
    if is_admin:
        status, source = "approved", "official"
    elif ai_auto_mode and auto_approve_ai:
        status, source = "approved", "ai_verified"
    else:
        status, source = "pending", "community"

    issue_models = [
        ChronicIssue(title=i["title"], description=i["description"], severity=i["severity"])
        for i in clean["chronic_issues"]
    ]

    new_car = Car(
        brand=clean["brand"],
        model=clean["model"],
        trim_type=clean["trim_type"],
        generation_code=clean["generation_code"],
        year=clean["year"],
        horsepower=clean["horsepower"],
        top_speed=clean["top_speed"],
        zero_to_hundred=clean["zero_to_hundred"],
        fuel_consumption=clean["fuel_consumption"],
        price=clean["price"],
        image_url=f"/car-image/{slug_key}",
        status=status,
        source=source,
        chronic_issues=issue_models,
    )

    db.session.add(new_car)
    db.session.commit()
    return new_car.to_dict()


def create_car_with_ai_only(brand: str, model: str, year: int, is_admin: bool = False) -> tuple[dict, str]:
    """
    Kullanıcı hiçbir teknik bilgi veya fotoğraf girmeden sadece Marka, Model ve Yıl vererek
    Groq/Gemini AI + Kasa Kodu doğrulamalı Wikimedia motoruyla aracı tek seferde ekler.
    """
    from app.clients.ai_car_client import generate_car_profile_with_provider
    from app.services.image_service import get_image_candidates_for_car

    brand_clean = brand.strip()
    model_clean = model.strip()
    if not brand_clean or not model_clean or not (1990 <= year <= 2030):
        raise ValueError("Lütfen geçerli bir marka, model ve üretim yılı (1990-2030) girin.")

    # Aynı araç zaten varsa AI kotası harcamadan hemen uyarır
    duplicate = Car.query.filter(
        Car.brand.ilike(brand_clean),
        Car.model.ilike(model_clean),
        Car.year == year,
    ).first()
    if duplicate:
        raise ValueError(f"{brand_clean} {model_clean} ({year}) zaten katalogda kayıtlı.")

    profile, provider = generate_car_profile_with_provider(brand_clean, model_clean, year)
    if not profile:
        raise RuntimeError(
            "AI servisi şu an yanıt vermiyor veya API anahtarı tanımlı değil. "
            "Lütfen .env dosyasına ücretsiz GROQ_API_KEY (veya GEMINI_API_KEY) ekleyin."
        )

    # Kullanıcıdan gelen marka/model/yıl adını korur, teknik alanları AI'dan alır
    profile["brand"] = brand_clean
    profile["model"] = model_clean
    profile["year"] = year

    # En yüksek puanlı doğrulanmış fotoğrafı otomatik seçer
    candidates = get_image_candidates_for_car(
        brand=brand_clean,
        model=model_clean,
        year=year,
        trim_type=profile.get("trim_type", "Normal"),
        generation_code=profile.get("generation_code", ""),
        custom_query=profile.get("image_search_query", ""),
        limit=1,
    )
    if candidates:
        profile["selected_image_url"] = candidates[0]["url"]

    created = create_car(profile, is_admin=is_admin, ai_auto_mode=True)
    return created, provider


def submit_car_report(car_id: int, payload: dict) -> dict:
    """Bir araç için topluluk hata veya KKTC fiyat güncelleme bildirimi kaydeder."""
    from app import db
    from app.models.car import CarReport
    from app.services.validation_service import validate_report_payload

    car = Car.query.get(car_id)
    if not car:
        raise LookupError("Bildirilmek istenen araç bulunamadı.")

    clean = validate_report_payload(payload)
    report = CarReport(
        car_id=car.id,
        report_type=clean["report_type"],
        message=clean["message"],
        suggested_price=clean["suggested_price"],
        status="open",
    )
    db.session.add(report)
    db.session.commit()
    return report.to_dict()


def _group_car_dicts_by_model(car_dicts: list[dict]) -> list[dict]:
    """
    Aynı marka ve modelin farklı üretim yıllarını tek bir model kartı altında gruplar.
    Böylece katalogda yüzlerce tekrar eden kart yerine her model için tek şık kart gösterilir.
    """
    grouped: dict[tuple[str, str], list[dict]] = {}
    for car in car_dicts:
        key = (car["brand"], car["model"])
        grouped.setdefault(key, []).append(car)

    result: list[dict] = []
    for (brand, model), variants in grouped.items():
        # Yılları en yeniden en eskiye sıralar; kart varsayılan olarak en güncel yılı gösterir
        variants.sort(key=lambda c: c["year"], reverse=True)
        latest = variants[0]
        min_price = min(v["price"] for v in variants)
        max_price = max(v["price"] for v in variants)
        result.append({
            "group_key": f"{brand}::{model}",
            "brand": brand,
            "model": model,
            "trim_type": latest["trim_type"],
            "latest_year": latest["year"],
            "min_year": variants[-1]["year"],
            "min_price": min_price,
            "max_price": max_price,
            "default_car": latest,
            "years": variants,
        })

    # Modelleri marka ve model adına göre düzenli sıralar
    result.sort(key=lambda g: (g["brand"], g["model"]))
    return result


def get_grouped_models(
    search_query: str = "",
    brand_filter: str = "",
    trim_filter: str = "",
    max_price: int | None = None,
) -> list[dict]:
    """Filtrelenmiş araçları model bazlı tek kart yapısında (tüm yılları içinde) döndürür."""
    cars = get_all_cars(
        search_query=search_query,
        brand_filter=brand_filter,
        trim_filter=trim_filter,
    )
    if max_price is not None:
        cars = [c for c in cars if c["price"] <= max_price]
    return _group_car_dicts_by_model(cars)


def get_brand_summaries() -> list[dict]:
    """
    Aşamalı 'Marka -> Model -> Yıl' görünümü için her markanın model sayısını,
    başlangıç KKTC fiyatını ve örnek görselini hesaplar.
    """
    all_groups = get_grouped_models()
    by_brand: dict[str, list[dict]] = {}
    for grp in all_groups:
        by_brand.setdefault(grp["brand"], []).append(grp)

    summaries: list[dict] = []
    for brand in sorted(by_brand.keys()):
        models = by_brand[brand]
        min_price = min(m["min_price"] for m in models)
        trims = sorted({m["trim_type"] for m in models})
        sample_img = models[0]["default_car"]["image_url"]
        summaries.append({
            "brand": brand,
            "model_count": len(models),
            "min_price": min_price,
            "trims": trims,
            "sample_image": sample_img,
        })
    return summaries


def _find_car_id_by_keywords(groups: list[dict], brand: str, keyword: str) -> int | None:
    """Hazır KKTC düelloları için marka ve model anahtar kelimesiyle en güncel araç ID'sini bulur."""
    kw = keyword.lower()
    for grp in groups:
        if grp["brand"].lower() == brand.lower() and kw in grp["model"].lower():
            return grp["default_car"]["id"]
    return None


def get_curated_collections() -> dict:
    """
    Göz yormayan Netflix tarzı yatay koleksiyon şeritlerini, marka özetlerini
    ve KKTC'de en çok merak edilen hazır düelloları döndürür.
    """
    all_groups = get_grouped_models()

    # 1. KKTC'de En Çok Tutulanlar (popüler modellerin öncelikli seçkisi)
    popular_keys = [
        ("Suzuki", "Swift"),
        ("Mazda", "Demio"),
        ("Toyota", "Vitz"),
        ("Honda", "Fit"),
        ("Nissan", "Note"),
        ("Toyota", "Aqua"),
        ("Volkswagen", "Golf"),
        ("BMW", "320i"),
        ("Mercedes-Benz", "C 200"),
        ("Hyundai", "Tucson"),
    ]
    popular_list: list[dict] = []
    seen_popular: set[str] = set()
    for p_brand, p_kw in popular_keys:
        for grp in all_groups:
            if grp["brand"] == p_brand and p_kw.lower() in grp["model"].lower():
                if grp["group_key"] not in seen_popular:
                    popular_list.append(grp)
                    seen_popular.add(grp["group_key"])
                    break

    # 2. £12.000 Altı Ekonomik Modeller (en uygun fiyatlı yılları öne çıkarır)
    budget_list = [g for g in all_groups if g["min_price"] <= 12000]
    budget_list.sort(key=lambda g: g["min_price"])

    # 3. En Az Yakan Hibritler
    hybrid_list = [g for g in all_groups if g["trim_type"] == "Hybrid"]
    hybrid_list.sort(key=lambda g: g["default_car"]["fuel_consumption"])

    # 4. GT & Performans Serisi
    sport_list = [g for g in all_groups if g["trim_type"] == "GT / Sport"]
    sport_list.sort(key=lambda g: g["default_car"]["horsepower"], reverse=True)

    # Hazır KKTC Düelloları (tek tıkla karşılaştırma açar)
    duel_specs = [
        ("Suzuki Swift vs Mazda Demio", ("Suzuki", "Swift"), ("Mazda", "Demio")),
        ("Toyota Vitz vs Honda Fit", ("Toyota", "Vitz"), ("Honda", "Fit")),
        ("VW Golf vs BMW 118i", ("Volkswagen", "Golf 1.5"), ("BMW", "118i")),
        ("Swift Sport vs Polo GTI", ("Suzuki", "Swift Sport"), ("Volkswagen", "Polo GTI")),
    ]
    quick_duels = []
    for label, (b1, k1), (b2, k2) in duel_specs:
        id1 = _find_car_id_by_keywords(all_groups, b1, k1)
        id2 = _find_car_id_by_keywords(all_groups, b2, k2)
        if id1 and id2:
            quick_duels.append({"label": label, "ids": [id1, id2]})

    collections = [
        {
            "id": "popular",
            "title": "KKTC'de En Çok Tutulanlar",
            "subtitle": "Kuzey Kıbrıs yollarının en popüler ve ikinci eli hızlı modelleri",
            "items": popular_list[:10],
        },
        {
            "id": "budget",
            "title": "£12.000 Altı Ekonomik Seçenekler",
            "subtitle": "Bütçe dostu, düşük bakım maliyetli şehir içi araçlar",
            "items": budget_list[:10],
        },
        {
            "id": "hybrid",
            "title": "En Az Yakan Hibritler",
            "subtitle": "Şehir içi yakıt tüketimini minimuma indiren hibrit modeller",
            "items": hybrid_list[:10],
        },
        {
            "id": "sport",
            "title": "GT & Performans Serisi",
            "subtitle": "Yüksek beygir gücü ve sportif sürüş karakteri arayanlar için",
            "items": sport_list[:10],
        },
    ]

    return {
        "total_models": len(all_groups),
        "collections": collections,
        "brands": get_brand_summaries(),
        "quick_duels": quick_duels,
    }


def recommend_cars(budget_tier: str, style: str, priority: str) -> list[dict]:
    """
    'Bana Uygun Arabayı Bul' 3 adımlı sihirbazı için tüm araçları puanlar ve
    kullanıcıya en uygun ilk 6 modeli gerekçesiyle birlikte döndürür.
    """
    # Bütçe aralığını belirler (GBP)
    budget_ranges = {
        "under_10k": (0, 10500),
        "10k_18k": (9500, 18500),
        "18k_30k": (17500, 30500),
        "over_30k": (29000, 999999),
        "any": (0, 999999),
    }
    min_b, max_b = budget_ranges.get(budget_tier, (0, 999999))

    suv_keywords = ("cx-", "vitara", "ignis", "jimny", "chr", "c-hr", "rav4", "hilux", "vezel", "cr-v", "juke", "qashqai", "tiguan", "x1", "gla", "tucson", "sportage", "q3", "evoque")
    city_keywords = ("swift", "demio", "vitz", "passo", "aqua", "yaris", "fit", "note", "march", "polo", "i10", "i20", "picanto", "baleno")

    all_groups = get_grouped_models()
    scored_results: list[tuple[float, dict, str]] = []

    for grp in all_groups:
        # Bütçe aralığına uyan en uygun yılı seçer (yoksa en yakın yılı alır)
        in_budget = [v for v in grp["years"] if min_b <= v["price"] <= max_b]
        if in_budget:
            chosen = in_budget[0]  # Bütçe içindeki en yeni yıl
            budget_score = 40.0
        else:
            # Bütçeye en yakın yılı bulup uzaklığa göre puan kırar
            chosen = min(grp["years"], key=lambda v: min(abs(v["price"] - min_b), abs(v["price"] - max_b)))
            diff = min(abs(chosen["price"] - min_b), abs(chosen["price"] - max_b))
            budget_score = max(0.0, 25.0 - (diff / 600.0))

        model_l = chosen["model"].lower()
        style_score = 10.0
        reason_parts: list[str] = []

        # Kullanım tarzı puanlaması
        if style == "city":
            if any(k in model_l for k in city_keywords):
                style_score = 35.0
                reason_parts.append("Şehir içi pratik")
        elif style == "hybrid":
            if chosen["trim_type"] == "Hybrid":
                style_score = 38.0
                reason_parts.append(f"{chosen['fuel_consumption']} L/100km hibrit")
        elif style == "suv":
            if any(k in model_l for k in suv_keywords):
                style_score = 36.0
                reason_parts.append("Yüksek & geniş SUV")
        elif style == "sport":
            if chosen["trim_type"] == "GT / Sport" or chosen["horsepower"] >= 180:
                style_score = 38.0
                reason_parts.append(f"{chosen['horsepower']} HP performans")
        else:
            style_score = 22.0

        # Öncelik puanlaması
        priority_score = 0.0
        if priority == "fuel":
            priority_score = max(0.0, (10.0 - chosen["fuel_consumption"]) * 4.0)
            reason_parts.append("Düşük yakıt")
        elif priority == "power":
            priority_score = min(30.0, chosen["horsepower"] / 10.0)
            reason_parts.append("Güçlü motor")
        elif priority == "price":
            priority_score = max(0.0, 28.0 - (chosen["price"] / 1800.0))
            reason_parts.append("Bütçe dostu")
        elif priority == "newest":
            priority_score = max(0.0, (chosen["year"] - 2013) * 2.5)
            reason_parts.append(f"{chosen['year']} güncel kasa")

        total_score = budget_score + style_score + priority_score
        reason_text = " • ".join(dict.fromkeys(reason_parts)) or "Dengeli seçenek"

        # Kartın varsayılan yılı olarak bütçeye en uygun yılı ayarlar
        enriched_group = {
            **grp,
            "default_car": chosen,
            "match_reason": reason_text,
            "match_percent": min(99, max(62, int(round(total_score)))),
        }
        scored_results.append((total_score, enriched_group, reason_text))

    scored_results.sort(key=lambda x: x[0], reverse=True)
    return [item[1] for item in scored_results[:6]]


def get_single_car_profile(car_id: int) -> dict | None:
    """
    Tek bir araca karşılaştırma olmadan bakıldığında kendi bağımsız performans kartı
    için KKTC katalog geneline göre bar yüzdelerini, genel skorunu ve karakter özetini hesaplar.
    """
    car = Car.query.get(car_id)
    if not car:
        return None

    car_dict = car.to_dict()
    all_cars = Car.query.filter_by(status="approved").all()
    if not all_cars:
        return {"car": car_dict, "stat_bars": {}, "character_label": "Standart"}

    # Katalog genelindeki gerçek alt/üst sınırlar (barların anlamlı ölçeklenmesi için)
    max_hp = max(c.horsepower for c in all_cars)
    min_hp = min(c.horsepower for c in all_cars)
    max_speed = max(c.top_speed for c in all_cars)
    min_speed = min(c.top_speed for c in all_cars)
    max_z100 = max(c.zero_to_hundred for c in all_cars)
    min_z100 = min(c.zero_to_hundred for c in all_cars)
    max_fuel = max(c.fuel_consumption for c in all_cars)
    min_fuel = min(c.fuel_consumption for c in all_cars)
    max_price = max(c.price for c in all_cars)
    min_price = min(c.price for c in all_cars)

    def _scale_high_better(val: float, low: float, high: float) -> int:
        if high <= low:
            return 80
        ratio = (val - low) / (high - low)
        return _clamp_percent(18 + ratio * 82)

    def _scale_low_better(val: float, low: float, high: float) -> int:
        if high <= low:
            return 80
        ratio = (high - val) / (high - low)
        return _clamp_percent(18 + ratio * 82)

    hp_pct = _scale_high_better(car.horsepower, min_hp, max_hp)
    speed_pct = _scale_high_better(car.top_speed, min_speed, max_speed)
    accel_pct = _scale_low_better(car.zero_to_hundred, min_z100, max_z100)
    fuel_pct = _scale_low_better(car.fuel_consumption, min_fuel, max_fuel)
    price_pct = _scale_low_better(car.price, min_price, max_price)

    overall_score = round((hp_pct + speed_pct + accel_pct + fuel_pct + price_pct) / 5)

    # Aracın öne çıkan karakter etiketini belirler
    perf_avg = (hp_pct + speed_pct + accel_pct) / 3
    eco_avg = (fuel_pct + price_pct) / 2
    if perf_avg >= 72 and eco_avg >= 65:
        character_label = "Üstün Performans & Denge"
    elif perf_avg >= 72:
        character_label = "Yüksek Performans Odaklı"
    elif eco_avg >= 78:
        character_label = "Ekonomi & Bütçe Şampiyonu"
    elif fuel_pct >= 80:
        character_label = "Ultra Ekonomik Yakıt"
    else:
        character_label = "Dengeli Günlük Kullanım"

    return {
        "car": car_dict,
        "stat_bars": {
            "horsepower": hp_pct,
            "top_speed": speed_pct,
            "zero_to_hundred": accel_pct,
            "fuel_consumption": fuel_pct,
            "price": price_pct,
            "overall": overall_score,
        },
        "character_label": character_label,
    }
