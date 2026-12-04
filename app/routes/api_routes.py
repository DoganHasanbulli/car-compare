import time
from flask import Blueprint, current_app, jsonify, request
from app.services.car_service import (
    get_all_cars,
    get_car_by_id,
    compare_cars_by_ids,
    create_car,
    create_car_with_ai_only,
    submit_car_report,
    get_grouped_models,
    get_curated_collections,
    recommend_cars,
    get_single_car_profile,
)
from app.services.image_service import (
    get_image_candidates_for_car,
    save_custom_car_image,
    save_uploaded_car_image,
    parse_slug_and_year,
)
from app.services.rate_limit_service import check_rate_limit
from app.services.admin_service import is_valid_admin_token
from app.clients.google_image_client import is_google_image_configured
from app.clients.ai_car_client import (
    is_ai_configured,
    get_active_ai_provider,
    generate_car_profile_with_provider,
)

# Sadece JSON veri döndüren genel REST API Blueprint'i
api_bp = Blueprint("api", __name__)


def _client_ip() -> str:
    """Hız sınırı atlatma saldırılarını önlemek için X-Forwarded-For'a sadece TRUST_PROXY_HEADERS açıksa güvenir."""
    if current_app.config.get("TRUST_PROXY_HEADERS", False):
        forwarded = request.headers.get("X-Forwarded-For", "")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.remote_addr or "127.0.0.1"


def _enforce_ai_limits():
    """Ücretsiz Groq/Gemini API kotasını korumak için dakikalık ve günlük hız sınırını uygular."""
    ip = _client_ip()
    per_min = current_app.config.get("RATE_LIMIT_AI_PER_MIN", 6)
    per_day = current_app.config.get("RATE_LIMIT_AI_PER_DAY", 80)

    ok_min, retry_min, _ = check_rate_limit("ai_min", ip, per_min, 60)
    if not ok_min:
        return jsonify({
            "error": f"Dakikalık AI kullanım limitine ulaştınız. Lütfen {retry_min} saniye sonra tekrar deneyin.",
            "retry_after": retry_min,
        }), 429

    ok_day, retry_day, _ = check_rate_limit("ai_day", ip, per_day, 86400)
    if not ok_day:
        return jsonify({
            "error": "Günlük ücretsiz AI kullanım kotanız doldu. Yarın tekrar deneyebilirsiniz.",
            "retry_after": retry_day,
        }), 429
    return None


@api_bp.route("/system/status", methods=["GET"])
def api_system_status():
    """Aktif AI motorunu ve hız sınırı özetini döndürür (API anahtarlarını asla sızdırmaz)."""
    provider = get_active_ai_provider()
    return jsonify({
        "ai_provider": provider,
        "ai_ready": provider != "none",
        "google_image_ready": is_google_image_configured(),
        "auto_approve_ai": current_app.config.get("AUTO_APPROVE_AI_CARS", True),
        "limits": {
            "ai_per_minute": current_app.config.get("RATE_LIMIT_AI_PER_MIN", 6),
            "ai_per_day": current_app.config.get("RATE_LIMIT_AI_PER_DAY", 80),
        },
    }), 200


@api_bp.route("/cars", methods=["GET"])
def api_list_cars():
    """Onaylı araç listesini JSON olarak döndürür."""
    search_query = request.args.get("q", "", type=str)
    brand_filter = request.args.get("brand", "", type=str)
    year_filter = request.args.get("year", default=None, type=int)
    trim_filter = request.args.get("trim", "", type=str)

    cars = get_all_cars(
        search_query=search_query,
        brand_filter=brand_filter,
        year_filter=year_filter,
        trim_filter=trim_filter,
    )
    return jsonify({"count": len(cars), "cars": cars}), 200


@api_bp.route("/cars", methods=["POST"])
def api_create_car():
    """
    Yeni bir aracı Mantık & Fizik Kalkanından geçirerek kaydeder.
    Yönetici anahtarı yoksa topluluk kaydı olarak 'pending' (Onay Kuyruğu) durumuna alınır.
    """
    limit_per_min = current_app.config.get("RATE_LIMIT_CREATE_PER_MIN", 5)
    ok, retry_after, _ = check_rate_limit("create_car", _client_ip(), limit_per_min, 60)
    if not ok:
        return jsonify({
            "error": f"Çok sık araç ekleme isteği gönderdiniz. {retry_after} saniye sonra tekrar deneyin."
        }), 429

    payload = request.get_json(silent=True) or {}
    is_admin = is_valid_admin_token(request.headers.get("X-Admin-Token"))

    try:
        created = create_car(payload, is_admin=is_admin, ai_auto_mode=False)
        msg = (
            "Araç onaylı olarak kataloğa eklendi."
            if created["status"] == "approved"
            else "Araç mantık kontrolünden geçti ve yönetici onay kuyruğuna alındı."
        )
        return jsonify({"message": msg, "car": created}), 201
    except ValueError as err:
        return jsonify({"error": str(err)}), 400
    except Exception as err:
        return jsonify({"error": f"Araç eklenirken beklenmeyen bir hata oluştu: {err}"}), 500


@api_bp.route("/cars/ai-quick-add", methods=["POST"])
def api_ai_quick_add():
    """
    Sıfır Manuel Girişli Akış: Kullanıcı sadece Marka, Model ve Yıl gönderir.
    Backend Groq/Gemini AI ile teknik verileri, Wikimedia ile kasa doğrulamalı fotoğrafı bulur,
    Mantık Kalkanından geçirip aracı otomatik kaydeder.
    """
    limit_resp = _enforce_ai_limits()
    if limit_resp:
        return limit_resp

    payload = request.get_json(silent=True) or {}
    brand = str(payload.get("brand", "")).strip()
    model = str(payload.get("model", "")).strip()
    try:
        year = int(payload.get("year", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "Geçerli bir üretim yılı girin."}), 400

    is_admin = is_valid_admin_token(request.headers.get("X-Admin-Token"))

    try:
        created, provider = create_car_with_ai_only(brand, model, year, is_admin=is_admin)
        provider_label = "Groq AI" if provider == "groq" else "Gemini AI"
        msg = (
            f"{created['full_name']} ({provider_label}) ile doğrulandı ve kataloğa eklendi!"
            if created["status"] == "approved"
            else f"{created['full_name']} ({provider_label}) ile hazırlandı ve yönetici onay kuyruğuna alındı."
        )
        return jsonify({"message": msg, "provider": provider, "car": created}), 201
    except ValueError as err:
        return jsonify({"error": str(err)}), 400
    except RuntimeError as err:
        return jsonify({"error": str(err)}), 503
    except Exception as err:
        return jsonify({"error": f"Otomatik araç ekleme sırasında hata oluştu: {err}"}), 500


@api_bp.route("/cars/ai-autofill", methods=["POST"])
def api_ai_autofill_car():
    """
    Önizleme/Düzenleme Akışı: Marka, model ve yıla göre Groq/Gemini AI teknik verilerini
    ve o kasa/yıl için puanlamalı en iyi 4 fotoğraf adayını döndürür.
    """
    limit_resp = _enforce_ai_limits()
    if limit_resp:
        return limit_resp

    payload = request.get_json(silent=True) or {}
    brand = str(payload.get("brand", "")).strip()
    model = str(payload.get("model", "")).strip()

    try:
        year = int(payload.get("year", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "Geçerli bir üretim yılı girin."}), 400

    if not brand or not model or not (1990 <= year <= 2030):
        return jsonify({"error": "Lütfen geçerli bir marka, model ve yıl (1990-2030) girin."}), 400

    ai_used = False
    ai_profile = None
    provider = "none"
    ai_note = ""

    if is_ai_configured():
        ai_profile, provider = generate_car_profile_with_provider(brand, model, year)
        if ai_profile:
            ai_used = True
        else:
            ai_note = "AI servisine şu an ulaşılamadı; fotoğraf adayları bulundu, verileri manuel girebilirsiniz."
    else:
        ai_note = (
            "Doğrulanmış yıl fotoğrafları bulundu. Otomatik doldurma için "
            ".env dosyasına ücretsiz GROQ_API_KEY (veya GEMINI_API_KEY) ekleyin."
        )

    trim_type = (ai_profile or {}).get("trim_type", "Normal")
    gen_code = (ai_profile or {}).get("generation_code", "")
    img_query = (ai_profile or {}).get("image_search_query", "")

    candidates = get_image_candidates_for_car(
        brand=brand,
        model=model,
        year=year,
        trim_type=trim_type,
        generation_code=gen_code,
        custom_query=img_query,
        limit=4,
    )

    return jsonify({
        "ai_used": ai_used,
        "provider": provider,
        "note": ai_note,
        "profile": ai_profile,
        "image_candidates": candidates,
    }), 200


@api_bp.route("/cars/<int:car_id>/report", methods=["POST"])
def api_report_car(car_id: int):
    """Kullanıcıların bir araçtaki hatalı bilgiyi veya eski KKTC fiyatını bildirmesini sağlar."""
    limit_per_min = current_app.config.get("RATE_LIMIT_REPORT_PER_MIN", 5)
    ok, retry_after, _ = check_rate_limit("report_car", _client_ip(), limit_per_min, 60)
    if not ok:
        return jsonify({
            "error": f"Çok sık bildirim gönderdiniz. {retry_after} saniye sonra tekrar deneyin."
        }), 429

    payload = request.get_json(silent=True) or {}
    try:
        report = submit_car_report(car_id, payload)
        return jsonify({"message": "Bildiriminiz yönetici kuyruğuna iletildi. Teşekkürler!", "report": report}), 201
    except LookupError as err:
        return jsonify({"error": str(err)}), 404
    except ValueError as err:
        return jsonify({"error": str(err)}), 400


@api_bp.route("/cars/<int:car_id>/image-candidates", methods=["GET"])
def api_get_car_image_candidates(car_id: int):
    """Mevcut bir aracın fotoğrafını değiştirmek için o yıl ve kasaya özel adayları döndürür."""
    car = get_car_by_id(car_id)
    if not car:
        return jsonify({"error": "Araç bulunamadı."}), 404

    slug_key = car.image_url.replace("/car-image/", "")
    base_slug, _ = parse_slug_and_year(slug_key)

    candidates = get_image_candidates_for_car(
        brand=car.brand,
        model=car.model,
        year=car.year,
        trim_type=car.trim_type,
        base_slug=base_slug,
        generation_code=car.generation_code,
        limit=4,
    )
    return jsonify({"car_id": car.id, "candidates": candidates}), 200


@api_bp.route("/cars/<int:car_id>/set-image", methods=["POST"])
def api_set_car_image(car_id: int):
    """Mevcut bir aracın fotoğrafını seçilen aday URL veya özel fotoğraf linki ile günceller."""
    car = get_car_by_id(car_id)
    if not car:
        return jsonify({"error": "Araç bulunamadı."}), 404

    payload = request.get_json(silent=True) or {}
    image_url = str(payload.get("image_url", "")).strip()
    if not image_url.startswith(("http://", "https://")):
        return jsonify({"error": "Geçerli bir http/https fotoğraf adresi girin."}), 400

    slug_key = car.image_url.replace("/car-image/", "")
    ok = save_custom_car_image(slug_key, image_url)
    if not ok:
        return jsonify({"error": "Bu adresten geçerli bir araç fotoğrafı indirilemedi."}), 400

    fresh_url = f"{car.image_url}?v={int(time.time())}"
    return jsonify({"message": "Araç fotoğrafı güncellendi.", "image_url": fresh_url}), 200


@api_bp.route("/compare", methods=["GET"])
def api_compare_cars():
    """Verilen araç ID'lerini karşılaştırır ve bar yüzdeleri + genel sonuçla döndürür."""
    raw_ids = request.args.get("ids", "", type=str)
    try:
        car_ids = [int(x.strip()) for x in raw_ids.split(",") if x.strip().isdigit()]
    except ValueError:
        return jsonify({"error": "Geçersiz araç ID formatı."}), 400

    if len(car_ids) < 2:
        return jsonify({"error": "Karşılaştırma için en az 2 araç seçmelisiniz."}), 400
    if len(car_ids) > 4:
        car_ids = car_ids[:4]

    return jsonify(compare_cars_by_ids(car_ids)), 200


@api_bp.route("/discover", methods=["GET"])
def api_discover():
    """Keşfet koleksiyonlarını, marka kartlarını ve hazır KKTC düellolarını döndürür."""
    return jsonify(get_curated_collections()), 200


@api_bp.route("/models", methods=["GET"])
def api_list_grouped_models():
    """Model bazlı gruplanmış araç kartlarını döndürür."""
    search_query = request.args.get("q", "", type=str)
    brand_filter = request.args.get("brand", "", type=str)
    trim_filter = request.args.get("trim", "", type=str)
    max_price = request.args.get("max_price", default=None, type=int)

    groups = get_grouped_models(
        search_query=search_query,
        brand_filter=brand_filter,
        trim_filter=trim_filter,
        max_price=max_price,
    )
    return jsonify({"count": len(groups), "models": groups}), 200


@api_bp.route("/recommend", methods=["POST"])
def api_recommend_cars():
    """3 adımlı 'Bana Uygun Arabayı Bul' sihirbazı için en uygun 6 modeli döndürür."""
    payload = request.get_json(silent=True) or {}
    budget = str(payload.get("budget", "any"))
    style = str(payload.get("style", "city"))
    priority = str(payload.get("priority", "fuel"))

    results = recommend_cars(budget_tier=budget, style=style, priority=priority)
    return jsonify({"count": len(results), "models": results}), 200


@api_bp.route("/cars/<int:car_id>/profile", methods=["GET"])
def api_single_car_profile(car_id: int):
    """Tek bir aracın bağımsız performans kartı profilini döndürür."""
    profile = get_single_car_profile(car_id)
    if not profile:
        return jsonify({"error": "Araç bulunamadı."}), 404
    return jsonify(profile), 200


@api_bp.route("/cars/<int:car_id>/upload-image", methods=["POST"])
def api_upload_car_image(car_id: int):
    """Cihazdan doğrudan seçilen araç fotoğrafını (JPG/PNG/WebP, maks 5MB) sıkıştırıp kaydeder."""
    car = get_car_by_id(car_id)
    if not car:
        return jsonify({"error": "Araç bulunamadı."}), 404

    file = request.files.get("image")
    if not file or not file.filename:
        return jsonify({"error": "Lütfen bir görsel dosyası seçin."}), 400

    raw_bytes = file.read()
    slug_key = car.image_url.replace("/car-image/", "")
    ok = save_uploaded_car_image(slug_key, raw_bytes)
    if not ok:
        return jsonify({"error": "Geçersiz görsel dosyası. Yalnızca JPG, PNG veya WebP yüklenebilir."}), 400

    fresh_url = f"{car.image_url}?v={int(time.time())}"
    return jsonify({"message": "Fotoğraf WebP olarak sıkıştırılıp kaydedildi.", "image_url": fresh_url}), 200
