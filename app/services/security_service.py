import hmac
import ipaddress
import socket
from urllib.parse import urlparse
import requests

# Tek bir dış görsel indirmesi için maksimum boyut sınırı (5 MB — bellek/DoS koruması)
MAX_REMOTE_IMAGE_BYTES = 5 * 1024 * 1024


def constant_time_compare(actual: str | None, expected: str | None) -> bool:
    """Zamanlama saldırılarına (timing attack) karşı sabit zamanlı anahtar karşılaştırması yapar."""
    if not actual or not expected:
        return False
    return hmac.compare_digest(actual.strip().encode("utf-8"), expected.strip().encode("utf-8"))


def is_safe_public_url(url: str) -> bool:
    """
    SSRF (Server-Side Request Forgery) koruması:
    Yalnızca http/https protokollerine izin verir; yerel ağ, loopback (127.0.0.1),
    link-local (169.254.x.x) ve özel (private) IP adreslerine giden URL'leri engeller.
    """
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return False

    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False

    host = parsed.hostname.lower()
    if host in ("localhost", "127.0.0.1", "::1", "0.0.0.0"):
        return False

    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        return False

    for info in infos:
        ip_str = info[4][0]
        try:
            ip_obj = ipaddress.ip_address(ip_str)
            if (
                ip_obj.is_private
                or ip_obj.is_loopback
                or ip_obj.is_link_local
                or ip_obj.is_multicast
                or ip_obj.is_reserved
                or ip_obj.is_unspecified
            ):
                return False
        except ValueError:
            return False

    return True


def safe_download_remote_bytes(url: str, headers: dict, timeout: int = 12) -> bytes | None:
    """
    SSRF kontrolü ve akış (stream) bazlı 5 MB üst sınırıyla güvenli dış dosya indirme.
    Büyük sahte dosyalarda belleği doldurmadan bağlantıyı keser.
    """
    if not is_safe_public_url(url):
        return None

    try:
        with requests.get(url, headers=headers, timeout=timeout, stream=True) as resp:
            resp.raise_for_status()
            content_len = resp.headers.get("Content-Length")
            if content_len and content_len.isdigit() and int(content_len) > MAX_REMOTE_IMAGE_BYTES:
                return None

            chunks: list[bytes] = []
            total = 0
            for chunk in resp.iter_content(chunk_size=16384):
                if not chunk:
                    continue
                total += len(chunk)
                if total > MAX_REMOTE_IMAGE_BYTES:
                    return None
                chunks.append(chunk)
            return b"".join(chunks)
    except Exception:
        return None


def apply_security_headers(response):
    """Tüm HTTP yanıtlarına modern tarayıcı siber güvenlik başlıklarını ekler."""
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; "
        "img-src 'self' data: https:; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; "
        "script-src 'self'; "
        "connect-src 'self'; "
        "frame-ancestors 'self';"
    )
    return response
