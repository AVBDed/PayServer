import employees
import os
from pathlib import Path


STORAGE_KEY = 'last_selected_user_payserver'

storage_dir = Path.home() / '.my_payserver_data'
storage_dir.mkdir(parents=True, exist_ok=True)
os.environ['NICEGUI_STORAGE_PATH'] = str(storage_dir)

from nicegui import app, ui, Client

_employees_lst = None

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
    global _employees_lst
    _employees_lst = employees.employees()
    _lst = _employees_lst.getimployeelist()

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
            on_change=lambda e: enter_selection(e, client_ip),
        )

        pswd_entred = ui.input(label='Пароль:', placeholder='введите пароль', password=True)

        ui.button('ВОЙТИ', on_click=lambda e: login_action(user_select, pswd_entred, client_ip))

def login_action(user_select, pswd_entred, client_ip: str):
    selected_key = user_select.value

    _lst = _employees_lst.getimployeelist()

    selected_tuple = next((t for t in _lst if t[0] == selected_key), None)

    employee_id, pswd_db, fullname = selected_tuple[0], selected_tuple[1], selected_tuple[2]

    if selected_tuple is None:
        ui.notify('Пользователь не найден', type='negative')
        return
    
    app.storage.user[STORAGE_KEY] = selected_key

    if _employees_lst.verify_password(pswd_entred.value, pswd_db):
        _employees_lst.SetLastConnectDate(employee_id, client_ip)
        ui.notify(f"Авторизация успешна: id: {employee_id}, пользователь: {fullname} (IP: {client_ip})")
    else:
        ui.notify(f"Пароль не верен!")

def enter_selection(e, client_ip: str):
    selected_key = e.value
    if selected_key is None:
        app.storage.user.pop(STORAGE_KEY, None)
        return
    app.storage.user[STORAGE_KEY] = selected_key

ui.run(storage_secret='selected-user-payserver')