import app_paths  # ПЕРВЫМ: задаёт папку локальных данных до импорта nicegui

from nicegui import app, ui, Client
import autorization
import browser_storage
import common_page
import employees
import forconnect
import profiles_settings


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
async def main(client: Client):
    spinner = ui.spinner(size='lg').classes('absolute-center')

    # настройки пользователя хранятся на ЕГО компьютере (localStorage браузера),
    # поэтому сначала ждём подключение клиента и читаем их
    await client.connected()
    saved = await browser_storage.load()
    spinner.delete()

    # сотрудник текущего сеанса: у каждого подключения свой экземпляр
    employees_lst = employees.employees()
    _lst = employees_lst.getimployeelist()

    options_dict = {
        t[0]: f"{t[2]}"
        for t in _lst
    }

    last_value = saved.get(browser_storage.LAST_USER)
    if last_value not in options_dict:
        last_value = None

    with ui.column().classes('absolute-center items-center'):
        user_select = ui.select(
            options=options_dict,
            value=last_value,
            label='Пользователь',
            # выбор запоминается на компьютере пользователя
            on_change=lambda e: browser_storage.save(**{browser_storage.LAST_USER: e.value}),
        )

        pswd_entred = ui.input(label='Пароль:', placeholder='введите пароль', password=True)

        ui.button('ВОЙТИ', on_click=lambda e: login_action(
            user_select.value,          # значение на момент клика своего виджета
            pswd_entred.value,
            get_client_ip(client),      # IP в момент входа, не при отрисовке
        ))


def login_action(selected_key, pswd_entred, client_ip: str):
    """Вход в программу: права выдаются ТОЛЬКО этому сеансу."""
    employees_lst = employees.employees()

    b = autorization.autorization_action(employees_lst, selected_key, pswd_entred, client_ip)
    if not b:
        return

    # «последний пользователь» — в настройках на компьютере пользователя
    browser_storage.save(**{browser_storage.LAST_USER: selected_key})

    # права (owner/profile_id/roles) — в хранилище ЭТОГО сеанса.
    # Это ЕДИНСТВЕННОЕ разграничение строк (WHERE owner=?).
    # owner берётся из результата авторизации, НЕ из ввода пользователя,
    # роли — из профиля сотрудника в БД.
    profile_id = employees_lst.get_user_profile()
    forconnect.UserRights.set(
        selected_key,
        owner=selected_key,
        roles=profiles_settings.roles_for_profile(profile_id),
        profile_id=profile_id,
    )

    ui.navigate.to('/main_page')


# при отключении клиента закрываем его соединение с БД
app.on_disconnect(forconnect.close_session_connection)


@app.on_startup
async def _quiet_client_disconnects() -> None:
    """Обрыв соединения браузером — не ошибка сервера.

    Windows-цикл asyncio печатает ConnectionResetError (WinError 10054) из
    _ProactorBasePipeTransport._call_connection_lost при каждом закрытии
    вкладки. Такие сообщения не показываем, остальные ошибки — как обычно.
    """
    import asyncio

    loop = asyncio.get_running_loop()
    default_handler = loop.default_exception_handler

    def handler(_loop, context):
        exc = context.get('exception')
        message = str(context.get('message', ''))
        if isinstance(exc, (ConnectionResetError, ConnectionAbortedError)) and '_call_connection_lost' in message:
            return
        default_handler(context)

    loop.set_exception_handler(handler)


iconpath = app_paths.BASE_DIR / 'trends.png'

if __name__ in {'__main__', '__mp_main__'}:
    ui.run(
        host='0.0.0.0',                  # приём подключений с других компьютеров
        port=58154,
        reload=False,                    # не перезапускать сервер при правке файлов
        show=False,                      # не открывать браузер на машине сервера
        # персональные данные хранятся в браузере пользователя (browser_storage),
        # app.storage.user/tab не используются; secret оставлен на будущее
        storage_secret='selected-user-payserver',
        favicon=str(iconpath),
        title='Информация о платежах',
    )
