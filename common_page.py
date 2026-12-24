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
from dict_utils import _load_dict

# справочник сотрудников (ID, FULLNAME) — как в dialog_avito_page.py
DICT_EMPLOYEES = 'EMPLOYEES'


def logout_action():
    """Выход из программы: сбрасываем авторизацию и права ТОЛЬКО этого сеанса."""
    employees.logout()
    ui.navigate.to('/')


def _common_rows(conn, user_id):
    """Показатели сотрудника user_id для таблиц «Главная».

    :return: (строки верхней таблицы, строки нижней таблицы, текст ошибки или None)
    """
    col_labels = ['Сотрудник', 'Офис', 'Мотивация', 'Софинансирование',
                    'АВИТО', 'Фотограф', 'Баннер', 'Итого к возмещению']
    col_names  = ['employee_name', 'office_name', 'percent_pay', 'issued_amount',
                    'avito_sum', 'photographer_sum', 'banner_sum', 'amount_total']
    # верхняя таблица — только «Сотрудник» и «Офис», остальное — в нижней
    top_labels = ('Сотрудник', 'Офис')

    error = None
    raw = None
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
        error = f'Ошибка загрузки данных: {e}'

    rows_top = []
    rows_bottom = []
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

            row = {
                'label': label,
                'value': raw[idx],
                'row_class': row_class,
            }
            if label in top_labels:
                rows_top.append(row)
            else:
                rows_bottom.append(row)

    return rows_top, rows_bottom, error


def common_info(user_id, conn):

    columns = [
        {'name': 'label', 'label': 'Показатель', 'field': 'label',
        'align': 'left',  'style': 'width: 220px', 'headerStyle': 'width: 220px'},
        {'name': 'value', 'label': 'Значение',   'field': 'value',
        'align': 'right', 'style': 'width: 200px', 'headerStyle': 'width: 200px'},
    ]

    # список сотрудников — как в dialog_avito_page.py: справочник EMPLOYEES,
    # только активные (STATUS_ID=1)
    employees_dict = _load_dict(conn, DICT_EMPLOYEES, 'id', 'fullname', 'WHERE STATUS_ID=1')
    employees_options = {r[0]: r[1] for r in employees_dict}

    selected_id = user_id if user_id in employees_options else next(iter(employees_options), user_id)
    rows_top, rows_bottom, error = _common_rows(conn, selected_id)

    def make_table(rows):
        table = ui.table(columns=columns, rows=rows, row_key='label').classes('w-full').props('hide-bottom table-header-class=hidden')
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
        return table

    # верхняя часть — у верха страницы, вторая таблица с кнопками — у низа
    with ui.column().classes('w-full h-full'):
        def on_employee_change(e):
            """Выбран другой сотрудник — пересчитываем обе таблицы."""
            if e.value is None or e.value not in employees_options:
                return
            new_top, new_bottom, err = _common_rows(conn, e.value)
            if err:
                ui.notify(err, type='negative')
                return
            top_table.rows = new_top
            bottom_table.rows = new_bottom
            top_table.update()
            bottom_table.update()

        # список пользователей — над первой таблицей

        if employees.employees().get_user_profile()==1:
            with ui.row().classes('w-full items-center'):
                ui.label('Сотрудник').classes('w-32 text-caption text-grey-8')
                ui.select(
                    options=employees_options,
                    value=selected_id,
                    with_input=True,
                    on_change=on_employee_change,
                ).props('dense hide-bottom-space').classes('flex-1')

        if error:
            ui.label(error).classes('text-negative')

        top_table = make_table(rows_top)

        with ui.column().classes('w-full mt-auto'):
            bottom_table = make_table(rows_bottom)

            # кнопки — под второй таблицей, справа
            with ui.row().classes('w-full items-center justify-end'):
                ui.button('Сменить пароль', on_click=dialog_ch_pwd.change_password)
                ui.button('Выйти', icon='logout', on_click=logout_action).props('flat')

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
                # h-full — чтобы содержимое «Главной» могло прижиматься к низу страницы
                with ui.tab_panel(common).classes('h-full'):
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
