# from pathlib import Path
from nicegui import ui, app
import forconnect
import employees

def build_rows(cursor):
    field_names = [d[0].lower() for d in cursor.description]  # имена полей из описания
    return [dict(zip(field_names, row)) for row in cursor.fetchall()]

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
                    ui.label('Общая информация').classes('text-h4')

                    columns = [
                        {'name': 'employee_name',    'label': 'Сотрудник',           'field': 'employee_name',
                         'align': 'left',  'style': 'width: 180px', 'headerStyle':   'width: 180px'},
                        {'name': 'office_name',      'label': 'Офис',                  'field': 'office_name',
                         'align': 'left',  'style': 'width: 160px', 'headerStyle':     'width: 160px'},
                        {'name': 'percent_pay',      'label': '% перечислений',        'field': 'percent_pay',
                         'align': 'right', 'style': 'width: 100px', 'headerStyle':     'width: 100px'},
                        {'name': 'issued_amount',    'label': 'Расчетка',              'field': 'issued_amount',
                         'align': 'right', 'style': 'width: 120px', 'headerStyle':     'width: 120px'},
                        {'name': 'amount_remaining', 'label': 'Итого к возмещению',    'field': 'amount_remaining',
                         'align': 'right', 'style': 'width: 120px', 'headerStyle':     'width: 120px'},
                        {'name': 'avito_sum',        'label': 'АВИТО',                 'field': 'avito_sum',
                         'align': 'right', 'style': 'width: 120px', 'headerStyle':     'width: 120px'},
                        {'name': 'photographer_sum', 'label': 'Фотограф',              'field': 'photographer_sum',
                         'align': 'right', 'style': 'width: 120px', 'headerStyle':     'width: 120px'},
                        {'name': 'banner_sum',       'label': 'Баннер',                'field': 'banner_sum',
                         'align': 'right', 'style': 'width: 120px', 'headerStyle':     'width: 120px'},
                    ]
                    
                    cur = conn.cursor()
                    cur.execute("SELECT\
                                    EMPLOYEE_NAME, OFFICE_NAME, PERCENT_PAY, ISSUED_AMOUNT, AMOUNT_REMAINING,\
                                    AVITO_SUM, PHOTOGRAPHER_SUM, BANNER_SUM\
                                    FROM GET_COMMON_INFO(?)", [user_id])

                    col_names = [c['name'] for c in columns]
                    rows = [dict(zip(col_names, r)) for r in cur.fetchall()]

                    ui.table(columns=columns, rows=rows, row_key='employee_name').classes('w-full').props('table-header-class=hidden')
                    cur.close()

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
