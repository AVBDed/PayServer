from nicegui import ui
import datetime
from decimal import Decimal
import employees
import dialog_employee
import session_state
import profiles_settings


class _UsersPanel:
    """Панель редактирования пользователей одного сеанса: у каждого пользователя своя."""

    def __init__(self):
        self.connection = None
        self._panel_refreshable = None
        self._add_btn = None
        self._can_edit = profiles_settings.can_edit('USERS', employees.employees().get_user_profile())

    def refresh(self, msg='notice'):
        try:
            new_rows = self.load_rows()
            self.table.rows[:] = new_rows
            self.table.update()

            if msg == 'show_notice':
                ui.notify('Данные обновлены', type='positive')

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
                SELECT ID, DATA_OF, EMPLOYEE_NAME, OFFICE_ID, OFFICE_NAME, STATUS_ID, STATUS_NAME, PERCENT_PAY, PROFILE_ID,
                       PROFILE_NAME
                FROM GET_DATA_EMPLOYEES
            """)
            field_names = [d[0].upper() for d in cur.description]

            for record in cur.fetchall():
                row = dict(zip(field_names, record))

                if isinstance(row.get('DATA_OF'), (datetime.date, datetime.datetime)):
                    row['DATA_OF'] = row['DATA_OF'].strftime('%d.%m.%Y')

                for num_field in ('PERCENT_PAY'):
                    val = row.get(num_field)
                    if isinstance(val, Decimal):
                        row[num_field] = f"{val:.2f}"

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

            dialog_employee.edit_insert_employee(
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

            dialog_employee.edit_insert_employee(
                self.connection, row_id, on_close=_after_edit
            )
        except Exception as ex:
            ui.notify(f'Ошибка открытия редактора: {ex}', type='negative')

    def on_refresh_clicked(self):
        """Кнопка «Обновить»: просто перечитываем данные."""
        self.refresh(msg='show_notice')

    def show_employee_panel(self, connection):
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
                background-color: #FFD995 !important;
            }
            .row-green > td {
                background-color: #C8EEC8 !important;
            }
            /* последняя колонка пустая: добирает остаток ширины таблицы,
               чтобы колонки данных не растягивались */
            .my-sticky-table .q-table th:last-child,
            .my-sticky-table .q-table td:last-child {
                border-left-width: 0 !important;
                padding: 0;
            }
            </style>
            ''', shared=True)

            with ui.row().classes('w-full items-center justify-between q-pa-sm'):
                ui.label('Данные по пользователям').classes('text-h6')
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
                {'name': 'actions',       'label': '',                                         'align': 'center',                   'style': 'width: 80px', 'headerStyle': 'width: 80px'},
                {'name': 'DATA_OF',       'label': 'Дата',           'field': 'DATA_OF',       'align': 'center', 'sortable': True, 'style': 'width: 10%', 'headerStyle': 'width: 10%'},
                {'name': 'EMPLOYEE_NAME', 'label': 'Эсперт',         'field': 'EMPLOYEE_NAME', 'align': 'left',   'sortable': True, 'style': 'width: 14%', 'headerStyle': 'width: 14%'},
                {'name': 'OFFICE_NAME',   'label': 'Офис',           'field': 'OFFICE_NAME',   'align': 'left',   'sortable': True, 'style': 'width: 10%', 'headerStyle': 'width: 10%'},
                {'name': 'STATUS_NAME',   'label': 'Статус',         'field': 'STATUS_NAME',   'align': 'left',   'sortable': True, 'style': 'width: 10%', 'headerStyle': 'width: 10%'},
                {'name': 'PERCENT_PAY',   'label': '% К.В.',         'field': 'PERCENT_PAY',   'align': 'center', 'sortable': True, 'style': 'width: 10%', 'headerStyle': 'width: 10%'},
                {'name': 'PROFILE_NAME',  'label': 'Профиль',        'field': 'PROFILE_NAME',  'align': 'left',   'sortable': True, 'style': 'width: 12%', 'headerStyle': 'width: 12%'},
                {'name': 'spacer',        'label': '',                                         'align': 'left'},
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
                        </template>
                        <template v-else-if="col.name === 'spacer'"></template>
                        <template v-else>
                            {{ col.value }}
                        </template>
                    </q-td>
                </q-tr>
            ''')

            self.table.on('only_actual_changed', self.on_only_actual_changed)
            self.table.on('refresh_request', self.on_refresh_clicked)
            self.table.on('edit_row', self.on_edit_row)
            self.table.on('add_row', self.on_add_row)

            self.refresh(msg='no_notice')

        self._panel_refreshable = build_panel
        build_panel()

        return self.table


def users_panel() -> _UsersPanel:
    """Панель Пользователи текущего сеанса."""
    return session_state.get('users_panel', _UsersPanel)
