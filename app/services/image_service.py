import os
import re
import threading
import unicodedata
from app.clients.google_image_client import (
    is_google_image_configured,
    is_google_quota_exceeded,
    search_google_image_candidates,
    fetch_google_car_image,
)
from app.clients.wikimedia_client import (
    search_scored_commons_candidates,
    fetch_wikipedia_image_url,
    download_image_bytes,
    polite_delay,
    _is_valid_image_bytes,
)
from app.clients.ai_car_client import (
    is_ai_vision_verify_enabled,
    verify_car_image_with_vision,
)

# Araç görsellerinin saklandığı yerel klasör (app/static/images/cars)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGES_DIR = os.path.join(BASE_DIR, "static", "images", "cars")

# Eşzamanlı indirmelerde dosya bütünlüğünü koruyan kilitler ve benzersiz URL takibi
_STATE_LOCK = threading.Lock()
# RLock: ensure_car_image kilit tutarken save_uploaded_car_image'ı çağırdığı için
# aynı kasanın kilidi tekrar alınabilmelidir (aksi halde kilit kendini bekler/deadlock).
_SLUG_LOCKS: dict[str, threading.RLock] = {}
_USED_IMAGE_URLS: set[str] = set()

# Mevcut katalog versiyonlarının Wikipedia başlığı ve temel arama sorgusu
CAR_PHOTO_SOURCES = {
    "suzuki-swift-normal": ("Suzuki Swift", "Suzuki Swift ZC72S"),
    "suzuki-swift-hybrid": ("Suzuki Swift", "Suzuki Swift Hybrid front"),
    "suzuki-swift-sport": ("Suzuki Swift Sport", "Suzuki Swift Sport ZC33S yellow"),
    "suzuki-vitara-normal": ("Suzuki Vitara", "Suzuki Vitara front"),
    "suzuki-vitara-turbo": ("Suzuki Vitara", "Suzuki Vitara S Boosterjet"),
    "suzuki-ignis-normal": ("Suzuki Ignis", "Suzuki Ignis MF"),
    "suzuki-ignis-hybrid": ("Suzuki Ignis", "Suzuki Ignis Hybrid"),
    "suzuki-baleno": ("Suzuki Baleno (2015)", "Suzuki Baleno WB"),
    "suzuki-jimny": ("Suzuki Jimny", "Suzuki Jimny JB74"),
    "mazda-demio-normal": ("Mazda2", "Mazda Demio DJ"),
    "mazda-demio-sport": ("Mazda2", "Mazda2 DJ hatchback red"),
    "mazda-3-normal": ("Mazda3", "Mazda Axela BM sedan"),
    "mazda-3-turbo": ("Mazda3", "Mazda3 BP hatchback"),
    "mazda-cx3": ("Mazda CX-3", "Mazda CX-3 DK"),
    "mazda-cx5": ("Mazda CX-5", "Mazda CX-5 KF"),
    "mazda-6": ("Mazda6", "Mazda6 GJ facelift sedan"),
    "mazda-mx5": ("Mazda MX-5 (ND)", "Mazda MX-5 ND roadster"),
    "toyota-vitz-normal": ("Toyota Vitz", "Toyota Vitz XP130"),
    "toyota-vitz-rs": ("Toyota Vitz", "Toyota Vitz GR Sport"),
    "toyota-passo": ("Toyota Passo", "Toyota Passo M700"),
    "toyota-aqua-hybrid": ("Toyota Aqua", "Toyota Aqua NHP10 hybrid"),
    "toyota-yaris-hybrid": ("Toyota Yaris (XP210)", "Toyota Yaris XP210 hybrid"),
    "toyota-gr-yaris": ("Toyota GR Yaris", "Toyota GR Yaris circuit pack"),
    "toyota-corolla-normal": ("Toyota Corolla (E170)", "Toyota Corolla E170 sedan"),
    "toyota-corolla-hybrid": ("Toyota Corolla (E210)", "Toyota Corolla E210 hybrid"),
    "toyota-chr-hybrid": ("Toyota C-HR", "Toyota C-HR hybrid"),
    "toyota-rav4-hybrid": ("Toyota RAV4 (XA50)", "Toyota RAV4 XA50 hybrid"),
    "toyota-hilux": ("Toyota Hilux", "Toyota Hilux AN120"),
    "toyota-gt86": ("Toyota 86", "Toyota GT86 coupe"),
    "honda-fit-normal": ("Honda Fit", "Honda Fit GK3"),
    "honda-fit-hybrid": ("Honda Fit", "Honda Fit GR eHEV"),
    "honda-fit-rs": ("Honda Fit", "Honda Fit RS GK5"),
    "honda-vezel-normal": ("Honda HR-V", "Honda Vezel RU1"),
    "honda-vezel-hybrid": ("Honda HR-V", "Honda Vezel RV eHEV"),
    "honda-civic-normal": ("Honda Civic (tenth generation)", "Honda Civic FC sedan"),
    "honda-civic-typer": ("Honda Civic Type R", "Honda Civic Type R FK8"),
    "honda-crv-hybrid": ("Honda CR-V", "Honda CR-V RW hybrid"),
    "nissan-note-normal": ("Nissan Note", "Nissan Note E12"),
    "nissan-note-epower": ("Nissan Note", "Nissan Note E13 e-Power"),
    "nissan-note-nismo": ("Nissan Note", "Nissan Note Nismo E12"),
    "nissan-march": ("Nissan Micra", "Nissan March K13"),
    "nissan-juke-normal": ("Nissan Juke", "Nissan Juke F16"),
    "nissan-juke-nismo": ("Nissan Juke", "Nissan Juke Nismo RS"),
    "nissan-qashqai": ("Nissan Qashqai", "Nissan Qashqai J12"),
    "vw-polo-normal": ("Volkswagen Polo", "Volkswagen Polo VI AW"),
    "vw-polo-gti": ("Volkswagen Polo GTI", "Volkswagen Polo GTI AW"),
    "vw-golf-normal": ("Volkswagen Golf Mk8", "Volkswagen Golf VIII silver"),
    "vw-golf-gti": ("Volkswagen Golf GTI", "Volkswagen Golf 8 GTI"),
    "vw-golf-r": ("Volkswagen Golf R", "Volkswagen Golf 8 R blue"),
    "vw-tiguan": ("Volkswagen Tiguan", "Volkswagen Tiguan AD facelift"),
    "bmw-118i": ("BMW 1 Series (F40)", "BMW F40 118i"),
    "bmw-m135i": ("BMW 1 Series (F40)", "BMW M135i xDrive F40"),
    "bmw-320i": ("BMW 3 Series (G20)", "BMW G20 320i"),
    "bmw-m340i": ("BMW 3 Series (G20)", "BMW M340i G20"),
    "bmw-x1": ("BMW X1", "BMW X1 F48"),
    "mercedes-a200": ("Mercedes-Benz A-Class (W177)", "Mercedes-Benz W177 A200"),
    "mercedes-a45-amg": ("Mercedes-AMG A 45", "Mercedes-AMG A 45 S W177"),
    "mercedes-c200": ("Mercedes-Benz C-Class (W206)", "Mercedes-Benz W206 C-Class"),
    "mercedes-c63-amg": ("Mercedes-AMG C 63", "Mercedes-AMG C 63 S W205"),
    "mercedes-e220d": ("Mercedes-Benz E-Class (W213)", "Mercedes-Benz W213 E-Class"),
    "mercedes-gla": ("Mercedes-Benz GLA", "Mercedes-Benz GLA H247"),
    "hyundai-i10": ("Hyundai i10", "Hyundai i10 AC3"),
    "hyundai-i20-normal": ("Hyundai i20", "Hyundai i20 BC3"),
    "hyundai-i20-n": ("Hyundai i20 N", "Hyundai i20 N performance blue"),
    "hyundai-tucson": ("Hyundai Tucson", "Hyundai Tucson NX4"),
    "kia-picanto-normal": ("Kia Picanto", "Kia Picanto JA"),
    "kia-picanto-gt": ("Kia Picanto", "Kia Picanto GT-Line JA"),
    "kia-sportage": ("Kia Sportage", "Kia Sportage NQ5"),
    "audi-a3": ("Audi A3", "Audi A3 8Y Sportback"),
    "audi-s3": ("Audi S3", "Audi S3 8Y Sportback"),
    "audi-q3": ("Audi Q3", "Audi Q3 F3"),
    "range-rover-evoque": ("Range Rover Evoque", "Range Rover Evoque L551"),
    "ford-fiesta": ("Ford Fiesta", "Ford Fiesta Mk8 hatchback"),
    "ford-focus": ("Ford Focus", "Ford Focus Mk4 hatchback"),
    "ford-puma": ("Ford Puma (crossover)", "Ford Puma crossover 2021"),
    "ford-ranger": ("Ford Ranger (T6)", "Ford Ranger T6 pickup"),
    "mitsubishi-lancer": ("Mitsubishi Lancer", "Mitsubishi Lancer CY sedan"),
    "mitsubishi-asx": ("Mitsubishi ASX", "Mitsubishi ASX crossover"),
    "mitsubishi-outlander-phev": ("Mitsubishi Outlander", "Mitsubishi Outlander PHEV"),
    "mitsubishi-l200": ("Mitsubishi Triton", "Mitsubishi L200 Triton pickup"),
    "lexus-ct200h": ("Lexus CT", "Lexus CT 200h hybrid"),
    "lexus-is300h": ("Lexus IS", "Lexus IS 300h XE30"),
    "lexus-nx300h": ("Lexus NX", "Lexus NX 300h AZ10"),
    "subaru-impreza": ("Subaru Impreza", "Subaru Impreza GT hatchback"),
    "subaru-xv": ("Subaru Crosstrek", "Subaru XV Crosstrek GT"),
    "subaru-forester": ("Subaru Forester", "Subaru Forester SK hybrid"),
    "mini-cooper": ("Mini Hatch", "Mini Cooper F56 hatchback"),
    "mini-countryman": ("Mini Countryman", "Mini Countryman F60"),
    "peugeot-208": ("Peugeot 208", "Peugeot 208 II P21"),
    "peugeot-2008": ("Peugeot 2008", "Peugeot 2008 II P24"),
    "peugeot-3008": ("Peugeot 3008", "Peugeot 3008 II P84"),
    "renault-clio": ("Renault Clio", "Renault Clio V hatchback"),
    "renault-megane": ("Renault Mégane", "Renault Megane IV sedan"),
    "mg-zs": ("MG ZS (2017)", "MG ZS crossover"),
    "byd-atto3": ("BYD Atto 3", "BYD Atto 3 EV"),
}

# Yıla göre kesin kasa/nesil kodu eşleştirmeleri
GENERATION_BY_YEAR = {
    "suzuki-swift-normal": [(2011, 2016, "ZC72S"), (2017, 2023, "ZC83S"), (2024, 2026, "ZCDDS")],
    "suzuki-swift-hybrid": [(2017, 2023, "ZC53S"), (2024, 2026, "ZCDDS")],
    "suzuki-swift-sport": [(2012, 2017, "ZC32S"), (2018, 2026, "ZC33S")],
    "suzuki-vitara-normal": [(2015, 2026, "LY")],
    "suzuki-vitara-turbo": [(2015, 2026, "LY")],
    "suzuki-ignis-normal": [(2016, 2026, "MF")],
    "suzuki-ignis-hybrid": [(2016, 2026, "MF")],
    "suzuki-jimny": [(2018, 2026, "JB74")],
    "mazda-demio-normal": [(2014, 2026, "DJ")],
    "mazda-demio-sport": [(2014, 2026, "DJ")],
    "mazda-3-normal": [(2014, 2018, "BM"), (2019, 2026, "BP")],
    "mazda-3-turbo": [(2019, 2026, "BP")],
    "mazda-cx5": [(2012, 2016, "KE"), (2017, 2026, "KF")],
    "mazda-6": [(2013, 2026, "GJ")],
    "mazda-mx5": [(2015, 2026, "ND")],
    "toyota-vitz-normal": [(2011, 2021, "XP130")],
    "toyota-vitz-rs": [(2011, 2021, "XP130")],
    "toyota-aqua-hybrid": [(2012, 2020, "NHP10"), (2021, 2026, "MXPK11")],
    "toyota-yaris-hybrid": [(2014, 2019, "XP130"), (2020, 2026, "XP210")],
    "toyota-gr-yaris": [(2020, 2026, "XP210")],
    "toyota-corolla-normal": [(2014, 2018, "E170"), (2019, 2026, "E210")],
    "toyota-corolla-hybrid": [(2018, 2026, "E210")],
    "toyota-chr-hybrid": [(2017, 2023, "AX10"), (2024, 2026, "AX20")],
    "toyota-rav4-hybrid": [(2016, 2018, "XA40"), (2019, 2026, "XA50")],
    "toyota-hilux": [(2016, 2026, "AN120")],
    "honda-fit-normal": [(2014, 2019, "GK"), (2020, 2026, "GR")],
    "honda-fit-hybrid": [(2014, 2019, "GP5"), (2020, 2026, "GR")],
    "honda-fit-rs": [(2014, 2019, "GK5"), (2020, 2026, "GR")],
    "honda-vezel-normal": [(2014, 2020, "RU"), (2021, 2026, "RV")],
    "honda-vezel-hybrid": [(2014, 2020, "RU3"), (2021, 2026, "RV")],
    "honda-civic-normal": [(2016, 2021, "FC"), (2022, 2026, "FL")],
    "honda-civic-typer": [(2017, 2021, "FK8"), (2022, 2026, "FL5")],
    "nissan-note-normal": [(2013, 2020, "E12")],
    "nissan-note-epower": [(2017, 2020, "E12"), (2021, 2026, "E13")],
    "nissan-note-nismo": [(2015, 2022, "E12")],
    "nissan-march": [(2011, 2021, "K13")],
    "nissan-juke-normal": [(2015, 2019, "F15"), (2020, 2026, "F16")],
    "nissan-juke-nismo": [(2014, 2019, "F15")],
    "nissan-qashqai": [(2014, 2021, "J11"), (2022, 2026, "J12")],
    "vw-polo-normal": [(2015, 2017, "6C"), (2018, 2026, "AW")],
    "vw-polo-gti": [(2018, 2026, "AW")],
    "vw-golf-normal": [(2015, 2019, "Mk7"), (2020, 2026, "Mk8")],
    "vw-golf-gti": [(2015, 2019, "Mk7"), (2020, 2026, "Mk8")],
    "vw-golf-r": [(2015, 2019, "Mk7"), (2020, 2026, "Mk8")],
    "vw-tiguan": [(2017, 2023, "AD"), (2024, 2026, "CT")],
    "bmw-118i": [(2015, 2019, "F20"), (2020, 2026, "F40")],
    "bmw-m135i": [(2019, 2026, "F40")],
    "bmw-320i": [(2015, 2018, "F30"), (2019, 2026, "G20")],
    "bmw-m340i": [(2019, 2026, "G20")],
    "bmw-x1": [(2016, 2022, "F48"), (2023, 2026, "U11")],
    "mercedes-a200": [(2015, 2017, "W176"), (2018, 2026, "W177")],
    "mercedes-a45-amg": [(2019, 2026, "W177")],
    "mercedes-c200": [(2015, 2021, "W205"), (2022, 2026, "W206")],
    "mercedes-c63-amg": [(2015, 2023, "W205")],
    "mercedes-e220d": [(2016, 2023, "W213"), (2024, 2026, "W214")],
    "mercedes-gla": [(2015, 2019, "X156"), (2020, 2026, "H247")],
    "hyundai-i10": [(2014, 2019, "IA"), (2020, 2026, "AC3")],
    "hyundai-i20-normal": [(2015, 2020, "GB"), (2021, 2026, "BC3")],
    "hyundai-i20-n": [(2021, 2026, "BC3")],
    "hyundai-tucson": [(2016, 2020, "TL"), (2021, 2026, "NX4")],
    "kia-picanto-normal": [(2015, 2017, "TA"), (2018, 2026, "JA")],
    "kia-picanto-gt": [(2018, 2026, "JA")],
    "kia-sportage": [(2016, 2021, "QL"), (2022, 2026, "NQ5")],
    "audi-a3": [(2015, 2020, "8V"), (2021, 2026, "8Y")],
    "audi-s3": [(2015, 2020, "8V"), (2021, 2026, "8Y")],
    "audi-q3": [(2016, 2018, "8U"), (2019, 2026, "F3")],
    "range-rover-evoque": [(2015, 2018, "L538"), (2019, 2026, "L551")],
    "ford-fiesta": [(2013, 2017, 'Mk7'), (2018, 2023, 'Mk8')],
    "ford-focus": [(2015, 2018, 'Mk3'), (2019, 2025, 'Mk4')],
    "ford-puma": [(2020, 2026, 'J2K')],
    "ford-ranger": [(2016, 2022, 'T6'), (2023, 2026, 'T6.2')],
    "mitsubishi-lancer": [(2013, 2018, 'CY')],
    "mitsubishi-asx": [(2015, 2022, 'GA')],
    "mitsubishi-outlander-phev": [(2016, 2021, 'GF'), (2022, 2026, 'GN')],
    "mitsubishi-l200": [(2016, 2023, 'KJ'), (2024, 2026, 'LC')],
    "lexus-ct200h": [(2014, 2021, 'ZWA10')],
    "lexus-is300h": [(2015, 2024, 'XE30')],
    "lexus-nx300h": [(2015, 2021, 'AZ10'), (2022, 2026, 'AZ20')],
    "subaru-impreza": [(2015, 2016, 'GP'), (2017, 2023, 'GT')],
    "subaru-xv": [(2015, 2017, 'GP'), (2018, 2023, 'GT'), (2024, 2026, 'GU')],
    "subaru-forester": [(2019, 2025, 'SK')],
    "mini-cooper": [(2015, 2023, 'F56'), (2024, 2026, 'F66')],
    "mini-countryman": [(2017, 2023, 'F60'), (2024, 2026, 'U25')],
    "peugeot-208": [(2016, 2019, 'A9'), (2020, 2026, 'P21')],
    "peugeot-2008": [(2017, 2019, 'A94'), (2020, 2026, 'P24')],
    "peugeot-3008": [(2017, 2023, 'P84'), (2024, 2026, 'P64')],
    "renault-clio": [(2016, 2019, 'IV'), (2020, 2026, 'V')],
    "renault-megane": [(2017, 2024, 'IV')],
    "mg-zs": [(2020, 2026, 'ZS11')],
    "byd-atto3": [(2023, 2026, 'Yuan Plus')],
}

# Belirli kasalar için doğrudan editör onaylı Wikipedia kapak sayfası eşleştirmeleri
GENERATION_WIKI_PAGES = {
    ("bmw-118i", "F20"): "BMW 1 Series (F20)",
    ("bmw-118i", "F40"): "BMW 1 Series (F40)",
    ("bmw-320i", "F30"): "BMW 3 Series (F30)",
    ("bmw-320i", "G20"): "BMW 3 Series (G20)",
    ("bmw-x1", "F48"): "BMW X1 (F48)",
    ("bmw-x1", "U11"): "BMW X1 (U11)",
    ("vw-golf-normal", "Mk7"): "Volkswagen Golf Mk7",
    ("vw-golf-normal", "Mk8"): "Volkswagen Golf Mk8",
    ("vw-polo-normal", "AW"): "Volkswagen Polo Mk6",
    ("mercedes-a200", "W176"): "Mercedes-Benz A-Class (W176)",
    ("mercedes-a200", "W177"): "Mercedes-Benz A-Class (W177)",
    ("mercedes-c200", "W205"): "Mercedes-Benz C-Class (W205)",
    ("mercedes-c200", "W206"): "Mercedes-Benz C-Class (W206)",
    ("mercedes-e220d", "W213"): "Mercedes-Benz E-Class (W213)",
    ("mercedes-e220d", "W214"): "Mercedes-Benz E-Class (W214)",
    ("toyota-corolla-normal", "E170"): "Toyota Corolla (E170)",
    ("toyota-corolla-hybrid", "E210"): "Toyota Corolla (E210)",
    ("toyota-yaris-hybrid", "XP210"): "Toyota Yaris (XP210)",
    ("toyota-rav4-hybrid", "XA50"): "Toyota RAV4 (XA50)",
    ("honda-civic-normal", "FC"): "Honda Civic (tenth generation)",
    ("honda-civic-normal", "FL"): "Honda Civic (eleventh generation)",
    ("nissan-qashqai", "J11"): "Nissan Qashqai",
    ("nissan-qashqai", "J12"): "Nissan Qashqai",
    ("ford-fiesta", "Mk8"): "Ford Fiesta (seventh generation)",
    ("ford-focus", "Mk4"): "Ford Focus (fourth generation)",
    ("audi-a3", "8V"): "Audi A3",
    ("audi-a3", "8Y"): "Audi A3",
}

# JDM (Japonya İthalat) <-> Global isim eşleştirmeleri
JDM_GLOBAL_ALIASES = {
    "demio": "Mazda2",
    "axela": "Mazda3",
    "atenza": "Mazda6",
    "vitz": "Yaris",
    "fit": "Jazz",
    "vezel": "HR-V",
    "march": "Micra",
    "xv": "Crosstrek",
    "passo": "Boon",
}


def _sanitize_slug_part(text: str) -> str:
    """Metni URL ve dosya adına uygun güvenli ASCII slug parçasına çevirir."""
    normalized = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-zA-Z0-9]+", "-", normalized.lower()).strip("-")


def slugify_car(brand: str, model: str, year: int) -> str:
    """Yeni eklenen bir araç için URL-uyumlu ASCII slug anahtarı üretir."""
    return _sanitize_slug_part(f"{brand}-{model}-{year}")


def build_generation_slug_key(base_slug: str, generation_code: str = "", year: int | None = None) -> str:
    """
    Aynı kasa/nesildeki yılların tek bir statik WebP fotoğrafını paylaşması için
    kasa bazlı benzersiz görsel anahtarı üretir (örn: 'bmw-320i-g20', 'suzuki-swift-sport-zc33s').
    Her farklı model/versiyon ve her farklı kasa mutlaka kendine ait ayrı bir anahtar alır.
    """
    clean_base = _sanitize_slug_part(base_slug)
    gen = generation_code or get_generation_code(clean_base, year)
    clean_gen = _sanitize_slug_part(gen)
    if clean_gen:
        return f"{clean_base}-{clean_gen}"
    return f"{clean_base}-std"


def parse_slug_and_year(slug_key: str) -> tuple[str, int | None]:
    """
    Hem kasa bazlı ('bmw-320i-g20') hem eski yıl bazlı ('bmw-320i-2022') anahtarlardan
    temel model slug'ını (ve varsa yılını) güvenli şekilde ayrıştırır.
    """
    # 1. Eski yıl son ekli format kontrolü
    year_match = re.match(r"^(.+)-(\d{4})$", slug_key)
    if year_match:
        return year_match.group(1), int(year_match.group(2))

    # 2. Yerleşik model slug'ları içinde en uzun eşleşmeyi bulur
    for known_slug in sorted(CAR_PHOTO_SOURCES.keys(), key=len, reverse=True):
        if slug_key == known_slug or slug_key.startswith(f"{known_slug}-"):
            return known_slug, None

    # 3. Son parça '-std' ise temizle
    if slug_key.endswith("-std"):
        return slug_key[:-4], None

    return slug_key, None


def get_generation_code(base_slug: str, year: int | None) -> str:
    """Verilen model ve üretim yılı için kesin kasa/şasi kodunu döndürür."""
    if not year:
        return ""
    for start_y, end_y, code in GENERATION_BY_YEAR.get(base_slug, []):
        if start_y <= year <= end_y:
            return code
    return ""


def _get_slug_lock(slug_key: str) -> threading.RLock:
    """Her görsel anahtarı için ayrı (yeniden girilebilir) iş parçacığı kilidi döndürür."""
    with _STATE_LOCK:
        if slug_key not in _SLUG_LOCKS:
            _SLUG_LOCKS[slug_key] = threading.RLock()
        return _SLUG_LOCKS[slug_key]


def _is_valid_local_image(path: str) -> bool:
    """Yerel diske inmiş WebP/JPG/PNG dosyasının geçerli olduğunu doğrular."""
    if not os.path.exists(path) or os.path.getsize(path) < 2048:
        return False
    try:
        with open(path, "rb") as f:
            head = f.read(12)
        return (
            head.startswith(b"\xff\xd8\xff")
            or head.startswith(b"\x89PNG\r\n\x1a\n")
            or (head[:4] == b"RIFF" and head[8:12] == b"WEBP")
        )
    except OSError:
        return False


def has_real_local_photo(slug_key: str) -> tuple[bool, str]:
    """Belirtilen kasa anahtarı için gerçek WebP veya JPG fotoğrafı diskte mevcut mu kontrol eder."""
    webp_path = os.path.join(IMAGES_DIR, f"{slug_key}.webp")
    if _is_valid_local_image(webp_path):
        return True, "webp"
    jpg_path = os.path.join(IMAGES_DIR, f"{slug_key}.jpg")
    if _is_valid_local_image(jpg_path):
        return True, "jpg"
    return False, "svg"


def resolve_local_car_image(slug_key: str) -> tuple[str, str]:
    """
    0 ms Anında Sunum: Ziyaretçi isteklerinde asla dış ağa çıkmadan yalnızca
    yerel diskteki optimize WebP/JPG dosyasını, yoksa o aracın kendi SVG yedeğini döndürür.
    """
    os.makedirs(IMAGES_DIR, exist_ok=True)
    safe_key = _sanitize_slug_part(slug_key)

    # 1. Kasa/nesil için optimize WebP fotoğrafı
    webp_name = f"{safe_key}.webp"
    if _is_valid_local_image(os.path.join(IMAGES_DIR, webp_name)):
        return IMAGES_DIR, webp_name

    # 2. Varsa eski JPG fotoğrafı
    jpg_name = f"{safe_key}.jpg"
    if _is_valid_local_image(os.path.join(IMAGES_DIR, jpg_name)):
        return IMAGES_DIR, jpg_name

    # 3. Sıfır Boş Kart Garantisi: Bu spesifik kasanın görseli yoksa, aynı modelin mevcut gerçek WebP/JPG fotoğrafını göster
    base_slug, _ = parse_slug_and_year(safe_key)
    try:
        prefix = f"{base_slug}-"
        for fname in sorted(os.listdir(IMAGES_DIR), reverse=True):
            if fname.startswith(prefix) and fname.endswith((".webp", ".jpg")):
                if _is_valid_local_image(os.path.join(IMAGES_DIR, fname)):
                    return IMAGES_DIR, fname
    except OSError:
        pass

    # 4. Hiç gerçek fotoğraf yoksa sadece o modelin kendi SVG yedeği
    svg_name = f"{base_slug}.svg"
    if os.path.exists(os.path.join(IMAGES_DIR, svg_name)):
        return IMAGES_DIR, svg_name

    return IMAGES_DIR, "suzuki-swift-normal.svg"


def _optimize_to_webp_bytes(raw_bytes: bytes, target_size: tuple[int, int] = (800, 450)) -> tuple[bytes, str]:
    """
    Pillow ile tüm araç fotoğraflarını standart 800x450 (16:9) oranına kırpıp
    hafif ve hızlı yüklenen WebP (~40 KB) formatına dönüştürür.
    """
    try:
        from io import BytesIO
        from PIL import Image, ImageOps

        with Image.open(BytesIO(raw_bytes)) as img:
            rgb = img.convert("RGB")
            fitted = ImageOps.fit(rgb, target_size, method=Image.Resampling.LANCZOS)
            out = BytesIO()
            fitted.save(out, format="WEBP", quality=82, method=4)
            return out.getvalue(), ".webp"
    except Exception:
        return raw_bytes, ".jpg"


def save_uploaded_car_image(slug_key: str, raw_bytes: bytes) -> bool:
    """
    Ctrl+V yapıştırma, sürükle-bırak veya dosya seçici ile gelen görseli doğrular,
    800x450 WebP olarak sıkıştırıp yerel önbelleğe (<slug_key>.webp) kaydeder.
    """
    if not _is_valid_image_bytes(raw_bytes):
        return False

    os.makedirs(IMAGES_DIR, exist_ok=True)
    safe_key = _sanitize_slug_part(slug_key)
    opt_bytes, ext = _optimize_to_webp_bytes(raw_bytes)
    target_path = os.path.join(IMAGES_DIR, f"{safe_key}{ext}")
    other_ext = ".jpg" if ext == ".webp" else ".webp"
    other_path = os.path.join(IMAGES_DIR, f"{safe_key}{other_ext}")

    slug_lock = _get_slug_lock(safe_key)
    with slug_lock:
        with open(target_path, "wb") as f:
            f.write(opt_bytes)
        if os.path.exists(other_path):
            try:
                os.remove(other_path)
            except OSError:
                pass
    return True


def save_custom_car_image(slug_key: str, image_url: str) -> bool:
    """Dış URL'den SSRF ve 5 MB boyut korumasıyla görsel indirip 800x450 WebP kaydeder."""
    img_bytes = download_image_bytes(image_url)
    if not img_bytes:
        return False
    return save_uploaded_car_image(slug_key, img_bytes)


def _build_search_queries(
    brand: str,
    model: str,
    year: int | None,
    trim_type: str,
    base_slug: str = "",
    generation_code: str = "",
    custom_query: str = "",
) -> list[str]:
    """Marka, model, versiyon, kasa kodu ve JDM/Global karşılığına göre arama sorguları üretir."""
    gen = generation_code or get_generation_code(base_slug, year)
    source = CAR_PHOTO_SOURCES.get(base_slug)
    clean_model = re.sub(r"\(.*?\)", "", model).strip()
    short_model = " ".join(clean_model.split()[:2])

    queries: list[str] = []
    if custom_query:
        queries.append(custom_query.strip())

    # Versiyon (GT/Sport veya Hybrid) özel sorgusu her aracın kendi fotoğrafını almasını sağlar
    if trim_type == "GT / Sport":
        queries.append(f"{brand} {short_model} {gen} sport".strip())
    elif trim_type == "Hybrid":
        queries.append(f"{brand} {short_model} {gen} hybrid".strip())

    if year and gen:
        queries.append(f"{year} {brand} {short_model} {gen}")
        queries.append(f"{brand} {short_model} {gen}")
    if source:
        queries.append(source[1])
        if year:
            queries.append(f"{year} {source[1]}")
    if year:
        queries.append(f"{year} {brand} {short_model}")
    queries.append(f"{brand} {short_model}")

    # JDM model adı geçiyorsa Global karşılığını da arama sorgusuna ekler
    for jdm_key, global_name in JDM_GLOBAL_ALIASES.items():
        if jdm_key in short_model.lower():
            if gen:
                queries.append(f"{brand} {global_name} {gen}")
            if year:
                queries.append(f"{year} {brand} {global_name}")
            queries.append(f"{brand} {global_name}")

    return list(dict.fromkeys(q.strip() for q in queries if q.strip()))


def get_image_candidates_for_car(
    brand: str,
    model: str,
    year: int | None,
    trim_type: str = "Normal",
    base_slug: str = "",
    generation_code: str = "",
    custom_query: str = "",
    limit: int = 4,
) -> list[dict]:
    """Bir araç/kasa için puanlamalı ve doğrulanmış en iyi dış görünüm adaylarını döndürür."""
    gen = generation_code or get_generation_code(base_slug, year)
    queries = _build_search_queries(
        brand=brand,
        model=model,
        year=year,
        trim_type=trim_type,
        base_slug=base_slug,
        generation_code=gen,
        custom_query=custom_query,
    )
    # 1. ÖNCELİK: Resmi Google Custom Search API tanımlıysa doğrudan temiz dış görünüm adayları
    if is_google_image_configured() and not is_google_quota_exceeded():
        primary_q = queries[0] if queries else f"{year or ''} {brand} {model} exterior".strip()
        google_cands = search_google_image_candidates(
            query=f"{primary_q} exterior",
            brand=brand,
            model=model,
            year=year,
            limit=limit,
        )
        if google_cands:
            return google_cands

    # 2. ÖNCELİK (Yedek): Puanlamalı Wikimedia Commons adayları
    return search_scored_commons_candidates(
        search_queries=queries,
        brand=brand,
        model=model,
        year=year,
        trim_type=trim_type,
        generation_code=gen,
        limit=limit,
    )


def ensure_car_image(
    slug_key: str,
    brand: str = "",
    model: str = "",
    year: int | None = None,
    trim_type: str = "Normal",
    generation_code: str = "",
    custom_query: str = "",
    force_refresh: bool = False,
) -> tuple[str, str]:
    """
    Kurulum betiği (download_images.py) ve yeni araç ekleme akışı tarafından kullanılır.
    Her araç kasası için:
      1) Önce editör onaylı Wikipedia nesil kapak fotoğrafını (başka araçta kullanılmamışsa) dener.
      2) Ardından kasa kodu + versiyon + yıl puanlamalı Wikimedia Commons adaylarını tarar.
      3) İndirilen fotoğrafı 800x450 WebP olarak diske kaydeder.
    """
    os.makedirs(IMAGES_DIR, exist_ok=True)
    safe_key = _sanitize_slug_part(slug_key)
    base_slug, parsed_year = parse_slug_and_year(safe_key)
    target_year = year or parsed_year

    if not force_refresh:
        exists, fmt = has_real_local_photo(safe_key)
        if exists:
            return IMAGES_DIR, f"{safe_key}.{fmt}"

    if not brand or not model:
        source = CAR_PHOTO_SOURCES.get(base_slug)
        if source:
            parts = source[0].split()
            brand = brand or parts[0]
            model = model or " ".join(parts[1:])
        else:
            parts = base_slug.split("-")
            brand = brand or (parts[0].title() if parts else "Car")
            model = model or " ".join(parts[1:]).title()

    gen = generation_code or get_generation_code(base_slug, target_year)
    slug_lock = _get_slug_lock(safe_key)

    with slug_lock:
        if not force_refresh:
            exists, fmt = has_real_local_photo(safe_key)
            if exists:
                return IMAGES_DIR, f"{safe_key}.{fmt}"

        with _STATE_LOCK:
            used_snapshot = set(_USED_IMAGE_URLS)

        vision_on = is_ai_vision_verify_enabled()

        # 1. ÖNCELİK: Editör onaylı Wikipedia nesil / model kapak fotoğrafı

        gen_wiki_title = GENERATION_WIKI_PAGES.get((base_slug, gen))
        if not gen_wiki_title and trim_type != "GT / Sport":
            source = CAR_PHOTO_SOURCES.get(base_slug)
            if source:
                gen_wiki_title = source[0]

        if gen_wiki_title:
            wiki_url = fetch_wikipedia_image_url(gen_wiki_title, used_urls=used_snapshot)
            if wiki_url:
                img_bytes = download_image_bytes(wiki_url)
                if img_bytes and (
                    not vision_on
                    or verify_car_image_with_vision(img_bytes, brand, model, target_year, trim_type)
                ):
                    if save_uploaded_car_image(safe_key, img_bytes):
                        with _STATE_LOCK:
                            _USED_IMAGE_URLS.add(wiki_url)
                        return resolve_local_car_image(safe_key)

        # 2. ÖNCELİK: Kasa + versiyon puanlamalı benzersiz Wikimedia Commons araması
        queries = _build_search_queries(
            brand=brand,
            model=model,
            year=target_year,
            trim_type=trim_type,
            base_slug=base_slug,
            generation_code=gen,
            custom_query=custom_query,
        )
        candidates = search_scored_commons_candidates(
            search_queries=queries,
            brand=brand,
            model=model,
            year=target_year,
            trim_type=trim_type,
            generation_code=gen,
            used_urls=used_snapshot,
            limit=5,
        )

        for cand in candidates:
            img_bytes = download_image_bytes(cand["url"])
            if not img_bytes:
                continue
            if vision_on and not verify_car_image_with_vision(
                img_bytes, brand, model, target_year, trim_type
            ):
                continue
            if save_uploaded_car_image(safe_key, img_bytes):
                with _STATE_LOCK:
                    _USED_IMAGE_URLS.add(cand["url"])
                return resolve_local_car_image(safe_key)

        # 3. ÖNCELİK (Son Yedek): Eski kasa için benzersiz görsel bulunamadıysa modelin ana Wikipedia görselini al
        source = CAR_PHOTO_SOURCES.get(base_slug)
        fallback_title = source[0] if source else f"{brand} {model}"
        fallback_url = fetch_wikipedia_image_url(fallback_title, used_urls=set())
        if fallback_url:
            img_bytes = download_image_bytes(fallback_url)
            if img_bytes and save_uploaded_car_image(safe_key, img_bytes):
                return resolve_local_car_image(safe_key)

    return resolve_local_car_image(safe_key)


def download_car_generation_images(gen_records: list[dict], force_refresh: bool = False) -> tuple[int, int]:
    """Veritabanındaki tüm benzersiz araç kasaları için kendi WebP fotoğraflarını indirir."""
    os.makedirs(IMAGES_DIR, exist_ok=True)
    success = 0
    total = len(gen_records)

    for idx, rec in enumerate(gen_records, start=1):
        _, filename = ensure_car_image(
            slug_key=rec["slug_key"],
            brand=rec["brand"],
            model=rec["model"],
            year=rec["year"],
            trim_type=rec.get("trim_type", "Normal"),
            generation_code=rec.get("generation_code", ""),
            force_refresh=force_refresh,
        )
        if filename.endswith((".webp", ".jpg")):
            print(f"  [{idx:03d}/{total}] HAZIR (WebP): {filename}")
            success += 1
        else:
            print(f"  [{idx:03d}/{total}] YEDEK SVG: {rec['slug_key']}")
        polite_delay()

    return success, total
