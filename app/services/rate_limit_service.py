import threading
import time
from collections import deque

# İstemci IP ve kapsam (scope) bazlı kayan pencere (sliding window) zaman damgaları
_LOCK = threading.Lock()
_BUCKETS: dict[str, deque[float]] = {}


def check_rate_limit(
    scope: str,
    client_ip: str,
    limit: int,
    window_seconds: int,
) -> tuple[bool, int, int]:
    """
    Belirtilen kapsam (örn: 'ai_min', 'ai_day', 'create_car') ve istemci IP adresi için
    kayan pencere hız sınırı kontrolü yapar.
    Dönüş: (izin_verildi_mi, tekrar_deneme_suresi_sn, kalan_hak)
    """
    now = time.monotonic()
    key = f"{scope}:{client_ip}"

    with _LOCK:
        bucket = _BUCKETS.setdefault(key, deque())
        cutoff = now - window_seconds

        # Süresi dolmuş eski istek kayıtlarını temizler
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

        if len(bucket) >= limit:
            retry_after = max(1, int(window_seconds - (now - bucket[0])) + 1)
            return False, retry_after, 0

        bucket.append(now)
        remaining = max(0, limit - len(bucket))
        return True, 0, remaining


def reset_rate_limits() -> None:
    """Test ortamında veya yönetici sıfırlamasında tüm hız sınırı sayaçlarını temizler."""
    with _LOCK:
        _BUCKETS.clear()
