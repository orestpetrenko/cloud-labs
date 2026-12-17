import threading
import time

# термін дії запису в кеші, секунд; 0 = кеш вимкнено
CACHE_TTL_SECONDS = 30

_store = {}
_lock = threading.Lock()


def enabled():
    return CACHE_TTL_SECONDS > 0


def get(key):
    """Повертає значення з кешу або None, якщо його нема чи термін сплив."""
    if not enabled():
        return None
    with _lock:
        item = _store.get(key)
    if item is None:
        return None
    expires_at, value = item
    if expires_at < time.monotonic():
        return None
    return value


def set(key, value):
    if not enabled():
        return
    with _lock:
        _store[key] = (time.monotonic() + CACHE_TTL_SECONDS, value)