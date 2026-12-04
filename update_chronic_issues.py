from app import create_app, db
from app.models.car import Car, ChronicIssue
from app.services.image_service import parse_slug_and_year
from app.services.chronic_issues_data import get_real_chronic_issues, REAL_CHRONIC_ISSUES


def update_all_chronic_issues() -> None:
    """
    Mevcut veritabanındaki araçları ve yerel fotoğrafları hiç bozmadan,
    tüm araçların kronik sorunlarını kasa ve motor koduna göre gerçek verilerle günceller.
    """
    app = create_app()
    with app.app_context():
        cars = Car.query.all()
        updated_count = 0

        for car in cars:
            slug_key = car.image_url.replace("/car-image/", "")
            base_slug, _ = parse_slug_and_year(slug_key)

            # Sadece katalog tanımlı araçların kroniklerini yeniler (elle/AI ile eklenen özel araçlara dokunmaz)
            if base_slug not in REAL_CHRONIC_ISSUES:
                continue

            real_issues = get_real_chronic_issues(base_slug, car.year)

            # Eski kayıtları temizleyip kasa/yıl bazlı gerçek kronikleri yazar
            ChronicIssue.query.filter_by(car_id=car.id).delete()
            for title, desc, sev in real_issues:
                db.session.add(
                    ChronicIssue(
                        car_id=car.id,
                        title=title,
                        description=desc,
                        severity=sev,
                    )
                )
            updated_count += 1

        db.session.commit()
        print(f"[TAMAM] {updated_count} aracın kronik sorunları kasa/motor bazlı gerçek verilerle güncellendi.")


if __name__ == "__main__":
    update_all_chronic_issues()
