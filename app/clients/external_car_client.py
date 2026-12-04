import os


class ExternalCarClient:
    """
    İleride dışarıdan üçüncü parti araç fiyat/teknik veri API'si bağlanmak
    istenirse kullanılacak izole istemci sınıfı.
    """

    def __init__(self) -> None:
        # API anahtarını sadece .env ortam değişkeninden okur
        self.api_key = os.getenv("EXTERNAL_CAR_API_KEY", "")

    def is_configured(self) -> bool:
        """Dış API anahtarının tanımlı olup olmadığını kontrol eder."""
        return bool(self.api_key)
