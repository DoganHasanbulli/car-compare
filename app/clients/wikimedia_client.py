import re
import time
import requests

# Wikimedia Commons ve Wikipedia API adresleri
WIKI_API_URL = "https://en.wikipedia.org/w/api.php"
COMMONS_API_URL = "https://commons.wikimedia.org/w/api.php"
HEADERS = {
    "User-Agent": "OtoKiyasKKTC/11.0 (https://github.com/otokiyas-kktc; contact@otokiyas.local)"
}

# Dış görünüm olmayan, yanlış veya alakasız görselleri eleyen yasaklı kelimeler
BANNED_KEYWORDS = (
    "logo", "badge", "emblem", "interior", "dashboard", "cockpit", "cabin",
    "engine", "motor", "wheel", "rim", "steering", "seat", "diagram", "svg",
    "icon", "crash", "wreck", "accident", "police", "taxi", "ambulance",
    "rally", "race", "racing", "toy", "scale model", "hot wheels", "lego",
    "sketch", "drawing", "map", "chart", "poster", "brochure", "key", "fob",
)

# Performans / GT versiyon anahtar kelimeleri
SPORT_KEYWORDS = (
    "sport", "gti", "amg", "nismo", "type r", "type-r", "gr yaris", "gr86",
    "m135i", "m340i", "golf r", "i20 n", "gt-line", "gt line", "s3", "rs",
)


def _is_valid_image_bytes(data: bytes) -> bool:
    """İndirilen verinin bozuk HTML değil, gerçek JPEG, PNG veya WebP görseli olduğunu doğrular."""
    if not data or len(data) < 4096:
        return False
    return (
        data.startswith(b"\xff\xd8\xff")
        or data.startswith(b"\x89PNG\r\n\x1a\n")
        or (data[:4] == b"RIFF" and data[8:12] == b"WEBP")
    )


def _normalize_tokens(text: str) -> list[str]:
    """Metni küçük harfli anlamlı kelimelere ayırır (motor hacmi gibi gürültüleri ayıklar)."""
    clean = re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()
    stop_words = {
        "1", "2", "3", "4", "5", "6", "0", "benzinli", "normal", "hybrid", "line",
        "mild", "tsi", "tfsi", "mpi", "vtec", "skyactiv", "dualjet", "boosterjet",
        "allgrip", "4x4", "4wd", "4motion", "4matic", "xdrive", "quattro",
        "sportback", "roadster", "coupe", "sdrive18i", "dig", "gdi", "ecoblue",
        "multijet", "bluehdi", "d4d",
    }
    return [tok for tok in clean.split() if len(tok) >= 2 and tok not in stop_words]


def _score_candidate(
    title: str,
    description: str,
    width: int,
    height: int,
    brand: str,
    model: str,
    year: int | None,
    trim_type: str,
    generation_code: str = "",
) -> int:
    """
    Wikimedia Commons aday fotoğrafını marka, model, yıl, kasa kodu, versiyon tipi
    ve en-boy oranına göre deterministik olarak puanlar.
    Negatif puan alan adaylar kesin olarak elenir.
    """
    title_l = (title or "").lower()
    desc_l = (description or "").lower()
    combined = f"{title_l} {desc_l}"

    # 1. En-boy oranı ve çözünürlük kontrolü (sadece yatay dış mekan fotoğrafları kabul edilir)
    if width < 500 or height < 300:
        return -999
    ratio = width / max(1, height)
    if ratio < 1.15 or ratio > 2.35:
        return -999

    # 2. Yasaklı kelimeler (iç mekan, motor, logo, oyuncak, polis vb.) kesin elenir
    if any(bad in title_l for bad in BANNED_KEYWORDS):
        return -999

    score = 0

    # 3. Marka eşleşmesi zorunludur (başka marka araç fotoğrafı gelmesini engeller)
    brand_tokens = _normalize_tokens(brand)
    brand_matched = any(bt in title_l for bt in brand_tokens)
    if brand_matched:
        score += 35
    elif any(bt in desc_l for bt in brand_tokens):
        score += 15
    else:
        return -500

    # 4. Model veya kasa kodu eşleşmesi zorunludur (yanlış model fotoğrafını engeller)
    model_tokens = _normalize_tokens(model)
    model_hits = sum(1 for mt in model_tokens if mt in title_l)
    gen_l = (generation_code or "").lower().strip()
    gen_matched = bool(gen_l and gen_l in combined)

    if model_hits > 0:
        score += 30 + min(20, model_hits * 10)
    elif gen_matched:
        score += 40
    else:
        return -400

    # 5. Kasa / Nesil kodu dosya adında veya açıklamada geçiyorsa yüksek bonus
    if gen_matched:
        score += 45

    # 6. Üretim yılı doğrulaması (başlıkta geçen yılları tarar)
    if year:
        years_in_title = [int(y) for y in re.findall(r"\b(199\d|20[0-2]\d)\b", title_l)]
        if year in years_in_title:
            score += 45
        elif any(abs(y - year) == 1 for y in years_in_title):
            score += 28
        elif any(abs(y - year) == 2 for y in years_in_title):
            score += 14
        elif years_in_title:
            min_diff = min(abs(y - year) for y in years_in_title)
            if min_diff >= 4:
                score -= 45
            else:
                score -= 15

    # 7. Versiyon tipi (Normal / Hybrid / GT / Sport) tutarlılığı
    is_sport_photo = any(sk in title_l for sk in SPORT_KEYWORDS)
    if trim_type == "GT / Sport":
        score += 30 if is_sport_photo else -12
    elif trim_type == "Hybrid":
        if "hybrid" in combined or "e:hev" in combined or "e-power" in combined or "phev" in combined:
            score += 22
        if is_sport_photo:
            score -= 20
    else:
        if is_sport_photo:
            score -= 30

    # 8. Ön / 3-çeyrek dış açı tercih edilir
    if any(w in title_l for w in ("front", "3/4", "three-quarter", "img", "dsc")):
        score += 8
    if "rear" in title_l or "back" in title_l:
        score -= 10

    return score


def search_scored_commons_candidates(
    search_queries: list[str],
    brand: str,
    model: str,
    year: int | None,
    trim_type: str = "Normal",
    generation_code: str = "",
    used_urls: set[str] | None = None,
    limit: int = 5,
    width: int = 900,
) -> list[dict]:
    """
    Wikimedia Commons üzerinde birden fazla akıllı sorgu çalıştırır, gelen tüm adayları
    marka/model/yıl/kasa koduna göre puanlar ve en yüksek puanlı benzersiz adayları döndürür.
    """
    used = used_urls if used_urls is not None else set()
    candidates_by_url: dict[str, dict] = {}

    for query in search_queries:
        params = {
            "action": "query",
            "generator": "search",
            "gsrnamespace": 6,
            "gsrsearch": f"{query} filetype:bitmap",
            "gsrlimit": 12,
            "prop": "imageinfo",
            "iiprop": "url|mime|size|extmetadata",
            "iiurlwidth": width,
            "format": "json",
        }
        try:
            resp = requests.get(COMMONS_API_URL, params=params, headers=HEADERS, timeout=10)
            resp.raise_for_status()
            pages = resp.json().get("query", {}).get("pages", {})
        except Exception:
            continue

        for page in pages.values():
            title = page.get("title", "")
            info_list = page.get("imageinfo", [])
            if not info_list:
                continue
            info = info_list[0]
            if info.get("mime", "") not in ("image/jpeg", "image/png", "image/webp"):
                continue

            url = info.get("thumburl") or info.get("url")
            if not url or url in used:
                continue

            img_w = int(info.get("width", 0) or 0)
            img_h = int(info.get("height", 0) or 0)
            meta = info.get("extmetadata", {}) or {}
            desc = (meta.get("ImageDescription", {}) or {}).get("value", "")

            score = _score_candidate(
                title=title,
                description=desc,
                width=img_w,
                height=img_h,
                brand=brand,
                model=model,
                year=year,
                trim_type=trim_type,
                generation_code=generation_code,
            )

            if score > 10:
                existing = candidates_by_url.get(url)
                if not existing or score > existing["score"]:
                    candidates_by_url[url] = {
                        "url": url,
                        "title": title.replace("File:", ""),
                        "score": score,
                    }

        strong_hits = [c for c in candidates_by_url.values() if c["score"] >= 95]
        if len(strong_hits) >= limit:
            break

    ranked = sorted(candidates_by_url.values(), key=lambda c: c["score"], reverse=True)
    return ranked[:limit]


def fetch_wikipedia_image_url(
    page_title: str,
    used_urls: set[str] | None = None,
    width: int = 900,
) -> str | None:
    """Wikipedia sayfasının ana fotoğraf URL'sini son yedek kaynak olarak döndürür."""
    used = used_urls if used_urls is not None else set()
    params = {
        "action": "query",
        "titles": page_title,
        "prop": "pageimages",
        "format": "json",
        "pithumbsize": width,
        "redirects": 1,
    }
    try:
        resp = requests.get(WIKI_API_URL, params=params, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        pages = resp.json().get("query", {}).get("pages", {})
        for page in pages.values():
            thumb = page.get("thumbnail", {}).get("source")
            if thumb and thumb not in used:
                return thumb
    except Exception:
        return None
    return None


def download_image_bytes(image_url: str) -> bytes | None:
    """SSRF ve 5 MB boyut korumasıyla görseli indirir ve dosya başlığını (magic bytes) doğrular."""
    from app.services.security_service import safe_download_remote_bytes

    data = safe_download_remote_bytes(image_url, headers=HEADERS, timeout=15)
    if data and _is_valid_image_bytes(data):
        return data
    return None


def polite_delay() -> None:
    """Wikimedia hız sınırına takılmamak için kısa bekleme uygular."""
    time.sleep(0.15)
