import os
from app import create_app

# Uygulama örneğini fabrika fonksiyonundan üretir
app = create_app()

if __name__ == "__main__":
    # Canlı ortam güvenliği için debug modu varsayılan olarak kapalıdır (.env üzerinden açılabilir)
    debug_mode = os.getenv("FLASK_DEBUG", "false").strip().lower() == "true"
    app.run(debug=debug_mode, threaded=True)
