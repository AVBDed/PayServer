from nicegui import ui, app, context
import browser_storage
import forconnect
import employees
import dialog_ch_pwd
import avito_page
import banner_page
import balance_page
import deals_page
import draft_records_page
import photoservice_page
import rates_page
import profiles_settings
import employee_page


def logout_action():
    """Выход из программы: сбрасываем авторизацию и права ТОЛЬКО этого сеанса."""
    employees.logout()
    ui.navigate.to('/')


def common_info(user_id, conn):
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT  EMPLOYEE_NAME, OFFICE_NAME, PERCENT_PAY, ISSUED_AMOUNT,"
                "        AVITO_SUM, PHOTOGRAPHER_SUM, BANNER_SUM, AMOUNT_TOTAL"
                "    FROM GET_COMMON_INFO(?)", [user_id]
            )
            raw_rows = cur.fetchall()
            cur.close()
            conn.commit()
    except Exception as e:
        ui.label(f'Ошибка загрузки данных: {e}').classes('text-negative')
        raw_rows = []

    col_labels = ['Сотрудник', 'Офис', 'Мотивация', 'Софинансирование',
                    'АВИТО', 'Фотограф', 'Баннер', 'Итого к возмещению']
    col_names  = ['employee_name', 'office_name', 'percent_pay', 'issued_amount',
                    'avito_sum', 'photographer_sum', 'banner_sum', 'amount_total']
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT EMPLOYEE_NAME, OFFICE_NAME, PERCENT_PAY, ISSUED_AMOUNT, "
                "        AVITO_SUM, PHOTOGRAPHER_SUM, BANNER_SUM, AMOUNT_TOTAL "
                "    FROM GET_COMMON_INFO(?)", [user_id]
            )
            raw = cur.fetchone()   # одна строка
            cur.close()
            conn.commit()
    except Exception as e:
        ui.label(f'Ошибка загрузки данных: {e}').classes('text-negative')
        raw = None

    columns = [
        {'name': 'label', 'label': 'Показатель', 'field': 'label',
        'align': 'left',  'style': 'width: 220px', 'headerStyle': 'width: 220px'},
        {'name': 'value', 'label': 'Значение',   'field': 'value',
        'align': 'right', 'style': 'width: 200px', 'headerStyle': 'width: 200px'},
    ]

    rows = []
    if raw is not None:
        for name, label in zip(col_names, col_labels):
            idx = col_names.index(name)
            if label=='Сотрудник':
                row_class = 'bg-grey-1  '      # серый
            elif label in ('Расчетка', 'АВИТО', 'Фотограф', 'Баннер'):
                row_class = 'bg-red-2'         # красный
            elif label in ('Итого к возмещению'):
                row_class = 'bg-green-3'       # зеленый
            else:
                row_class = ''

            rows.append({
                'label': label,
                'value': raw[idx],
                'row_class': row_class,
            })

    table = ui.table(columns=columns, rows=rows, row_key='label').classes('w-full').props('hide-bottom table-header-class=hidden')

    with ui.row().classes('items-center'):
        ui.button('Сменить пароль', on_click=dialog_ch_pwd.change_password)
        ui.button('Выйти', icon='logout', on_click=logout_action).props('flat')

    table.add_slot('body-cell-label', '''
        <q-td :props="props" :class="props.row.row_class">
            {{ props.value }}
        </q-td>
    ''')
    table.add_slot('body-cell-value', '''
        <q-td :props="props" :class="props.row.row_class">
            {{ props.value }}
        </q-td>
    ''')

@ui.page('/main_page')
async def main_page():
    spinner = ui.spinner(size='lg').classes('absolute-center')

    # вход и настройки хранятся на компьютере пользователя (localStorage браузера),
    # поэтому сначала ждём подключение клиента и читаем их
    await context.client.connected()
    saved = await browser_storage.load()
    spinner.delete()

    employees_lst = employees.employees()
    user_id = saved.get(browser_storage.AUTHORIZED_USER)

    # сотрудник должен существовать и быть активным (status_id = 1)
    active_ids = {t[0] for t in employees_lst.getimployeelist()}
    if user_id not in active_ids:
        employees.logout()          # забыть устаревший вход на этом компьютере
        ui.navigate.to('/')
        return

    # восстановленный вход — в данные ЭТОГО сеанса (на компьютере уже сохранён)
    employees_lst.set_autorized_user(user_id, persist=False)

    conn = forconnect.FirebirdConnection().get()
    user_profile = employees_lst.get_user_profile()

    # права ЭТОГО сеанса: пересчитываем при каждой загрузке страницы, поэтому
    # они есть и после перехода с / на /main_page, и после F5
    forconnect.UserRights.set(
        user_id,
        owner=user_id,
        roles=profiles_settings.roles_for_profile(user_profile),
        profile_id=user_profile,
    )

    with ui.splitter(value=11).classes('w-full h-screen') as splitter:
        with splitter.before:
            with ui.tabs().props('vertical').classes('w-full') as tabs:
                common = ui.tab('Главная', icon='dashboard')
                rates = ui.tab('Тарифы', icon='price_change').set_visibility(profiles_settings.can_visible('RATES', user_profile))
                balance = ui.tab('Расчетка', icon='account_balance_wallet').set_visibility(profiles_settings.can_visible('BALANCE', user_profile))
                avito = ui.tab('АВИТО', icon='shopping_cart').set_visibility(profiles_settings.can_visible('AVITO', user_profile))
                photo = ui.tab('Фотограф', icon='photo').set_visibility(profiles_settings.can_visible('PHOTO', user_profile))
                banner = ui.tab('Баннер', icon='campaign').set_visibility(profiles_settings.can_visible('BANNER', user_profile))
                deposit = ui.tab('Задаток', icon='payments').set_visibility(profiles_settings.can_visible('DEPOSIT', user_profile))
                deals = ui.tab('Объкты, сделки', icon='diversity_3').set_visibility(profiles_settings.can_visible('DEALS', user_profile))
                users = ui.tab('Пользователи', icon='people').set_visibility(profiles_settings.can_visible('USERS', user_profile))
                # print(profiles_settings.can_visible('USERS', user_profile), ' ', user_profile)
        with splitter.after:
            with ui.tab_panels(tabs, value=common).props('vertical').classes('w-full h-full'):
                with ui.tab_panel(common):
                    common_info(user_id, conn)
                with ui.tab_panel(rates) as rates_panel:
                    ui.label('Тарифы').classes('text-h4')
                    rates_page.rate_panel().show_rate_panel(
                        conn,
                        only_actual=saved.get(browser_storage.RATES_ONLY_ACTUAL),
                    )
                with ui.tab_panel(balance) as balance_panel:
                    ui.label('Расчетка').classes('text-h4')
                    balance_page.balance_panel().show_balance_panel(conn)
                with ui.tab_panel(avito) as avito_panel:
                    ui.label('Авито').classes('text-h4')
                    avito_page.avito_panel().show_avito_panel(conn)
                with ui.tab_panel(photo) as photo_panel:
                    ui.label('Фотограф').classes('text-h4')
                    photoservice_page.photoservice_panel().show_photoservice_panel(conn)
                with ui.tab_panel(banner) as banner_panel:
                    ui.label('Баннер').classes('text-h4')
                    banner_page.banner_panel().show_banner_panel(conn)
                with ui.tab_panel(deposit) as deposit_panel:
                    ui.label('Задаток').classes('text-h4')
                    draft_records_page.draft_records_panel().show_draft_records_panel(conn)
                with ui.tab_panel(deals) as deals_panel:
                    ui.label('Объекты, Сделки').classes('text-h4')
                    deals_page.deals_objects_panel().show_deal_objects_panel(conn)
                with ui.tab_panel(users) as users_panel:
                    ui.label('Список пользователей').classes('text-h4')
                    employee_page.users_panel().show_employee_panel(conn)
                rates_panel.set_visibility(profiles_settings.can_visible('RATES', user_profile))
                balance_panel.set_visibility(profiles_settings.can_visible('BALANCE', user_profile))
                avito_panel.set_visibility(profiles_settings.can_visible('AVITO', user_profile))
                photo_panel.set_visibility(profiles_settings.can_visible('PHOTO', user_profile))
                banner_panel.set_visibility(profiles_settings.can_visible('BANNER', user_profile))
                deposit_panel.set_visibility(profiles_settings.can_visible('DEPOSIT', user_profile))
                deals_panel.set_visibility(profiles_settings.can_visible('DEALS', user_profile))
                users_panel.set_visibility(profiles_settings.can_visible('USERS', user_profile))
