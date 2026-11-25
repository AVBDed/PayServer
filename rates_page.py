from nicegui import ui
import datetime
from decimal import Decimal

class rate_panel:

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self.connection = None
            self.state = {'only_actual': False}
            self._panel_refreshable = None

        self._initialized = True

    def refresh(self, msg = 'notice'):
        try:
            new_rows = self.load_rows(only_actual=self.state['only_actual'])
            self.table.rows[:] = new_rows
            self.table.update()

            if msg=='show_notice':
                ui.notify('Данные обновлены', type='positive')
        except Exception as e:
            ui.notify(f'Ошибка обновления: {e}', type='negative')

    def on_only_actual_changed(self, e):
        self.state['only_actual'] = bool(e.args)
        if self._panel_refreshable is not None:
            self._panel_refreshable.refresh()

    def load_rows(self, only_actual=False):
        """Читает данные из процедуры и возвращает список словарей."""
        rows = []

        cur = self.connection.cursor()
        try:
            cur.execute("""
                SELECT ID, DATA_OF, RATE_MEAN, RATE_SORT, RATE_SUM, STATUS_RATE, STATUS_ID, COMMENT
                FROM GET_DATA_RATES(?)
            """, [int(only_actual)])
            field_names = [d[0].upper() for d in cur.description]

            for record in cur.fetchall():
                row = dict(zip(field_names, record))

                status_id = row.get('STATUS_ID')
                row['_row_class'] = (
                    'row-green'
                    if status_id is not None and int(status_id) != 1
                    else ''
                )

                if isinstance(row.get('DATA_OF'), (datetime.date, datetime.datetime)):
                    row['DATA_OF'] = row['DATA_OF'].strftime('%d.%m.%Y')
                for num_field in ('RATE_MEAN', 'RATE_SUM'):
                    val = row.get(num_field)
                    if isinstance(val, Decimal):
                        row[num_field] = f"{val:.2f}"
                rows.append(row)

            self.connection.commit()
        finally:
            cur.close()
        return rows

    def on_refresh_clicked(self):
        """Кнопка «Обновить»: просто перечитываем данные."""
        self.refresh(msg='show_notice')

    def show_rate_panel(self, connection):
        self.connection = connection
    
        @ui.refreshable
        def build_panel():
            # CSS можно вынести наружу, но внутри refreshable он добавляется
            # один раз на страницу благодаря shared=True — дублирования не будет
            ui.add_head_html('''
            <style>
            .my-sticky-table {
                display: flex;
                flex-direction: column;
                height: 700px;
            }
            .my-sticky-table .q-table__top {
                position: sticky;
                top: 0;
                background-color: #fff;
                z-index: 10;
                flex-shrink: 0;
            }
            .my-sticky-table .q-table__middle {
                flex: 1 1 auto;
                overflow-y: auto;
            }
            .my-sticky-table .q-table__middle thead tr th {
                position: sticky;
                top: 0;
                background-color: #fff;
                z-index: 5;
            }
            .row-green > td {
                background-color: #3CB371 !important;
            }
            </style>
            ''', shared=True)

            columns = [
                {'name': 'DATA_OF',     'label': 'Дата',         'field': 'DATA_OF',     'align': 'center', 'sortable': True, 'style': 'width: 9%',  'headerStyle': 'width: 9%'},
                {'name': 'RATE_MEAN',   'label': 'Тариф',        'field': 'RATE_MEAN',   'align': 'left',   'sortable': True, 'style': 'width: 10%', 'headerStyle': 'width: 10%'},
                {'name': 'RATE_SORT',   'label': 'Наименование', 'field': 'RATE_SORT',   'align': 'left',   'sortable': True, 'style': 'width: 17%', 'headerStyle': 'width: 17%'},
                {'name': 'RATE_SUM',    'label': 'Сумма',        'field': 'RATE_SUM',    'align': 'right',  'sortable': True, 'style': 'width: 10%', 'headerStyle': 'width: 10%'},
                {'name': 'STATUS_RATE', 'label': 'Статус',       'field': 'STATUS_RATE', 'align': 'left',   'sortable': True, 'style': 'width: 10%', 'headerStyle': 'width: 10%'},
                {'name': 'COMMENT',     'label': 'Комментарий',  'field': 'COMMENT',     'align': 'left',   'sortable': True, 'style': 'width: 44%', 'headerStyle': 'width: 44%'},
            ]

            self.table = ui.table(columns=columns, rows=[], row_key='ID') \
                .classes('my-sticky-table w-full') \
                .props('separator=cell')

            # ИЗМЕНЕНО: initial_only_actual вычисляется при каждой перерисовке
            initial_only_actual = 'true' if self.state['only_actual'] else 'false'

            self.table.add_slot('top', f'''
                <div class="row items-center justify-between q-pa-sm" style="width: 100%;">
                    <div class="text-h6">Данные по тарифам</div>
                    <div class="row items-center q-gutter-md">
                        <q-checkbox
                            :model-value="{initial_only_actual}"
                            @update:model-value="val => $parent.$emit('only_actual_changed', val)"
                            label="только актуальные"
                            color="primary"
                        />
                        <q-btn color="primary" icon="refresh" label="Обновить"
                            @click="() => $parent.$emit('refresh_request')" />
                    </div>
                </div>
            ''')

            self.table.add_slot('body', r'''
                <q-tr :props="props" :class="props.row._row_class">
                    <q-td v-for="col in props.cols" :key="col.name" :props="props">
                        {{ col.value }}
                    </q-td>
                </q-tr>
            ''')

            # ИЗМЕНЕНО: подписки — обработчики-методы, а не лямбды,
            # чтобы избежать замыканий на устаревшие объекты
            self.table.on('only_actual_changed', self.on_only_actual_changed)
            self.table.on('refresh_request', self.on_refresh_clicked)

            # Первичная/повторная загрузка данных (без уведомления)
            self.refresh(msg='no_notice')

        # ИЗМЕНЕНО: сохраняем ссылку на refreshable и строим панель первый раз
        self._panel_refreshable = build_panel
        build_panel()

        return self.table
    