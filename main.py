import employees
import os
from pathlib import Path
import pathlib


STORAGE_KEY = 'last_selected_user_payserver'

storage_dir = Path.home() / '.my_payserver_data'
storage_dir.mkdir(parents=True, exist_ok=True)
os.environ['NICEGUI_STORAGE_PATH'] = str(storage_dir)

from nicegui import app, ui, Client
import autorization
import common_page

# import module_dialog

def get_client_ip(client: Client) -> str:
    """Возвращает реальный IP клиента, учитывая возможный обратный прокси."""
    try:
        if client.request is not None:
            xff = client.request.headers.get('x-forwarded-for')
            if xff:
                return xff.split(',')[0].strip()
            xri = client.request.headers.get('x-real-ip')
            if xri:
                return xri.strip()
    except Exception:
        pass

    return client.ip or 'unknown'

@ui.page('/')
def main(client: Client):
    employees_lst = employees.employees()
    _lst = employees_lst.getimployeelist()

    options_dict = {
        t[0]: f"{t[2]}"
        for t in _lst
    }

    last_value = app.storage.user.get(STORAGE_KEY)    
    if last_value not in options_dict:
        last_value = None

    client_ip = get_client_ip(client)

    with ui.column().classes('absolute-center items-center'):
        user_select = ui.select(
            options=options_dict,
            value=last_value,
            label='Пользователь',
            on_change=lambda e: enter_selection(e),
        )

        pswd_entred = ui.input(label='Пароль:', placeholder='введите пароль', password=True)

        ui.button('ВОЙТИ', on_click=lambda e: login_action(user_select, pswd_entred, client_ip))

def login_action(user_select, pswd_entred, client_ip: str):
    selected_key = user_select.value

    employees_lst = employees.employees()
    b = autorization.autorization_action(employees_lst, selected_key, pswd_entred, client_ip)
    
    if b:
        app.storage.user[STORAGE_KEY] = selected_key
        ui.navigate.to('/main_page')

def enter_selection(e):
    selected_key = e.value
    if selected_key is None:
        app.storage.user.pop(STORAGE_KEY, None)
        return
    app.storage.user[STORAGE_KEY] = selected_key

iconpath = Path(__file__).parent / 'trends.png'

ui.run(
    storage_secret='selected-user-payserver',
    port=58154,
    favicon=str(iconpath),
    title='Информация о платежах'
)
