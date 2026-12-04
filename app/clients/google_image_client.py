import os
import time
import requests
from app.services.security_service import safe_download_remote_bytes

# Resmi Google Custom Search JSON API uç noktası
GOOGLE_CSE_URL = "https://www.googleapis.com/customsearch/v1"

# Görsel indirirken kullanılacak standart HTTP başlığı
IMAGE_DOWNLOAD_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "image/webp,image/apng,image/*,*/*;q=0.8",
}

# Dış görünüm olmayan, iç mekan, logo veya alakasız görselleri eleyen yasaklı kelimeler
BANNED_IMAGE_TERMS = (
    "interior", "dashboard", "cockpit", "cabin", "engine", "seat", "steering",
    "logo", "badge", "emblem", "diagram", "blueprint", "crash", "wreck",
    "accident", "toy", "hot wheels", "lego", "coloring", "sketch", "key",
    "fob", "headlight", "taillight", "brochure", "infographic", "chart",
)

# Günlük 100 ücretsiz sorgu kotası dolduğunda gereksiz istek atmayı durduran oturum bayrağı
_QUOTA_EXCEEDED = False


def get_google_api_key() -> str:
    """Ortam değişkeninden (.env) Google Custom Search API anahtarını okur."""
    return os.getenv("GOOGLE_API_KEY", "").strip()


def get_google_cse_id() -> str:
    """Ortam değişkeninden (.env) Programmable Search Engine (cx) kimliğini okur."""
    return os.getenv("GOOGLE_CSE_ID", "").strip()


def is_google_image_configured() -> bool:
    """Hem GOOGLE_API_KEY hem GOOGLE_CSE_ID tanımlıysa True döndürür."""
    return bool(get_google_api_key() and get_google_cse_id())


def is_google_quota_exceeded() -> bool:
    """Bu oturumda günlük ücretsiz Google API kotasına ulaşılıp ulaşılmadığını döndürür."""
    return _QUOTA_EXCEEDED


def reset_google_quota_flag() -> None:
    """Kota bayrağını sıfırlar (test veya yeni gün başlangıcı için)."""
    global _QUOTA_EXCEEDED
    _QUOTA_EXCEEDED = False


def _is_valid_image_bytes(data: bytes) -> bool:
    """İndirilen baytların bozuk HTML değil, geçerli JPEG/PNG/WebP görseli olduğunu doğrular."""
    if not data or len(data) < 4096:
        return False
    return (
        data.startswith(b"\xff\xd8\xff")
        or data.startswith(b"\x89PNG\r\n\x1a\n")
        or (data[:4] == b"RIFF" and data[8:12] == b"WEBP")
    )


def _score_google_item(item: dict, brand: str, model: str, year: int | None) -> int:
    """
    Google Custom Search API'den dönen görsel adayını çözünürlük, yatay oran,
    yasaklı kelime ve marka/model/yıl uyumuna göre puanlar.
    """
    link = str(item.get("link", "")).strip()
    title = str(item.get("title", "")).strip()
    snippet = str(item.get("snippet", "")).strip()
    image_meta = item.get("image") or {}

    width = int(image_meta.get("width") or 0)
    height = int(image_meta.get("height") or 0)

    if not link.startswith(("http://", "https://")):
        return -999

    # Sadece yatay (16:9 / 4:3 uyumlu) ve kaliteli dış mekan fotoğrafları kabul edilir
    if width < 500 or height < 300:
        return -999
    ratio = width / max(1, height)
    if ratio < 1.15 or ratio > 2.4:
        return -999

    combined = f"{link} {title} {snippet}".lower()
    if any(bad in combined for bad in BANNED_IMAGE_TERMS):
        return -999

    score = 60
    if brand and brand.lower() in combined:
        score += 20
    if model:
        model_first = model.lower().split()[0]
        if len(model_first) >= 2 and model_first in combined:
            score += 20
    if year and str(year) in combined:
        score += 18

    # Stüdyo / basın / inceleme sitelerinden gelen temiz görsellere ek puan
    preferred_domains = (
        "wikimedia.org", "wikipedia.org", "caranddriver.com", "netcarshow.com",
        "autocar.co.uk", "topgear.com", "motor1.com", "edmunds.com", "cars.com",
        "autoexpress.co.uk", "parkers.co.uk", "whatcar.com",
    )
    if any(dom in link.lower() for dom in preferred_domains):
        score += 12

    return score


def search_google_image_candidates(
    query: str,
    brand: str = "",
    model: str = "",
    year: int | None = None,
    limit: int = 4,
) -> list[dict]:
    """
    Resmi Google Custom Search JSON API üzerinden araç dış görünüm fotoğrafı arar.
    Bot engeli veya captcha olmadan doğrudan puanlanmış görsel URL listesi döndürür.
    """
    global _QUOTA_EXCEEDED

    if _QUOTA_EXCEEDED or not is_google_image_configured():
        return []

    params = {
        "key": get_google_api_key(),
        "cx": get_google_cse_id(),
        "q": query,
        "searchType": "image",
        "imgType": "photo",
        "imgSize": "large",
        "safe": "active",
        "num": 8,
    }

    try:
        resp = requests.get(GOOGLE_CSE_URL, params=params, timeout=12)
        if resp.status_code in (403, 429):
            body_l = resp.text.lower()
            if "quota" in body_l or "ratelimit" in body_l or resp.status_code == 429:
                _QUOTA_EXCEEDED = True
            return []
        resp.raise_for_status()
        items = resp.json().get("items") or []
    except Exception:
        return []

    candidates: list[dict] = []
    for item in items:
        score = _score_google_item(item, brand, model, year)
        if score > 0:
            candidates.append({
                "url": item["link"],
                "title": item.get("title") or query,
                "score": score,
            })

    candidates.sort(key=lambda c: c["score"], reverse=True)
    return candidates[:limit]


def fetch_google_car_image(
    query: str,
    brand: str = "",
    model: str = "",
    year: int | None = None,
    used_urls: set[str] | None = None,
) -> tuple[bytes | None, str | None]:
    """
    Tek bir resmi Google API sorgusuyla en yüksek puanlı araç dış görünüm adaylarını bulur,
    SSRF ve 5 MB boyut korumasıyla ilk geçerli fotoğrafı indirip baytlarını döndürür.
    """
    used = used_urls if used_urls is not None else set()
    candidates = search_google_image_candidates(
        query=query,
        brand=brand,
        model=model,
        year=year,
        limit=6,
    )

    for cand in candidates:
        url = cand["url"]
        if url in used:
            continue
        img_bytes = safe_download_remote_bytes(url, headers=IMAGE_DOWNLOAD_HEADERS, timeout=10)
        if img_bytes and _is_valid_image_bytes(img_bytes):
            return img_bytes, url

    time.sleep(0.1)
    return None, None
