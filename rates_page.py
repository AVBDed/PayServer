from nicegui import ui
import datetime
from decimal import Decimal
import browser_storage
import dialog_edit_rates
import employees
import session_state
import profiles_settings

class _RatePanel:
    """Панель тарифов одного сеанса: у каждого пользователя своя."""

    def __init__(self):
        self.connection = None
        self.state = {'only_actual': False}
        self._panel_refreshable = None
        self._can_edit = profiles_settings.can_edit('RATES', employees.employees().get_user_profile())

    def refresh(self, msg='notice'):
        try:
            new_rows = self.load_rows(only_actual=self.state['only_actual'])
            self.table.rows[:] = new_rows
            self.table.update()

            if msg=='show_notice':
                ui.notify('Данные обновлены', type='positive')

            if msg=='delete_notice':
                ui.notify('Данные удалены', type='positive')

        except Exception as e:
            ui.notify(f'Ошибка обновления: {e}', type='negative')

    def on_only_actual_changed(self, e):
        self.state['only_actual'] = bool(e.args)
        # настройка запоминается на компьютере пользователя
        browser_storage.save(**{browser_storage.RATES_ONLY_ACTUAL: self.state['only_actual']})
        if self._panel_refreshable is not None:
            self._panel_refreshable.refresh()

    def load_rows(self, only_actual=False):
        """Читает данные из процедуры и возвращает список словарей."""
        rows = []

        cur = self.connection.cursor()
        try:
            cur.execute("""
                SELECT
                    ID, DATA_OF, RATES_ID, RATE_MEAN, RATE_SORT_ID, RATE_SORT, RATE_SUM, CO_FINANCING,
                    STATUS_RATE, STATUS_ID, COMMENT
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
                for num_field in ('RATE_MEAN', 'RATE_SUM', 'CO_FINANCING'):
                    val = row.get(num_field)
                    if isinstance(val, Decimal):
                        row[num_field] = f"{val:.2f}"
                rows.append(row)

            self.connection.commit()
        finally:
            cur.close()
        return rows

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

            dialog_edit_rates.edit_insert_rate(
                self.connection, row_id, on_close=_after_edit
            )
        except Exception as ex:
            ui.notify(f'Ошибка открытия редактора: {ex}', type='negative')

    def _delete_row(self, row_id):
        cur = self.connection.cursor()
        cur.execute("select rescode from DELETE_rate(?, ?)", [row_id, employees.employees().get_autorized_user()])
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

    def show_rate_panel(self, connection, only_actual=None):
        self.connection = connection
        if only_actual is not None:
            # состояние флажка, сохранённое на компьютере пользователя
            self.state['only_actual'] = bool(only_actual)
    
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
            .row-green > td {
                background-color: #C8EEC8 !important;
            }
            </style>
            ''', shared=True)

            columns = [
                {'name': 'actions',     'label': '',                                     'align': 'center',                   'style': 'width: 80px'},
                {'name': 'DATA_OF',     'label': 'Дата',         'field': 'DATA_OF',     'align': 'center', 'sortable': True, 'style': 'width: 9%',  'headerStyle': 'width: 9%'},
                {'name': 'RATE_MEAN',   'label': 'Тариф',        'field': 'RATE_MEAN',   'align': 'left',   'sortable': True, 'style': 'width: 10%', 'headerStyle': 'width: 10%'},
                {'name': 'RATE_SORT',   'label': 'Наименование', 'field': 'RATE_SORT',   'align': 'left',   'sortable': True, 'style': 'width: 17%', 'headerStyle': 'width: 17%'},
                {'name': 'RATE_SUM',    'label': 'Сумма',        'field': 'RATE_SUM',    'align': 'right',  'sortable': True, 'style': 'width: 10%', 'headerStyle': 'width: 10%'},
                {'name': 'CO_FINANCING','label': 'Софинанс',     'field': 'CO_FINANCING','align': 'right',  'sortable': True, 'style': 'width: 10%', 'headerStyle': 'width: 10%'},
                {'name': 'STATUS_RATE', 'label': 'Статус',       'field': 'STATUS_RATE', 'align': 'left',   'sortable': True, 'style': 'width: 10%', 'headerStyle': 'width: 10%'},
                {'name': 'COMMENT',     'label': 'Комментарий',  'field': 'COMMENT',     'align': 'left',   'sortable': True, 'style': 'width: 44%', 'headerStyle': 'width: 44%'},
            ]

            self.table = ui.table(columns=columns, rows=[], row_key='ID') \
                .classes('my-sticky-table w-full') \
                .props('separator=cell')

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
            self.refresh(msg='no_notice')

        self._panel_refreshable = build_panel
        build_panel()

        return self.table


def rate_panel() -> _RatePanel:
    """Панель тарифов текущего сеанса."""
    return session_state.get('rates_panel', _RatePanel)
