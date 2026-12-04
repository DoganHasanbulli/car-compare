from datetime import datetime, timezone
from app import db

# Görsel URL'lerine eklenen önbellek sürümü. Fotoğraflar yenilendiğinde bu değer
# artırılarak tarayıcıların eski (yer tutucu/boş) yanıtları kullanması engellenir.
IMAGE_CACHE_VERSION = "20261204"


def _utc_now() -> datetime:
    """Zaman damgaları için güncel UTC saatini döndürür."""
    return datetime.now(timezone.utc)


class Car(db.Model):
    """
    Araçların teknik özelliklerini, versiyon tipini, KKTC bütçesini (£),
    doğrulama durumunu (status) ve veri kaynağını (source) tutan ana tablo.
    """

    __tablename__ = "cars"

    # Birincil anahtar (otomatik artan kimlik)
    id = db.Column(db.Integer, primary_key=True)

    # Marka, model, versiyon tipi (Normal / Hybrid / GT / Sport) ve üretim yılı
    brand = db.Column(db.String(50), nullable=False, index=True)
    model = db.Column(db.String(120), nullable=False)
    trim_type = db.Column(db.String(30), nullable=False, default="Normal", index=True)
    year = db.Column(db.Integer, nullable=False, index=True)
    generation_code = db.Column(db.String(40), nullable=False, default="")

    # Karşılaştırma için sayısal fabrika ve piyasa verileri
    horsepower = db.Column(db.Integer, nullable=False)       # Motor gücü (HP)
    top_speed = db.Column(db.Integer, nullable=False)        # Maksimum hız (km/s)
    zero_to_hundred = db.Column(db.Float, nullable=False)    # 0-100 km/s hızlanma (saniye)
    fuel_consumption = db.Column(db.Float, nullable=False)   # 100 km'de yakıt tüketimi (Litre)
    price = db.Column(db.Integer, nullable=False)            # Ortalama KKTC piyasa fiyatı (GBP / £)

    # Araç fotoğrafı için akıllı görsel uç noktası (/car-image/<slug>-<year>)
    image_url = db.Column(db.String(255), nullable=False)

    # Veri bütünlüğü ve moderasyon alanları
    # status: "approved" (yayında), "pending" (onay bekliyor), "rejected" (reddedildi)
    # source: "official" (yerleşik/admin), "ai_verified" (AI + mantık doğrulamalı), "community" (kullanıcı)
    status = db.Column(db.String(20), nullable=False, default="approved", index=True)
    source = db.Column(db.String(20), nullable=False, default="official")
    created_at = db.Column(db.DateTime, nullable=False, default=_utc_now)

    # Bire-çok ilişki: Bir aracın birden fazla kronik sorunu olabilir
    chronic_issues = db.relationship(
        "ChronicIssue",
        backref="car",
        lazy=True,
        cascade="all, delete-orphan",
    )

    # Bire-çok ilişki: Kullanıcıların bu araç için gönderdiği hata / fiyat güncelleme bildirimleri
    reports = db.relationship(
        "CarReport",
        backref="car",
        lazy=True,
        cascade="all, delete-orphan",
    )

    def to_dict(self) -> dict:
        """Model nesnesini JSON API yanıtları için sözlük (dict) yapısına çevirir."""
        return {
            "id": self.id,
            "brand": self.brand,
            "model": self.model,
            "trim_type": self.trim_type,
            "generation_code": self.generation_code,
            "full_name": f"{self.brand} {self.model} ({self.year})",
            "year": self.year,
            "horsepower": self.horsepower,
            "top_speed": self.top_speed,
            "zero_to_hundred": self.zero_to_hundred,
            "fuel_consumption": self.fuel_consumption,
            "price": self.price,
            "image_url": (
                f"{self.image_url}?v={IMAGE_CACHE_VERSION}"
                if self.image_url and "?" not in self.image_url
                else self.image_url
            ),
            "status": self.status,
            "source": self.source,
            "is_verified": self.status == "approved" and self.source in ("official", "ai_verified"),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "chronic_issues": [issue.to_dict() for issue in self.chronic_issues],
        }


class ChronicIssue(db.Model):
    """Araçlara ait bilinen kronik sorunları tutan tablo."""

    __tablename__ = "chronic_issues"

    # Birincil anahtar
    id = db.Column(db.Integer, primary_key=True)

    # Bağlı olduğu aracın kimliği (Yabancı Anahtar)
    car_id = db.Column(db.Integer, db.ForeignKey("cars.id"), nullable=False)

    # Sorun başlığı, kısa açıklaması ve ciddiyet seviyesi (Düşük, Orta, Yüksek)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=False)
    severity = db.Column(db.String(20), nullable=False, default="Orta")

    def to_dict(self) -> dict:
        """Kronik sorun nesnesini JSON formatı için sözlüğe çevirir."""
        sev_map = {"Düşük": "low", "Orta": "mid", "Yüksek": "high"}
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "severity": self.severity,
            "severity_code": sev_map.get(self.severity, "mid"),
        }


class CarReport(db.Model):
    """Topluluk tarafından gönderilen hata ve KKTC fiyat güncelleme bildirimlerini tutan tablo."""

    __tablename__ = "car_reports"

    # Birincil anahtar
    id = db.Column(db.Integer, primary_key=True)

    # Bildirimin ait olduğu aracın kimliği
    car_id = db.Column(db.Integer, db.ForeignKey("cars.id"), nullable=False, index=True)

    # Bildirim kategorisi: "fiyat", "teknik", "fotograf", "kronik"
    report_type = db.Column(db.String(30), nullable=False, default="fiyat")

    # Kullanıcının açıklama metni ve (varsa) önerdiği güncel KKTC fiyatı (£)
    message = db.Column(db.Text, nullable=False)
    suggested_price = db.Column(db.Integer, nullable=True)

    # Bildirim durumu: "open" (açık), "resolved" (çözüldü), "dismissed" (reddedildi)
    status = db.Column(db.String(20), nullable=False, default="open", index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=_utc_now)

    def to_dict(self) -> dict:
        """Hata bildirim kaydını Yönetici Paneli JSON yanıtı için sözlüğe çevirir."""
        return {
            "id": self.id,
            "car_id": self.car_id,
            "car_name": self.car.full_name if self.car else f"Araç #{self.car_id}",
            "current_price": self.car.price if self.car else None,
            "report_type": self.report_type,
            "message": self.message,
            "suggested_price": self.suggested_price,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
