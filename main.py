import employees
import os
from pathlib import Path

STORAGE_KEY = 'last_selected_user_payserver'

storage_dir = Path.home() / '.my_payserver_data'
storage_dir.mkdir(parents=True, exist_ok=True)
os.environ['NICEGUI_STORAGE_PATH'] = str(storage_dir)

from nicegui import app, ui

_lstemployees = None

@ui.page('/')
def main():
    global _lstemployees
    _lstemployees = employees.employees()
    _lst = _lstemployees.getimployeelist()

    # usernames = [item[2] for item in _lst]
    options_dict = {
        t[0]: f"{t[0]}, {t[2]}"
        for t in _lst
    }

    last_value = app.storage.user.get(STORAGE_KEY)    
    if last_value not in options_dict:
        last_value = None

    ui.select(
        options=options_dict,
        value=last_value,
        label='Пользователь',
        on_change=enter_selection,
    )

    ui.input(label='Пароль:', placeholder='введите пароль', password=True)
    result = ui.label()

def enter_selection(e):
    selected_key = e.value
    _lst = _lstemployees.getimployeelist()

    selected_tuple = next((t for t in _lst if t[0] == selected_key), None)
    first, third = selected_tuple[0], selected_tuple[2]

    # print(f"id: {first}, пользователь: {third}")
    if e.value is None:
        app.storage.user.pop(STORAGE_KEY, None)
        return
    app.storage.user[STORAGE_KEY] = e.value
    ui.notify(f"id: {first}, пользователь: {third}")

ui.run(storage_secret='selected-user-payserver')

# требуется отладка !!!