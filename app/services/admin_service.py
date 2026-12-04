from flask import current_app
from app import db
from app.models.car import Car, CarReport
from app.services.security_service import constant_time_compare


def is_valid_admin_token(token: str | None) -> bool:
    """İstek başlığından gelen yönetici anahtarını sabit zamanlı karşılaştırma ile doğrular."""
    expected = current_app.config.get("ADMIN_TOKEN", "")
    return constant_time_compare(token, expected)


def get_admin_dashboard() -> dict:
    """Onay bekleyen araçları, açık hata bildirimlerini ve özet istatistikleri döndürür."""
    pending_cars = (
        Car.query.filter_by(status="pending")
        .order_by(Car.created_at.desc())
        .all()
    )
    open_reports = (
        CarReport.query.filter_by(status="open")
        .order_by(CarReport.created_at.desc())
        .all()
    )
    approved_count = Car.query.filter_by(status="approved").count()

    return {
        "stats": {
            "approved_cars": approved_count,
            "pending_cars": len(pending_cars),
            "open_reports": len(open_reports),
        },
        "pending_cars": [car.to_dict() for car in pending_cars],
        "open_reports": [rep.to_dict() for rep in open_reports],
    }


def approve_pending_car(car_id: int) -> dict | None:
    """Onay bekleyen aracı 'approved' durumuna geçirerek katalogda yayınlar."""
    car = Car.query.get(car_id)
    if not car:
        return None
    car.status = "approved"
    car.source = "official"
    db.session.commit()
    return car.to_dict()


def reject_pending_car(car_id: int) -> bool:
    """Onay bekleyen veya hatalı aracı veritabanından kaldırır."""
    car = Car.query.get(car_id)
    if not car:
        return False
    db.session.delete(car)
    db.session.commit()
    return True


def resolve_report(report_id: int, apply_suggested_price: bool = False) -> dict | None:
    """Açık bir hata bildirimini çözüldü olarak işaretler ve istenirse yeni fiyatı uygular."""
    report = CarReport.query.get(report_id)
    if not report:
        return None

    if apply_suggested_price and report.suggested_price and report.car:
        report.car.price = report.suggested_price

    report.status = "resolved"
    db.session.commit()
    return report.to_dict()


def dismiss_report(report_id: int) -> dict | None:
    """Geçersiz veya gereksiz hata bildirimini kapatır."""
    report = CarReport.query.get(report_id)
    if not report:
        return None
    report.status = "dismissed"
    db.session.commit()
    return report.to_dict()


def get_photo_studio_items() -> dict:
    """
    Admin Panelindeki 'Kasa Fotoğraf Stüdyosu' için veritabanındaki tüm benzersiz
    araç kasalarını, hangi yılları kapsadığını ve gerçek WebP fotoğrafı durumunu döndürür.
    """
    from app.services.image_service import has_real_local_photo

    cars = Car.query.order_by(Car.brand.asc(), Car.model.asc(), Car.year.desc()).all()
    grouped: dict[str, dict] = {}

    for car in cars:
        slug_key = car.image_url.replace("/car-image/", "")
        if slug_key not in grouped:
            has_real, fmt = has_real_local_photo(slug_key)
            grouped[slug_key] = {
                "slug_key": slug_key,
                "brand": car.brand,
                "model": car.model,
                "trim_type": car.trim_type,
                "generation_code": car.generation_code or "Standart",
                "image_url": car.image_url,
                "years": [car.year],
                "has_real_photo": has_real,
                "format": fmt,
            }
        else:
            grouped[slug_key]["years"].append(car.year)

    items = []
    real_count = 0
    for item in grouped.values():
        ys = sorted(item["years"])
        item["year_range"] = f"{ys[0]}–{ys[-1]}" if len(ys) > 1 else str(ys[0])
        item["car_count"] = len(ys)
        del item["years"]
        if item["has_real_photo"]:
            real_count += 1
        items.append(item)

    return {
        "stats": {
            "total": len(items),
            "ready": real_count,
            "missing": len(items) - real_count,
        },
        "items": items,
    }
