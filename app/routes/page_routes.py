from flask import Blueprint, render_template, send_from_directory, abort, make_response
from app.services.car_service import get_all_brands, get_all_years, get_car_by_image_slug
from app.services.image_service import (
    ensure_car_image,
    parse_slug_and_year,
    CAR_PHOTO_SOURCES,
)

# Sadece HTML sayfalarını ve otomatik Wikipedia/Wikimedia araç görsellerini sunan Blueprint
page_bp = Blueprint("pages", __name__)


@page_bp.route("/")
def index():
    """Ana katalog ve karşılaştırma sayfasını marka ve yıl listeleriyle döndürür."""
    brands = get_all_brands()
    years = get_all_years()
    return render_template("index.html", brands=brands, years=years)


@page_bp.route("/car-image/<slug_key>")
def serve_car_image(slug_key: str):
    """
    Araç fotoğrafını yerel önbellekten (WebP/JPG) anında sunar.
    Henüz diske indirilmemişse otomatik olarak Wikipedia/Wikimedia üzerinden indirip
    yerel önbelleğe kaydeder ve tarayıcıya sunar.
    """
    base_slug, year = parse_slug_and_year(slug_key)
    car = get_car_by_image_slug(slug_key)

    if not car and base_slug not in CAR_PHOTO_SOURCES:
        abort(404)

    directory, filename = ensure_car_image(
        slug_key=slug_key,
        brand=car.brand if car else "",
        model=car.model if car else "",
        year=car.year if car else year,
        trim_type=car.trim_type if car else "Normal",
        generation_code=(car.generation_code if car else ""),
    )
    response = make_response(
        send_from_directory(directory, filename, mimetype=_image_mimetype(filename))
    )
    response.headers["Cache-Control"] = "public, max-age=604800"
    return response


def _image_mimetype(filename: str) -> str:
    """Sunulan görselin uzantısına göre doğru MIME türünü döndürür.

    Windows'ta .webp kayıtlı olmayabildiği için send_from_directory aksi halde
    application/octet-stream gönderir; nosniff ile birlikte görsel gösterilemez.
    """
    lower = filename.lower()
    if lower.endswith(".webp"):
        return "image/webp"
    if lower.endswith(".png"):
        return "image/png"
    if lower.endswith((".jpg", ".jpeg")):
        return "image/jpeg"
    if lower.endswith(".svg"):
        return "image/svg+xml"
    return "application/octet-stream"
