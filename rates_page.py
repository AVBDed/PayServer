from nicegui import ui
import datetime
from decimal import Decimal

def rate_panel(conn):
    columns = [
        {
            'name': 'DATA_OF',
            'label': 'Дата',
            'field': 'DATA_OF',
            'align': 'center',
            'style': 'width: 10%',
            'headerStyle': 'width: 10%'
        },
        {
            'name': 'RATE_MEAN',
            'label': 'Тариф',
            'field': 'RATE_MEAN',
            'align': 'left',
            'style': 'width: 11%',
            'headerStyle': 'width: 11%'
        },
        {
            'name': 'RATE_SORT',
            'label': 'Наименование',
            'field': 'RATE_SORT',
            'align': 'left',
            'style': 'width: 25%',
            'headerStyle': 'width: 25%'
        },
        {
            'name': 'RATE_SUM',
            'label': 'Сумма',
            'field': 'RATE_SUM',
            'align': 'right',
            'style': 'width: 14%',
            'headerStyle': 'width: 14%'
        },
        {
            'name': 'STATUS_RATE',
            'label': 'Статус',
            'field': 'STATUS_RATE',
            'align': 'left',
            'style': 'width: 16%',
            'headerStyle': 'width: 16%'
        },
        {
            'name': 'COMMENT',
            'label': 'Комментарий',
            'field': 'COMMENT',
            'align': 'left',
            'style': 'width: 24%',
            'headerStyle': 'width: 24%'
        },
    ]

    rows = []

    cur = conn.cursor()
    try:
        try:
            cur.execute("""
                SELECT ID, DATA_OF, RATE_MEAN, RATE_SORT, RATE_SUM, STATUS_RATE, COMMENT
                    FROM GET_DATA_RATES(0)
            """)
            # Имена полей из описания курсора (Firebird отдаёт их в верхнем регистре)
            field_names = [d[0].upper() for d in cur.description]

            for record in cur.fetchall():
                row = dict(zip(field_names, record))

                if isinstance(row.get('DATA_OF'), (datetime.date, datetime.datetime)):
                    row['DATA_OF'] = row['DATA_OF'].strftime('%d.%m.%Y')

                for num_field in ('RATE_MEAN', 'RATE_SUM'):
                    val = row.get(num_field)
                    if isinstance(val, Decimal):
                        row[num_field] = f"{val:.2f}"

                rows.append(row)
        finally:
            cur.close()
        table = ui.table(columns=columns, rows=rows, row_key='ID').classes('w-full')
    except Exception as e:
        ui.label(f'Ошибка загрузки данных: {e}').classes('text-negative')
        
    return table