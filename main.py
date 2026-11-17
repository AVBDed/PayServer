import employees
import os
from pathlib import Path

STORAGE_KEY = 'last_selected_user_payserver'

storage_dir = Path.home() / '.my_payserver_data'
storage_dir.mkdir(parents=True, exist_ok=True)
os.environ['NICEGUI_STORAGE_PATH'] = str(storage_dir)

from nicegui import app, ui

@ui.page('/')
def main():
    _lst = employees.employees()

    usernames = [item[2] for item in _lst.getimployeelist()]

    last_value = app.storage.user.get(STORAGE_KEY)    
    if last_value not in usernames:
        last_value = None

    ui.select(
        options=usernames,
        value=last_value,
        label='Пользователь',
        on_change=lambda e: enter_selection(e.value),
    )

    ui.input(label='Пароль:', placeholder='введите пароль', password=True)
    result = ui.label()

def enter_selection(value):
    if value is None:
        app.storage.user.pop(STORAGE_KEY, None)
        return
    app.storage.user[STORAGE_KEY] = value
    ui.notify(f'Пользователь: {value}')

ui.run(storage_secret='selected-user-payserver')