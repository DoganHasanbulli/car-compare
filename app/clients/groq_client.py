import base64
import json
import os
import re
import requests

# Groq OpenAI uyumlu REST API adresi (ek SDK gerektirmeden saf HTTP ile çalışır)
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"


def get_groq_api_key() -> str:
    """Ortam değişkeninden (.env) Groq API anahtarını güvenli şekilde okur."""
    return os.getenv("GROQ_API_KEY", "").strip()


def get_groq_model() -> str:
    """Teknik veri üretimi için kullanılacak Groq model adını döndürür."""
    return os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()


def get_groq_vision_model() -> str:
    """Görsel doğrulama için kullanılacak Groq Vision model adını döndürür."""
    return os.getenv("GROQ_VISION_MODEL", "meta-llama/llama-4-scout-17b-16e-instruct").strip()


def is_groq_configured() -> bool:
    """Groq API anahtarının tanımlı olup olmadığını kontrol eder."""
    return bool(get_groq_api_key())


def _extract_json_object(text: str) -> dict | None:
    """Model yanıtındaki olası kod bloklarını temizleyip saf JSON nesnesini ayrıştırır."""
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


def generate_car_profile_groq(brand: str, model: str, year: int) -> dict | None:
    """
    Groq ücretsiz/yüksek hızlı API üzerinden verilen marka, model ve üretim yılı için
    fabrika teknik verilerini, KKTC £ piyasa tahminini, kasa kodunu ve kronik sorunları üretir.
    """
    api_key = get_groq_api_key()
    if not api_key:
        return None

    system_msg = (
        "Sen bir otomotiv teknik veri ve Kuzey Kıbrıs (KKTC) ikinci el araç piyasası uzmanısın. "
        "Sadece geçerli ve gerçekçi fabrika verileri içeren saf JSON döndürürsün."
    )

    user_prompt = f"""
Aşağıdaki araç için GERÇEK ve DOĞRU fabrika teknik verilerini ve bilinen kronik sorunlarını SADECE JSON olarak döndür:
Araç: {year} {brand} {model}

Kurallar:
1. "trim_type" sadece şu 3 değerden biri olabilir: "Normal", "Hybrid", "GT / Sport".
2. "price" KKTC ortalama ikinci el piyasa fiyatı olmalı (İngiliz Sterlini GBP tamsayı, örn: 14500).
3. "generation_code" bu aracın {year} yılındaki kesin kasa/şasi kodu olmalı (örn: "G20", "F30", "W206", "Mk8", "ZC33S", "E210", "XP210").
4. "image_search_query" Wikimedia Commons'ta bu aracın {year} kasasının dış görünüm fotoğrafını bulmak için en net İngilizce sorgu olmalı.
5. "chronic_issues" SADECE bu yıl/kasa/motorda otomotiv servislerinde gerçekten bilinen mekanik, şanzıman, hibrit batarya veya elektronik kronik arızaları içermeli (en fazla 3 adet). Arka koltuk darlığı, bagaj hacmi, sert süspansiyon, ekran eskiliği, ses yalıtımı veya yedek parça süresi gibi subjektif yorumları KESİNLİKLE YAZMA. Bilinen ciddi bir kronik arızası yoksa boş liste [] döndür; "severity" sadece "Düşük", "Orta" veya "Yüksek" olmalı.
6. Fiziksel olarak tutarlı değerler ver (horsepower, top_speed, zero_to_hundred, fuel_consumption).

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

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": get_groq_model(),
        "messages": [
            {"role": "system", "content": system_msg},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.15,
        "response_format": {"type": "json_object"},
    }

    try:
        resp = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=18)
        # 429 (hız sınırı) veya sunucu hatasında None dönerek yedek sağlayıcıya geçilmesini sağlar
        if resp.status_code != 200:
            return None
        content = resp.json()["choices"][0]["message"]["content"]
        return _extract_json_object(content)
    except Exception:
        return None


def verify_car_image_groq_vision(
    image_bytes: bytes,
    brand: str,
    model: str,
    year: int | None,
    trim_type: str = "Normal",
) -> bool:
    """
    Opsiyonel Groq Vision doğrulaması: İndirilen fotoğrafın gerçekten istenen
    marka, model ve yıl/nesil aracının dış görünümü olup olmadığını kontrol eder.
    """
    api_key = get_groq_api_key()
    if not api_key or not image_bytes:
        return True

    b64_img = base64.b64encode(image_bytes).decode("ascii")
    year_str = str(year) if year else ""
    prompt = (
        f"Bu fotoğraf gerçekten {year_str} {brand} {model} ({trim_type}) aracının "
        'dış görünümü (exterior) mü? Sadece JSON döndür: {"match": true} veya {"match": false}.'
    )

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": get_groq_vision_model(),
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}},
                ],
            }
        ],
        "temperature": 0.0,
        "response_format": {"type": "json_object"},
    }

    try:
        resp = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=15)
        if resp.status_code != 200:
            return True
        content = resp.json()["choices"][0]["message"]["content"]
        parsed = _extract_json_object(content)
        if isinstance(parsed, dict) and "match" in parsed:
            return bool(parsed["match"])
    except Exception:
        return True
    return True
