"""Персональные настройки, которые хранятся НА КОМПЬЮТЕРЕ ПОЛЬЗОВАТЕЛЯ.

Данные лежат в localStorage браузера, то есть в профиле браузера на машине
пользователя, а не на сервере. Поэтому у каждого удалённого пользователя свои
настройки и они сохраняются при повторном открытии программы с того же
компьютера и того же браузера.

Особенности localStorage:
* привязано к адресу программы (схема + хост + порт): если адрес сервера
  изменится, настройки на компьютере пользователя не найдутся;
* пропадает, если пользователь очистил данные сайта в браузере;
* обычная веб-страница не может писать произвольные файлы в папку профиля
  Windows (для этого нужен HTTPS и выбор папки пользователем), поэтому
  используется хранилище браузера — оно как раз лежит в его профиле.
"""
import json
import logging

from nicegui import context, ui

log = logging.getLogger('payserver')

# ключ в localStorage браузера пользователя
KEY = 'payserver_settings'

# имена настроек
LAST_USER = 'last_user'                  # id сотрудника, выбранного на входе
AUTHORIZED_USER = 'authorized_user'      # id вошедшего сотрудника
RATES_ONLY_ACTUAL = 'rates_only_actual'  # «только актуальные» на странице тарифов


def _current_client():
    try:
        return context.client
    except Exception:
        return None


async def load(timeout: float = 3.0) -> dict:
    """Прочитать настройки из браузера пользователя.

    Нужно подключение клиента: в async-странице сначала
    ``await client.connected()``, либо в обработчике события.
    """
    try:
        raw = await ui.run_javascript(f'window.localStorage.getItem({json.dumps(KEY)})', timeout=timeout)
    except Exception as ex:
        log.warning(f'Не удалось прочитать локальные настройки пользователя: {ex}')
        return {}

    if not raw:
        return {}

    try:
        data = json.loads(raw)
    except Exception:
        return {}

    return data if isinstance(data, dict) else {}


def save(**values) -> None:
    """Записать настройки в браузер пользователя (не дожидаясь ответа)."""
    if not values:
        return

    client = _current_client()
    if client is None or client.is_deleted or not client.has_socket_connection:
        return  # нет подключения (сборка страницы, скрипты, тесты) — писать некуда

    payload = json.dumps(values, ensure_ascii=False)
    code = (
        '(() => {'
        f'const key = {json.dumps(KEY)};'
        'let data = {};'
        'try { data = JSON.parse(window.localStorage.getItem(key) || "{}") || {}; } catch (e) { data = {}; }'
        f'Object.assign(data, {payload});'
        'window.localStorage.setItem(key, JSON.stringify(data));'
        '})()'
    )

    try:
        ui.run_javascript(code)
    except Exception as ex:
        log.warning(f'Не удалось сохранить локальные настройки пользователя: {ex}')
