from nicegui import ui
import datetime
from decimal import Decimal
import employees
import dialog_avito_page

class avito_panel:

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self.connection = None
            self._panel_refreshable = None
            self._add_btn = None

        self._initialized = True

    def refresh(self, msg='notice'):
        try:
            new_rows = self.load_rows()
            self.table.rows[:] = new_rows
            self.table.update()

            if msg == 'show_notice':
                ui.notify('Данные обновлены', type='positive')

            if msg == 'delete_notice':
                ui.notify('Данные удалены', type='positive')

            if msg == 'no_notice':
                pass  # тихое обновление без уведомления

        except Exception as e:
            ui.notify(f'Ошибка обновления: {e}', type='negative')

    def on_only_actual_changed(self, e):
        if self._panel_refreshable is not None:
            self._panel_refreshable.refresh()

    def load_rows(self):
        """Читает данные из процедуры и возвращает список словарей."""
        rows = []

        cur = self.connection.cursor()
        try:
            cur.execute("""
                SELECT
                    ID, DATA_OF, EMPLOYEE_ID, EMPLOYEE_NAME, NUM_OBJECT, SORT_A_SERVICE, ADDRESS,
                    NUMOFDAYS, AMOUNT, STATUS_ID, STATUS_PAY, PAY_AFTER_DATE, COMMENT
                FROM GET_DATA_AVITO(?)
            """, [employees.employees().get_autorized_user()])
            field_names = [d[0].upper() for d in cur.description]

            for record in cur.fetchall():
                row = dict(zip(field_names, record))

                if isinstance(row.get('DATA_OF'), (datetime.date, datetime.datetime)):
                    row['DATA_OF'] = row['DATA_OF'].strftime('%d.%m.%Y')
                for num_field in ('RATE_MEAN', 'RATE_SUM'):
                    val = row.get(num_field)
                    if isinstance(val, Decimal):
                        row[num_field] = f"{val:.2f}"

                status_id = row.get('STATUS_ID')
                if status_id == 2:
                    row['_row_class'] = 'row-orange'
                elif status_id == 3:
                    row['_row_class'] = 'row-green'
                else:
                    row['_row_class'] = ''

                rows.append(row)

            self.connection.commit()
        finally:
            cur.close()
        return rows

    def on_add_row(self, e=None):
        try:
            def _after_create(result):
                if result in ('saved', 'created'):
                    if self._panel_refreshable is not None:
                        self._panel_refreshable.refresh()
                    else:
                        self.refresh(msg='no_notice')

            dialog_avito_page.edit_insert_avito(
                self.connection, -1, on_close=_after_create
            )
        except Exception as ex:
            ui.notify(f'Ошибка открытия редактора: {ex}', type='negative')

    def on_edit_row(self, e):
        """Обработчик кнопки «Редактировать» на строке."""
        try:
            row_id = e.args
            if isinstance(row_id, (list, tuple)):
                row_id = row_id[0]

            def _after_edit(result):
                if result in ('saved', 'created'):
                    if self._panel_refreshable is not None:
                        self._panel_refreshable.refresh()
                    else:
                        self.refresh(msg='no_notice')

            dialog_avito_page.edit_insert_avito(
                self.connection, row_id, on_close=_after_edit
            )
        except Exception as ex:
            ui.notify(f'Ошибка открытия редактора: {ex}', type='negative')

    def _delete_row(self, row_id):
        cur = self.connection.cursor()
        cur.execute("delete from rates where id=?", [row_id])
        self.connection.commit()
        self.refresh('delete_notice')

    def on_delete_row(self, e):
        """Обработчик кнопки «Удалить» на строке."""
        row_id = e.args
        with self.table:
            with ui.dialog() as dialog, ui.card():
                ui.label('Удалить запись?').classes('text-h6')
                ui.label(f'ID: {row_id}').classes('text-caption text-grey')
                with ui.row().classes('w-full justify-end'):
                    ui.button('Отмена', on_click=dialog.close).props('flat')
                    ui.button(
                        'Удалить', color='negative',
                        on_click=lambda: (dialog.close(), self._delete_row(row_id)),
                    )
        dialog.open()

    def on_refresh_clicked(self):
        """Кнопка «Обновить»: просто перечитываем данные."""
        self.refresh(msg='show_notice')

    def show_avito_panel(self, connection):
        self.connection = connection

        @ui.refreshable
        def build_panel():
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
            .row-orange > td {
                background-color: #FFA500 !important;
            }
            .row-green > td {
                background-color: #3CB371 !important;
            }
            </style>
            ''', shared=True)

            with ui.row().classes('w-full items-center justify-between q-pa-sm'):
                ui.label('Данные по Авито').classes('text-h6')
                with ui.row().classes('items-center q-gutter-md'):
                    self._add_btn = ui.button(
                        'Добавить', icon='add', color='positive',
                        on_click=self.on_add_row,
                    )
                    ui.button(
                        'Обновить', icon='refresh', color='primary',
                        on_click=self.on_refresh_clicked,
                    )

            columns = [
                {'name': 'actions',       'label': '',                                         'align': 'center',                   'style': 'width: 80px'},
                {'name': 'DATA_OF',       'label': 'Дата',           'field': 'DATA_OF',       'align': 'center', 'sortable': True, 'style': 'width: 8%',  'headerStyle': 'width: 8%'},
                {'name': 'EMPLOYEE_NAME', 'label': 'Эсперт',         'field': 'EMPLOYEE_NAME', 'align': 'left',   'sortable': True, 'style': 'width: 13%', 'headerStyle': 'width: 13%'},
                {'name': 'NUM_OBJECT',    'label': 'Объкт №',        'field': 'NUM_OBJECT',    'align': 'left',   'sortable': True, 'style': 'width: 8%',  'headerStyle': 'width: 8%'},
                {'name': 'SORT_A_SERVICE','label': 'Вид',            'field': 'SORT_A_SERVICE','align': 'left',   'sortable': True, 'style': 'width: 10%', 'headerStyle': 'width: 10%'},
                {'name': 'ADDRESS',       'label': 'Адрес',          'field': 'ADDRESS',       'align': 'left',   'sortable': True, 'style': 'width: 15%', 'headerStyle': 'width: 15%'},
                {'name': 'NUMOFDAYS',     'label': 'Срок размещения','field': 'NUMOFDAYS',     'align': 'center', 'sortable': True, 'style': 'width: 10%', 'headerStyle': 'width: 10%'},
                {'name': 'AMOUNT',        'label': 'Софинанс',       'field': 'AMOUNT',        'align': 'right',  'sortable': True, 'style': 'width: 9%',  'headerStyle': 'width: 9%'},
                {'name': 'STATUS_PAY',    'label': 'Статус',         'field': 'STATUS_PAY',    'align': 'left',   'sortable': True, 'style': 'width: 10%', 'headerStyle': 'width: 10%'},
                {'name': 'PAY_AFTER_DATE','label': 'Отложено(Дата)', 'field': 'PAY_AFTER_DATE','align': 'center', 'sortable': True, 'style': 'width: 8%',  'headerStyle': 'width: 8%'},
                {'name': 'COMMENT',       'label': 'Комментарий',    'field': 'COMMENT',       'align': 'left',   'sortable': True, 'style': 'width: 9%',  'headerStyle': 'width: 9%'},
            ]

            self.table = ui.table(columns=columns, rows=[], row_key='ID') \
                .classes('my-sticky-table w-full') \
                .props('separator=cell no-data-label="Нет данных"')

            # self.table.add_slot('top', f'''
            #     <div class="row items-center justify-between q-pa-sm" style="width: 100%;">
            #         <div class="text-h6">Данные по Авито</div>
            #         <div class="row items-center q-gutter-md">
            #             <q-btn color="primary" icon="refresh" label="Обновить"
            #                 @click="() => $parent.$emit('refresh_request')" />
            #         </div>
            #     </div>
            # ''')

            self.table.add_slot('body', r'''
                <q-tr :props="props" :class="props.row._row_class">
                    <q-td v-for="col in props.cols" :key="col.name" :props="props">
                        <template v-if="col.name === 'actions'">
                            <q-btn flat dense round icon="edit" color="primary"
                                @click.stop="$parent.$emit('edit_row', props.row.ID)" />
                            <q-btn flat dense round icon="delete" color="negative"
                                @click.stop="$parent.$emit('delete_row', props.row.ID)" />
                        </template>
                        <template v-else>
                            {{ col.value }}
                        </template>
                    </q-td>
                </q-tr>
            ''')

            self.table.on('only_actual_changed', self.on_only_actual_changed)
            self.table.on('refresh_request', self.on_refresh_clicked)

            self.table.on('edit_row', self.on_edit_row)
            self.table.on('delete_row', self.on_delete_row)

            self.table.on('add_row', self.on_add_row)

            self.refresh(msg='no_notice')

        self._panel_refreshable = build_panel
        build_panel()

        return self.table