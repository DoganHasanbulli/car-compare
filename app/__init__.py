from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine
from config import Config
from app.services.security_service import apply_security_headers

# Veritabanı nesnesi global olarak tanımlanır, uygulama içinde başlatılır
db = SQLAlchemy()


@event.listens_for(Engine, "connect")
def _set_sqlite_wal_mode(dbapi_connection, _connection_record):
    """SQLite veritabanında eşzamanlı okuma/yazma performansını artırmak için WAL modunu açar."""
    module_name = type(dbapi_connection).__module__
    if "sqlite" in module_name:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA synchronous=NORMAL;")
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.close()


def create_app() -> Flask:
    """Flask uygulamasını App Factory deseniyle oluşturur ve yapılandırır."""
    app = Flask(__name__)
    app.config.from_object(Config)

    # SQLAlchemy eklentisini Flask uygulamasına bağlar
    db.init_app(app)

    # Modellerin SQLAlchemy tarafından tanınması için içe aktarılır
    from app.models.car import Car, ChronicIssue, CarReport  # noqa: F401

    # Sayfa, Genel API ve Yönetici (Admin) Blueprint rotalarını kaydeder (SoC ayrımı)
    from app.routes.page_routes import page_bp
    from app.routes.api_routes import api_bp
    from app.routes.admin_routes import admin_bp

    app.register_blueprint(page_bp)
    app.register_blueprint(api_bp, url_prefix="/api")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")

    # Tüm yanıtlara siber güvenlik başlıklarını (CSP, X-Frame-Options vb.) uygular
    app.after_request(apply_security_headers)

    # Uygulama bağlamı içinde veritabanı tablolarını (yoksa) oluşturur
    with app.app_context():
        db.create_all()

    return app
