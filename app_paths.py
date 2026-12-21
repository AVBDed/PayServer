"""Пути к локальным данным программы.

Все настройки и состояние (хранилище NiceGUI: app.storage.user/general)
пишутся в папку рядом с программой на сервере, а не в профиль пользователя
и не в рабочий каталог процесса.

ВАЖНО: модуль нужно импортировать ПЕРВЫМ — до любых импортов, которые тянут
nicegui: NiceGUI читает NICEGUI_STORAGE_PATH при импорте nicegui.storage.
Иначе путь остаётся '.nicegui' относительно рабочего каталога, а у службы
Windows это C:\\Windows\\System32 → PermissionError (WinError 5).
"""
import os
import sys
import tempfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _is_writable(path: Path) -> bool:
    """Можно ли писать в папку (создаёт её при необходимости)."""
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / '.write_test'
        probe.write_text('ok', encoding='utf-8')
        probe.unlink()
        return True
    except OSError:
        return False


def _resolve_data_dir() -> Path:
    """Первая доступная для записи папка: рядом с программой, профиль, TEMP."""
    candidates = (
        BASE_DIR / 'data',                                  # рядом с программой (основной вариант)
        Path.home() / 'PayServer_data',                     # если папка программы только для чтения
        Path(tempfile.gettempdir()) / 'PayServer_data',     # крайний случай
    )
    for candidate in candidates:
        if _is_writable(candidate):
            return candidate
    return BASE_DIR


# папка локальных данных программы
DATA_DIR = _resolve_data_dir()

# путь постоянного хранилища NiceGUI — обязательно до импорта nicegui
os.environ['NICEGUI_STORAGE_PATH'] = str(DATA_DIR)


def _patch_nicegui_storage_path() -> None:
    """Если nicegui уже импортирован (скрипты, тесты) — поправить путь задним числом."""
    storage_module = sys.modules.get('nicegui.storage')
    if storage_module is None:
        return

    storage_module.Storage.path = DATA_DIR

    # app.storage.general создаётся при импорте nicegui — переносим его файл
    core_module = sys.modules.get('nicegui.core')
    app_object = getattr(core_module, 'app', None) if core_module is not None else None
    storage = getattr(app_object, 'storage', None) if app_object is not None else None
    general = getattr(storage, '_general', None)
    filepath = getattr(general, 'filepath', None)
    if filepath is not None:
        general.filepath = DATA_DIR / Path(filepath).name


_patch_nicegui_storage_path()
