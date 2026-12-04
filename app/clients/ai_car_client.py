import base64
import json
import os
import re
import requests
from app.clients.groq_client import (
    is_groq_configured,
    generate_car_profile_groq,
    verify_car_image_groq_vision,
)

# Yedek AI Sağlayıcı: Google Gemini REST API adresi
GEMINI_MODEL = "gemini-2.5-flash"
GEMINI_API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"


def get_gemini_api_key() -> str:
    """Ortam değişkeninden (.env) Gemini API anahtarını güvenli şekilde okur."""
    return os.getenv("GEMINI_API_KEY", "").strip()


def is_gemini_configured() -> bool:
    """Gemini API anahtarının tanımlı olup olmadığını kontrol eder."""
    return bool(get_gemini_api_key())


def get_active_ai_provider() -> str:
    """Sistemde aktif olan birincil AI sağlayıcı adını döndürür ('groq', 'gemini' veya 'none')."""
    if is_groq_configured():
        return "groq"
    if is_gemini_configured():
        return "gemini"
    return "none"


def is_ai_configured() -> bool:
    """Groq veya Gemini AI anahtarlarından en az birinin tanımlı olup olmadığını döner."""
    return get_active_ai_provider() != "none"


def is_ai_vision_verify_enabled() -> bool:
    """Görsel doğrulama için AI Vision özelliğinin açık olup olmadığını döner."""
    return is_ai_configured() and os.getenv("AI_VERIFY_IMAGES", "false").strip().lower() == "true"


def _extract_json_block(text: str) -> dict | None:
    """Yapay zeka yanıtından markdown çitlerini temizleyip saf JSON nesnesi çıkarır."""
    if not text:
        return None
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.IGNORECASE | re.MULTILINE)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                return None
    return None


def _generate_car_profile_gemini(brand: str, model: str, year: int) -> dict | None:
    """Yedek sağlayıcı olarak Google Gemini API üzerinden araç profili üretir."""
    api_key = get_gemini_api_key()
    if not api_key:
        return None

    prompt = f"""
Sen bir otomotiv teknik veri ve Kuzey Kıbrıs (KKTC) ikinci el araç piyasası uzmanısın.
Aşağıdaki araç için GERÇEK ve DOĞRU fabrika teknik verilerini ve bilinen kronik sorunlarını SADECE geçerli JSON formatında döndür.
Araç: {year} {brand} {model}

Kurallar:
1. "trim_type" sadece şu 3 değerden biri olabilir: "Normal", "Hybrid", "GT / Sport".
2. "price" KKTC ortalama ikinci el piyasa fiyatı olmalı (İngiliz Sterlini GBP tamsayı, örn: 14500).
3. "generation_code" bu aracın {year} yılındaki kesin kasa/şasi kodu olmalı.
4. "image_search_query" Wikimedia Commons'ta bu aracın {year} kasasının dış görünüm fotoğrafını bulmak için en net İngilizce sorgu olmalı.
5. "chronic_issues" SADECE bu yıl/kasa/motorda otomotiv servislerinde gerçekten bilinen mekanik, şanzıman, hibrit batarya veya elektronik kronik arızaları içermeli (en fazla 3 adet). Arka koltuk darlığı, bagaj hacmi, sert süspansiyon, ekran eskiliği, ses yalıtımı veya yedek parça süresi gibi subjektif yorumları KESİNLİKLE YAZMA. Bilinen ciddi bir kronik arızası yoksa boş liste [] döndür; "severity" sadece "Düşük", "Orta" veya "Yüksek" olmalı.

JSON Şeması:
{{
  "brand": "{brand}",
  "model": "{model}",
  "year": {year},
  "trim_type": "Normal",
  "horsepower": 150,
  "top_speed": 210,
  "zero_to_hundred": 8.9,
  "fuel_consumption": 5.8,
  "price": 16500,
  "generation_code": "",
  "image_search_query": "",
  "chronic_issues": [
    {{
      "title": "Kısa başlık",
      "description": "Kısa Türkçe açıklama",
      "severity": "Orta"
    }}
  ]
}}
""".strip()

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
    }

    try:
        resp = requests.post(GEMINI_API_URL, params={"key": api_key}, json=payload, timeout=20)
        resp.raise_for_status()
        raw_text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        return _extract_json_block(raw_text)
    except Exception:
        return None


def generate_car_profile_with_provider(brand: str, model: str, year: int) -> tuple[dict | None, str]:
    """
    Önce Groq API'sini dener; Groq tanımlı değilse veya hız sınırına takılırsa
    otomatik olarak yedek Gemini API'sine geçer. (profil, sağlayıcı_adı) döndürür.
    """
    if is_groq_configured():
        profile = generate_car_profile_groq(brand, model, year)
        if profile:
            return profile, "groq"

    if is_gemini_configured():
        profile = _generate_car_profile_gemini(brand, model, year)
        if profile:
            return profile, "gemini"

    return None, "none"


def generate_car_profile(brand: str, model: str, year: int) -> dict | None:
    """Geriye dönük uyumluluk için sadece araç profil sözlüğünü döndürür."""
    profile, _ = generate_car_profile_with_provider(brand, model, year)
    return profile


def verify_car_image_with_vision(
    image_bytes: bytes,
    brand: str,
    model: str,
    year: int | None,
    trim_type: str = "Normal",
) -> bool:
    """
    Opsiyonel AI Vision görsel doğrulaması:
    Groq tanımlıysa Groq Vision'ı, değilse Gemini Vision'ı kullanır.
    """
    if not image_bytes:
        return True

    if is_groq_configured():
        return verify_car_image_groq_vision(image_bytes, brand, model, year, trim_type)

    api_key = get_gemini_api_key()
    if not api_key:
        return True

    b64_img = base64.b64encode(image_bytes).decode("ascii")
    year_str = str(year) if year else ""
    prompt = (
        f"Bu fotoğraf gerçekten {year_str} {brand} {model} ({trim_type}) aracının "
        'dış görünümü (exterior) mü? Sadece JSON döndür: {"match": true} veya {"match": false}.'
    )

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": "image/jpeg", "data": b64_img}},
                ]
            }
        ],
        "generationConfig": {"temperature": 0.0, "responseMimeType": "application/json"},
    }

    try:
        resp = requests.post(GEMINI_API_URL, params={"key": api_key}, json=payload, timeout=15)
        resp.raise_for_status()
        raw_text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        parsed = _extract_json_block(raw_text)
        if isinstance(parsed, dict) and "match" in parsed:
            return bool(parsed["match"])
    except Exception:
        return True
    return True
