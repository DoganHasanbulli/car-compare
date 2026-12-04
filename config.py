import os
from dotenv import load_dotenv

# .env dosyasındaki gizli değişkenleri ortama yükler
load_dotenv()


class Config:
    """Uygulamanın temel yapılandırma, siber güvenlik ve hız sınırı ayarlarını tutan sınıf."""

    # Oturum ve güvenlik işlemleri için gizli anahtar
    SECRET_KEY = os.getenv("SECRET_KEY", "varsayilan-gelistirme-anahtari")

    # Veritabanı bağlantı yolu (.env yoksa instance/cars.db kullanılır)
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///cars.db")

    # Gereksiz bellek tüketimini önlemek için değişiklik takibini kapatır
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Yükleme boyutu üst sınırı (DoS koruması: varsayılan 5 MB)
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_IMAGE_UPLOAD_MB", "5")) * 1024 * 1024

    # Yalnızca güvenilir reverse proxy arkasında X-Forwarded-For başlığına izin verilir
    TRUST_PROXY_HEADERS = os.getenv("TRUST_PROXY_HEADERS", "false").strip().lower() == "true"

    # Yönetici (Admin) onay paneli erişim anahtarı
    ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "kktc-admin-2026").strip()

    # AI Otomatik Ekleme ile üretilen ve mantık kalkanından geçen araçların otomatik onayı
    AUTO_APPROVE_AI_CARS = os.getenv("AUTO_APPROVE_AI_CARS", "true").strip().lower() == "true"

    # IP bazlı hız sınırı (rate-limit) varsayılan limitleri
    RATE_LIMIT_AI_PER_MIN = int(os.getenv("RATE_LIMIT_AI_PER_MIN", "6"))
    RATE_LIMIT_AI_PER_DAY = int(os.getenv("RATE_LIMIT_AI_PER_DAY", "80"))
    RATE_LIMIT_CREATE_PER_MIN = int(os.getenv("RATE_LIMIT_CREATE_PER_MIN", "5"))
    RATE_LIMIT_REPORT_PER_MIN = int(os.getenv("RATE_LIMIT_REPORT_PER_MIN", "5"))
    RATE_LIMIT_ADMIN_PER_MIN = int(os.getenv("RATE_LIMIT_ADMIN_PER_MIN", "12"))
