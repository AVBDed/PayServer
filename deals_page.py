from nicegui import ui
import datetime
from decimal import Decimal
import employees
import dialog_deal_objects
import session_state
import profiles_settings

class _DealsObjectsPanel:
    """Панель объектов и сделок одного сеанса: у каждого пользователя своя."""

    def __init__(self):
        self.connection = None
        self._panel_refreshable = None
        self._add_btn = None
        self._can_edit = profiles_settings.can_edit('DEALS', employees.employees().get_user_profile())

    def refresh(self, msg='notice'):
        try:
            new_rows = self.load_rows()
            self.table.rows[:] = new_rows
            self.table.update()

            if msg == 'show_notice':
                ui.notify('Данные обновлены', type='positive')

            if msg == 'delete_notice':
                ui.notify('Данные удалены', type='positive')

            # if msg == 'no_notice': pass  # тихое обновление без уведомления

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
                    ID, DATA_OF, EMPLOYEE_ID, EMPLOYEE_NAME, NUM_OBJECT, ADDRESS, OBJECT_TYPE_ID, OBJECT_TYPE,
                    SUM_DEAL, KV_SUM, LAWYER_ID, LAWYER_NAME, CLIENT_TYPE_ID, CLIENT_TYPE, DRAFT_RECORDS_ID,
                    STATUS_ID, STATUS_DEAL, COMMIS_REWARD, COMMIS_PERCENT, COMMIS_EMPLOYEE, COMMIS_COMPANY, COMMENT
                FROM GET_DATA_DEALS(?)
            """, [employees.employees().get_autorized_user()])
            field_names = [d[0].upper() for d in cur.description]

            for record in cur.fetchall():
                row = dict(zip(field_names, record))

                if isinstance(row.get('DATA_OF'), (datetime.date, datetime.datetime)):
                    row['DATA_OF'] = row['DATA_OF'].strftime('%d.%m.%Y')
                for num_field in ('SUM_DEAL', 'KV_SUM', 'COMMIS_REWARD', 'COMMIS_PERCENT', 'COMMIS_EMPLOYEE'):
                    val = row.get(num_field)
                    if isinstance(val, Decimal):
                        row[num_field] = f"{val:.2f}"

                status_id = row.get('STATUS_ID')
                if status_id == 2:
                    pass
                    # row['_row_class'] = 'row-orange'
                elif status_id == 3:
                    row['_row_class'] = 'row-green'
                else:
                    row['_row_class'] = ''

                rows.append(row)

        finally:
            cur.close()

        self.connection.commit()

        return rows

    def on_add_row(self, e=None):
        if not self._can_edit:
            ui.notify('Создание записи запрещено', type='negative')
            return
        try:
            def _after_create(result):
                if result in ('saved', 'created'):
                    if self._panel_refreshable is not None:
                        self._panel_refreshable.refresh()
                    else:
                        self.refresh(msg='no_notice')

            dialog_deal_objects.edit_insert_deal(
                self.connection, -1, on_close=_after_create
            )
        except Exception as ex:
            ui.notify(f'Ошибка открытия редактора: {ex}', type='negative')

    def on_edit_row(self, e):
        """Обработчик кнопки «Редактировать» на строке."""
        if not self._can_edit:
            ui.notify('Редактирование записи запрещено', type='negative')
            return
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

            dialog_deal_objects.edit_insert_deal(
                self.connection, row_id, on_close=_after_edit
            )
        except Exception as ex:
            ui.notify(f'Ошибка открытия редактора: {ex}', type='negative')

    def _delete_row(self, row_id):
        cur = self.connection.cursor()
        cur.execute("SELECT RESCODE FROM DELETE_DEAL(?, ?)", [row_id, employees.employees().get_autorized_user()])
        record = cur.fetchone()
        cur.close()
        self.connection.commit()
        self.refresh('delete_notice')

    def on_delete_row(self, e):
        """Обработчик кнопки «Удалить» на строке."""
        if not self._can_edit:
            ui.notify('Удаление записи запрещено', type='negative')
            return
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

    def show_deal_objects_panel(self, connection):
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
                background-color: #C8EEC8 !important;
            }
            </style>
            ''', shared=True)

            with ui.row().classes('w-full items-center justify-between q-pa-sm'):
                ui.label('Данные по сделкам').classes('text-h6')
                with ui.row().classes('items-center q-gutter-md'):
                    ui.button(
                        'Обновить', icon='refresh', color='primary',
                        on_click=self.on_refresh_clicked,
                    )

            columns = [
                {'name': 'actions',         'label': '',                                          'align': 'center',                   'style': 'width: 80px'},
                {'name': 'DATA_OF',         'label': 'Дата',           'field': 'DATA_OF',        'align': 'center', 'sortable': True, 'style': 'width: 8%',  'headerStyle': 'width: 8%'},
                {'name': 'EMPLOYEE_NAME',   'label': 'Эсперт',         'field': 'EMPLOYEE_NAME',  'align': 'left',   'sortable': True, 'style': 'width: 11%', 'headerStyle': 'width: 11%'},
                {'name': 'NUM_OBJECT',      'label': 'Объкт №',        'field': 'NUM_OBJECT',     'align': 'left',   'sortable': True, 'style': 'width: 7%',  'headerStyle': 'width: 7%'},
                {'name': 'ADDRESS',         'label': 'Адрес',          'field': 'ADDRESS',        'align': 'left',   'sortable': True, 'style': 'width: 17%', 'headerStyle': 'width: 17%'},
                {'name': 'OBJECT_TYPE',     'label': 'тип объекта',    'field': 'OBJECT_TYPE',    'align': 'left',   'sortable': True, 'style': 'width: 10%', 'headerStyle': 'width: 10%'},
                {'name': 'SUM_DEAL',        'label': 'Сумма сделки',   'field': 'SUM_DEAL',       'align': 'right',  'sortable': True, 'style': 'width: 10%', 'headerStyle': 'width: 10%'},
                {'name': 'KV_SUM',          'label': 'К.В. %',         'field': 'KV_SUM',         'align': 'right',  'sortable': True, 'style': 'width: 7%',  'headerStyle': 'width: 7%'},
                {'name': 'STATUS_DEAL',     'label': 'Статус',         'field': 'STATUS_REC',     'align': 'left',   'sortable': True, 'style': 'width: 10%', 'headerStyle': 'width: 10%'},
                {'name': 'LAWYER_NAME',     'label': 'Юрист',          'field': 'LAWYER_NAME',    'align': 'left',   'sortable': True, 'style': 'width: 11%', 'headerStyle': 'width: 11%'},
                {'name': 'CLIENT_TYPE',     'label': 'Тип клиента',    'field': 'CLIENT_TYPE',    'align': 'left',   'sortable': True, 'style': 'width: 9%',  'headerStyle': 'width: 9%'},
                {'name': 'COMMIS_REWARD',   'label': 'К.В.',           'field': 'COMMIS_REWARD',  'align': 'right',  'sortable': True, 'style': 'width: 7%',  'headerStyle': 'width: 7%'},
                {'name': 'COMMIS_PERCENT',  'label': '% эксперта',     'field': 'COMMIS_PERCENT', 'align': 'right',  'sortable': True, 'style': 'width: 7%',  'headerStyle': 'width: 7%'},
                {'name': 'COMMIS_EMPLOYEE', 'label': 'К.В. эксперта',  'field': 'COMMIS_EMPLOYEE','align': 'right',  'sortable': True, 'style': 'width: 7%',  'headerStyle': 'width: 7%'},
                {'name': 'COMMIS_COMPANY',  'label': 'К.В. компании',  'field': 'COMMIS_COMPANY', 'align': 'right',  'sortable': True, 'style': 'width: 7%',  'headerStyle': 'width: 7%'},
                {'name': 'COMMENT',         'label': 'Комментарий',    'field': 'COMMENT',        'align': 'left',   'sortable': True, 'style': 'width: 10%', 'headerStyle': 'width: 10%'},
            ]

            self.table = ui.table(columns=columns, rows=[], row_key='ID') \
                .classes('my-sticky-table w-full') \
                .props('separator=cell no-data-label="Нет данных"')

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


def deals_objects_panel() -> _DealsObjectsPanel:
    """Панель объектов и сделок текущего сеанса."""
    return session_state.get('deals_objects_panel', _DealsObjectsPanel)