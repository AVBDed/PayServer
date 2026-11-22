# from pathlib import Path
from nicegui import ui, app
import forconnect
import employees

@ui.page('/main_page')
def main_page():
    # pictures_dir = Path(__file__).parent / 'pictures'
    # app.add_static_files('/pictures', str(pictures_dir))
    conn = forconnect.FirebirdConnection().get()
    user_id = employees.employees().get_autorized_user()

    with ui.splitter(value=11).classes('w-full h-screen') as splitter:
        with splitter.before:
            with ui.tabs().props('vertical').classes('w-full') as tabs:
                common = ui.tab('Главная', icon='dashboard')
                tarifs = ui.tab('Тарифы', icon='price_change')
                balance = ui.tab('Расчетка', icon='account_balance_wallet')
                avito = ui.tab('АВИТО', icon='shopping_cart')
                photo = ui.tab('Фотограф', icon='photo')
                banner = ui.tab('Баннер', icon='campaign')
        with splitter.after:
            with ui.tab_panels(tabs, value=common).props('vertical').classes('w-full h-full'):
                with ui.tab_panel(common):
                    try:
                        with conn.cursor() as cur:
                            cur.execute(
                                "SELECT  EMPLOYEE_NAME, OFFICE_NAME, PERCENT_PAY, ISSUED_AMOUNT,"
                                "        AVITO_SUM, PHOTOGRAPHER_SUM, BANNER_SUM, AMOUNT_REMAINING"
                                "    FROM GET_COMMON_INFO(?)", [user_id]
                            )
                            raw_rows = cur.fetchall()
                    except Exception as e:
                        ui.label(f'Ошибка загрузки данных: {e}').classes('text-negative')
                        raw_rows = []

                    col_labels = ['Сотрудник', 'Офис', '% перечислений', 'Выдано',
                                  'АВИТО', 'Фотограф', 'Баннер', 'Итого к возмещению']
                    col_names  = ['employee_name', 'office_name', 'percent_pay', 'issued_amount',
                                  'avito_sum', 'photographer_sum', 'banner_sum', 'amount_remaining']

                    try:
                        with conn.cursor() as cur:
                            cur.execute(
                                "SELECT EMPLOYEE_NAME, OFFICE_NAME, PERCENT_PAY, ISSUED_AMOUNT, "
                                "        AVITO_SUM, PHOTOGRAPHER_SUM, BANNER_SUM, AMOUNT_REMAINING "
                                "    FROM GET_COMMON_INFO(?)", [user_id]
                            )
                            raw = cur.fetchone()   # одна строка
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
                                row_class = 'bg-grey-8  '      # серый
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

                with ui.tab_panel(tarifs):
                    ui.label('Тарифы').classes('text-h4')
                    ui.label('Информация о тарифах')
                with ui.tab_panel(balance):
                    ui.label('Расчетка').classes('text-h4')
                    ui.label('Расчетные документы')
                with ui.tab_panel(avito):
                    ui.label('АВИТО').classes('text-h4')
                    ui.label('Информация из АВИТО')
                with ui.tab_panel(photo):
                    ui.label('Фотограф').classes('text-h4')
                    ui.label('Информация, фотограф')
                with ui.tab_panel(banner):
                    ui.label('Баннер').classes('text-h4')
                    ui.label('Информация, баннер')
