from functools import wraps
from flask import Blueprint, current_app, jsonify, request
from app.services.admin_service import (
    is_valid_admin_token,
    get_admin_dashboard,
    approve_pending_car,
    reject_pending_car,
    resolve_report,
    dismiss_report,
)
from app.services.rate_limit_service import check_rate_limit

# Sadece Yönetici (Admin) Onay Kuyruğu ve Moderasyon rotalarını barındıran Blueprint
admin_bp = Blueprint("admin", __name__)


def _admin_client_ip() -> str:
    """Proxy güven ayarına göre istemci IP adresini güvenli şekilde okur."""
    if current_app.config.get("TRUST_PROXY_HEADERS", False):
        forwarded = request.headers.get("X-Forwarded-For", "")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.remote_addr or "127.0.0.1"


def require_admin(fn):
    """Yönetici anahtarını doğrular ve brute-force denemelerine karşı hız sınırı uygular."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        limit = current_app.config.get("RATE_LIMIT_ADMIN_PER_MIN", 12)
        ok, retry_after, _ = check_rate_limit("admin_auth", _admin_client_ip(), limit, 60)
        if not ok:
            return jsonify({
                "error": f"Çok fazla yönetici isteği gönderildi. {retry_after} saniye sonra tekrar deneyin."
            }), 429

        token = request.headers.get("X-Admin-Token")
        if not is_valid_admin_token(token):
            return jsonify({"error": "Yetkisiz erişim. Geçerli yönetici anahtarı gerekli."}), 401
        return fn(*args, **kwargs)
    return wrapper


@admin_bp.route("/dashboard", methods=["GET"])
@require_admin
def api_admin_dashboard():
    """Onay bekleyen araçları ve açık topluluk bildirimlerini döndürür."""
    return jsonify(get_admin_dashboard()), 200


@admin_bp.route("/cars/<int:car_id>/approve", methods=["POST"])
@require_admin
def api_admin_approve_car(car_id: int):
    """Bekleyen bir aracı onaylayarak katalogda yayına alır."""
    approved = approve_pending_car(car_id)
    if not approved:
        return jsonify({"error": "Araç bulunamadı."}), 404
    return jsonify({"message": "Araç onaylandı ve katalogda yayınlandı.", "car": approved}), 200


@admin_bp.route("/cars/<int:car_id>/reject", methods=["POST"])
@require_admin
def api_admin_reject_car(car_id: int):
    """Bekleyen veya hatalı bir aracı reddedip kuyruktan siler."""
    ok = reject_pending_car(car_id)
    if not ok:
        return jsonify({"error": "Araç bulunamadı."}), 404
    return jsonify({"message": "Araç reddedildi ve silindi."}), 200


@admin_bp.route("/reports/<int:report_id>/resolve", methods=["POST"])
@require_admin
def api_admin_resolve_report(report_id: int):
    """Açık bir hata bildirimini çözer (isteğe bağlı olarak önerilen KKTC fiyatını uygular)."""
    payload = request.get_json(silent=True) or {}
    apply_price = bool(payload.get("apply_suggested_price", False))
    updated = resolve_report(report_id, apply_suggested_price=apply_price)
    if not updated:
        return jsonify({"error": "Bildirim bulunamadı."}), 404
    return jsonify({"message": "Bildirim çözüldü olarak işaretlendi.", "report": updated}), 200


@admin_bp.route("/reports/<int:report_id>/dismiss", methods=["POST"])
@require_admin
def api_admin_dismiss_report(report_id: int):
    """Geçersiz bir hata bildirimini kapatır."""
    updated = dismiss_report(report_id)
    if not updated:
        return jsonify({"error": "Bildirim bulunamadı."}), 404
    return jsonify({"message": "Bildirim kapatıldı.", "report": updated}), 200


@admin_bp.route("/photo-studio", methods=["GET"])
@require_admin
def api_admin_photo_studio():
    """Kasa Fotoğraf Stüdyosu için tüm benzersiz araç kasalarının görsel durumunu döndürür."""
    from app.services.admin_service import get_photo_studio_items
    return jsonify(get_photo_studio_items()), 200


@admin_bp.route("/photo-studio/<slug_key>/upload", methods=["POST"])
@require_admin
def api_admin_studio_upload(slug_key: str):
    """
    Admin Kasa Fotoğraf Stüdyosu: Ctrl+V yapıştırılan, sürüklenip bırakılan veya
    dosya seçilen görseli (ya da URL'yi) 800x450 WebP olarak kaydeder.
    Aynı kasaya ait tüm yıllar tek seferde güncellenir.
    """
    import time
    from app.services.image_service import save_uploaded_car_image, save_custom_car_image

    file = request.files.get("image")
    if file and file.filename:
        ok = save_uploaded_car_image(slug_key, file.read())
    else:
        payload = request.get_json(silent=True) or {}
        image_url = str(payload.get("image_url", "")).strip()
        if not image_url.startswith(("http://", "https://")):
            return jsonify({"error": "Lütfen bir görsel yapıştırın (Ctrl+V), yükleyin veya geçerli URL girin."}), 400
        ok = save_custom_car_image(slug_key, image_url)

    if not ok:
        return jsonify({"error": "Geçersiz görsel dosyası. Yalnızca JPG, PNG veya WebP desteklenir."}), 400

    fresh_url = f"/car-image/{slug_key}?v={int(time.time())}"
    return jsonify({
        "message": "Kasa fotoğrafı 800x450 WebP olarak kaydedildi (tüm yıllar güncellendi).",
        "slug_key": slug_key,
        "image_url": fresh_url,
    }), 200
