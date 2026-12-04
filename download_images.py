import sys
from app import create_app
from app.models.car import Car
from app.services.image_service import (
    ensure_car_image,
    has_real_local_photo,
)


def main() -> None:
    """
    Veritabanındaki tüm benzersiz araç kasalarının 800x450 WebP fotoğraflarını
    doğrudan Wikipedia ve Wikimedia Commons üzerinden indirir.
    Kullanım:
      python download_images.py          -> Eksik kasaları indirir
      python download_images.py --force  -> Mevcut fotoğrafları da yeniler
    """
    force_refresh = "--force" in sys.argv
    app = create_app()

    with app.app_context():
        cars = Car.query.order_by(Car.brand.asc(), Car.model.asc(), Car.year.desc()).all()
        unique_generations: dict[str, dict] = {}

        for car in cars:
            slug_key = car.image_url.replace("/car-image/", "")
            if slug_key not in unique_generations:
                unique_generations[slug_key] = {
                    "slug_key": slug_key,
                    "brand": car.brand,
                    "model": car.model,
                    "year": car.year,
                    "trim_type": car.trim_type,
                    "generation_code": car.generation_code or "",
                }

        pending: list[dict] = []
        already_ready = 0
        for rec in unique_generations.values():
            exists, _ = has_real_local_photo(rec["slug_key"])
            if exists and not force_refresh:
                already_ready += 1
            else:
                pending.append(rec)

        print(f"[WIKIPEDIA / WIKIMEDIA] Toplam kasa: {len(unique_generations)} | Hazır: {already_ready} | İndirilecek: {len(pending)}")
        if not pending:
            print("Tüm araç fotoğrafları zaten hazır!")
            return

        downloaded = 0
        for idx, rec in enumerate(pending, start=1):
            _, filename = ensure_car_image(
                slug_key=rec["slug_key"],
                brand=rec["brand"],
                model=rec["model"],
                year=rec["year"],
                trim_type=rec["trim_type"],
                generation_code=rec["generation_code"],
                force_refresh=force_refresh,
            )
            if filename.endswith((".webp", ".jpg")):
                print(f"  [{idx:03d}/{len(pending)}] HAZIR: {filename}")
                downloaded += 1
            else:
                print(f"  [{idx:03d}/{len(pending)}] YEDEK SVG: {rec['slug_key']}")

        print(f"\nTamamlandı: {downloaded}/{len(pending)} araç fotoğrafı Wikipedia/Wikimedia üzerinden indirildi.")


if __name__ == "__main__":
    main()
