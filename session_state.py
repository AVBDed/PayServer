"""Данные, привязанные к сеансу (подключению) пользователя.

NiceGUI создаёт отдельный объект Client на каждое подключение, поэтому всё,
что лежит в client.storage, не смешивается у одновременно работающих
пользователей и удаляется вместе с клиентом при отключении.
"""
import threading

from nicegui import context

# запасное хранилище: используется, если код вызван вне контекста NiceGUI
# (скрипты, автотесты) — тогда состояние общее на процесс
_fallback: dict = {}
_fallback_lock = threading.Lock()


def current_client():
    """Client текущего подключения или None, если контекста клиента нет."""
    try:
        return context.client
    except Exception:
        return None


def session_id() -> str:
    """id сеанса (id клиента NiceGUI) — удобно для логов."""
    client = current_client()
    return getattr(client, 'id', None) or 'no-client'


def client_ip(client=None) -> str:
    """IP клиента, учитывая возможный обратный прокси, или 'unknown'.

    client можно передать явно (например, на странице входа, где он уже есть);
    если не передан — берётся клиент текущего сеанса.
    """
    if client is None:
        client = current_client()
    if client is None:
        return 'unknown'

    try:
        request = client.request
    except Exception:
        request = None            # запроса нет (например, клиент без соединения)

    if request is not None:
        try:
            xff = request.headers.get('x-forwarded-for')
            if xff:
                return xff.split(',')[0].strip()
            xri = request.headers.get('x-real-ip')
            if xri:
                return xri.strip()
        except Exception:
            pass

    try:
        return client.ip or 'unknown'
    except Exception:
        return 'unknown'


def _storage():
    client = current_client()
    return getattr(client, 'storage', None) if client is not None else None


def get(key: str, factory, is_valid=None):
    """Возвращает объект сеанса по ключу.

    Если объекта ещё нет (или is_valid вернул False), он создаётся через factory().
    """
    storage = _storage()
    if storage is None:
        with _fallback_lock:
            value = _fallback.get(key)
            if value is None or (is_valid is not None and not is_valid(value)):
                value = factory()
                _fallback[key] = value
            return value

    value = storage.get(key)
    if value is None or (is_valid is not None and not is_valid(value)):
        value = factory()
        storage[key] = value
    return value


def put(key: str, value) -> None:
    """Кладёт значение в хранилище текущего сеанса."""
    storage = _storage()
    if storage is None:
        with _fallback_lock:
            _fallback[key] = value
        return
    storage[key] = value


def pop(key: str, default=None):
    """Забирает значение из хранилища текущего сеанса (и удаляет его)."""
    storage = _storage()
    if storage is None:
        with _fallback_lock:
            return _fallback.pop(key, default)
    return storage.pop(key, default)


def has(key: str) -> bool:
    """Есть ли значение с таким ключом в хранилище текущего сеанса."""
    storage = _storage()
    if storage is None:
        with _fallback_lock:
            return key in _fallback
    return key in storage
