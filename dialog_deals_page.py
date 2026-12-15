from nicegui import ui
import datetime
import employees
import control_transform

# ---------------------------------------------------------------------------
# Имена справочников — при необходимости поменяйте под вашу схему
# ---------------------------------------------------------------------------
DICT_EMPLOYEES = 'EMPLOYEES'                # справочник (ID, FULLNAME)
DICT_STATUS_DEAL = 'DICT_STATUS_DEAL'       # справочник (ID, NAME)
DICT_LAWYERS = 'LAWYERS'                    # справочник (ID, NAME)
DICT_OFFICE = 'DICT_OFFICE'                 # справочник (ID, NAME)

def edit_insert_deal(connection, row_id, on_close=None):
    """
    Открывает диалог редактирования одной записи сделкам, объектам по её ID.
    :param connection: активное соединение с Firebird
    :param row_id: идентификатор записи (ID) в таблице avitoservice
    :param on_close: необязательный колбэк, вызывается при любом закрытии
                     диалога с результатом:
                        'cancel'  — отмена / закрытие без сохранения
                        'saved'   — сохранено (UPDATE)
                        'created' — создано (INSERT, «Сохранить как новый»)
    """
    
    try:
        row_id = int(row_id)
    except (TypeError, ValueError):
        ui.notify(f'Некорректный ID записи: {row_id!r}', type='negative')
        return

    data = _load_data_by_id(connection, row_id)
    if data is None:
        ui.notify(f'Запись с ID {row_id} не найдена', type='negative')
        return

    employees_dict = _load_dict(connection, DICT_EMPLOYEES, 'id', 'fullname')
    status_deal_dict = _load_dict(connection, DICT_STATUS_DEAL, 'id', 'name')
    lawyers_dict = _load_dict(connection, DICT_LAWYERS, 'id', 'fullname')
    office_dict = _load_dict(connection, DICT_OFFICE, 'id', 'name')

    _build_edit_dialog(connection, data, employees_dict, status_deal_dict, lawyers_dict, office_dict, on_close)

# ---------------------------------------------------------------------------
# Чтение данных
# ---------------------------------------------------------------------------

def _load_data_by_id(connection, row_id):
    """Читает одну запись по ID."""
    cur = connection.cursor()
    try:
        if row_id==-1:
            result = {
                'ID'             : -1,
                'DATA_OF'        : datetime.datetime.now().date(),
                'EMPLOYEE_ID'    : None,
                'NUM_OBJECT'     : '',
                'STATUS_DEAL_ID' : 1,
                'ADDRESS'        : '',
                'DATECOMPLETE'   : None,
                'SUMDEAL'        : 0,
                'COMMENT'        : '',
                'OFFICE_ID'      : 1,
                'LAWYER_ID'      : 1,
            }
        else: # UNPAID_SUM,
            cur.execute("""
                SELECT
                    ID, CREATEDATE, EMPLOYEE_ID, NUM_OBJECT, STATUS_DEAL_ID, ADDRESS,
                    DATECOMPLETE, SUMDEAL, COMMENT, OFFICE_ID, LAWYER_ID 
                    FROM DEAL_OBJECTS
                    WHERE ID = ?
            """, [row_id])
            record = cur.fetchone()
            if record is None:
                result = None
            else:
                result = {
                    'ID'             : record[0],
                    'DATA_OF'        : record[1],
                    'EMPLOYEE_ID'    : record[2],
                    'NUM_OBJECT'     : record[3],
                    'STATUS_DEAL_ID' : record[4],
                    'ADDRESS'        : record[5],
                    'DATECOMPLETE'   : record[6],
                    'SUMDEAL'        : record[7],
                    'COMMENT'        : record[8],
                    'OFFICE_ID'      : record[9],
                    'LAWYER_ID'      : record[10],
                }

        return result
    finally:
        cur.close()

def _load_dict(connection, table_name, field_id, field_val):
    cur = connection.cursor()
    try:
        cur.execute(f"SELECT {field_id}, {field_val} FROM {table_name} ORDER BY {field_val}")
        return [(r[0], r[1]) for r in cur.fetchall()]
    finally:
        cur.close()

# ---------------------------------------------------------------------------
# Диалог
# ---------------------------------------------------------------------------

def _build_edit_dialog(connection, data, employees_dict, status_deal_dict, lawyers_dict, office_dict, on_close=None):
    employees_options = {r[0]: r[1] for r in employees_dict}
    status_deal_options = {r[0]: r[1] for r in status_deal_dict}
    lawyers_options = {r[0]: r[1] for r in lawyers_dict}
    office_options = {r[0]: r[1] for r in office_dict}

    initial_date = control_transform.to_date(data.get('DATA_OF'))
    initial_sumdeal = control_transform.to_decimal_str(data.get('SUMDEAL'))
    initial_datecomplete = control_transform.to_date(data.get('DATECOMPLETE'))

    with ui.dialog() as dialog, ui.card().classes('w-[600px]'):
        state = {'closed': False}

        def _finish(result):
            if not state['closed']:
                state['closed'] = True
                if on_close is not None:
                    try:
                        on_close(result)
                    except Exception as ex:
                        ui.notify(f'Ошибка в on_close: {ex}', type='negative')
                dialog.close()

        dialog.on('hide', lambda: _finish('cancel'))

        title = ui.label(f'Редактирование информации о записи (ID: {data["ID"]})') \
            .classes('text-h6 q-mb-md')

        with ui.column().classes('w-full q-gutter-xs'):   # >>> ИЗМЕНЕНО!!!: q-gutter-sm → q-gutter-xs
            with ui.row().classes('w-full items-center'):
                ui.label('Дата').classes('w-32 text-caption text-grey-8')
                date_input = ui.input(
                    value=initial_date.strftime('%d.%m.%Y') if initial_date else ''
                ).props('mask="##.##.####" dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Эксперт').classes('w-32 text-caption text-grey-8')
                expert_select = ui.select(
                    options=employees_options,
                    value=(data.get('EMPLOYEE_ID')
                           if data.get('EMPLOYEE_ID') is not None else 1),
                    with_input=True,
                ).props('dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('номер объекта').classes('w-32 text-caption text-grey-8')
                num_object_input = ui.input(
                    value=data.get('NUM_OBJECT') or ''
                ).props('dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Статус сделки').classes('w-32 text-caption text-grey-8')
                status_deal_select = ui.select(
                    options=status_deal_options,
                    value=(data.get('STATUS_DEAL_ID')
                           if data.get('STATUS_DEAL_ID') is not None else 1),
                    with_input=True,
                ).props('dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Адрес').classes('w-32 text-caption text-grey-8')
                address_input = ui.textarea(
                    value=data.get('ADDRESS') or ''
                ).props('dense hide-bottom-space rows=3').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Дата завершения').classes('w-32 text-caption text-grey-8')
                datecomplete_input = ui.input(
                    value=initial_date.strftime('%d.%m.%Y') if initial_datecomplete else ''
                ).props('mask="##.##.####" dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Сумма').classes('w-32 text-caption text-grey-8')
                amount_input = ui.input(
                    value=initial_sumdeal,
                    validation={'Некорректное число': lambda v: control_transform.is_decimal(v)},
                ).props('dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Юрист').classes('w-32 text-caption text-grey-8')
                lawyers_select = ui.select(
                    options=lawyers_options,
                    value=(data.get('STATUS_ID')
                           if data.get('STATUS_ID') is not None else 1),
                    with_input=True,
                ).props('dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Офис').classes('w-32 text-caption text-grey-8')
                office_select = ui.select(
                    options=office_options,
                    value=(data.get('OFFICE_ID')
                           if data.get('OFFICE_ID') is not None else 1),
                    with_input=True,
                ).props('dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Комментарий').classes('w-32 text-caption text-grey-8')
                comment_input = ui.textarea(
                    value=data.get('COMMENT') or ''
                ).props('dense hide-bottom-space rows=3').classes('flex-1')

        save_as_new = ui.checkbox('Сохранить как новый', value=(data['ID']==-1)).classes('q-mt-sm')

        def on_mode_changed(e):
            is_new = bool(e.value) if hasattr(e, 'value') else bool(save_as_new.value)
            title.text = (f'Создание новой записи (на основе ID: {data["ID"]})'
                          if is_new else f'Редактирование записи (ID: {data["ID"]})')
            save_btn.text = 'Создать' if is_new else 'Сохранить'

        # кнопки необходимо создать до on_mode_changed, чтобы save_btn был доступен
        with ui.row().classes('w-full justify-end q-mt-md'):
            ui.button('Отмена', on_click=lambda: _finish('cancel')).props('flat')

            def save():
                _save_data(
                    connection, data['ID'],
                    {

                        'DATA_OF'         :date_input.value,
                        'EMPLOYEE_ID'     :expert_select.value,
                        'NUM_OBJECT'      :num_object_input.value,
                        'STATUS_DEAL_ID'  :status_deal_select.value,
                        'ADDRESS'         :address_input.value,
                        'DATECOMPLETE'    :datecomplete_input.value,
                        'SUMDEAL'         :amount_input.value,
                        'COMMENT'         :comment_input.value,
                        'OFFICE_ID'       :office_select.value,
                        'LAWYER_ID'       :lawyers_select.value,
                    },
                    as_new=bool(save_as_new.value),
                    finish=_finish,
                )

            save_btn = ui.button('Сохранить', color='primary', on_click=save)

        save_as_new.on_value_change(on_mode_changed)

    dialog.open()

# ---------------------------------------------------------------------------
# Сохранение
# ---------------------------------------------------------------------------

def _save_data(connection, row_id, values, as_new=False, finish=None):
    """
    finish(result): result = 'saved' | 'created'.
    При ошибке finish НЕ вызывается — диалог остаётся открытым.
    """
    date_val = control_transform.parse_date(values['DATA_OF'])
    if date_val is None:
        ui.notify('Некорректная дата (ожидается дд.мм.гггг)', type='negative')
        return

    if values['EMPLOYEE_ID'] is None:
        ui.notify('Не выбран эксперт', type='negative')
        return
    if values['STATUS_DEAL_ID'] is None:
        ui.notify('Не выбрано состояние объекта/сделки', type='negative')
        return

    if values['OFFICE_ID'] is None:
        ui.notify('Не выбран офис', type='negative')
        return

    if values['LAWYER_ID'] is None:
        ui.notify('Не выбран юрист', type='negative')
        return

    if not (values['ADDRESS'] or '').strip():
        ui.notify('Не заполнен адрес', type='negative')
        return

    _sum = control_transform.to_decimal_or_none(values['SUMDEAL'])
    if (_sum<=0):
        ui.notify('сумма должна быть больше нуля', type='negative')
        return

    datecomplete = control_transform.parse_date(values['DATECOMPLETE'])

    is_new_flag = 1 if as_new else 0
    result = None
    error_msg = None

    cur = connection.cursor()
    try:
        cur.execute(
            " SELECT RES_CODE FROM SAVE_DEAL(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                row_id,
                date_val,
                values['EMPLOYEE_ID'],
                values['NUM_OBJECT'],
                values['STATUS_DEAL_ID'],
                values['ADDRESS'],
                _sum,
                values['LAWYER_ID'],
                values['COMMENT'] or None,
                datecomplete,
                values['OFFICE_ID'],
                is_new_flag,
                employees.employees().get_autorized_user()
            ],
        )

        row_one = cur.fetchone()

        if row_one is not None and row_one[0] == 0:
            connection.commit()
            result = 'created' if as_new else 'saved'
        else:
            try:
                connection.rollback()
            except Exception: pass
            if row_one is None:
                error_msg = 'Процедура SAVE_DEAL не вернула результат'
            else:
                error_msg = f'Процедура SAVE_DEAL вернула код ошибки: {row_one[0]}'

    except Exception as e:
        try:
            connection.rollback()
        except Exception:
            pass
        error_msg = f'Ошибка сохранения: {e}'
    finally:
        cur.close()

    if result is not None:
        ui.notify('Создана новая запись' if result == 'created' else 'Изменения сохранены',
                  type='positive')
        if finish is not None:
            finish(result)
    else:
        ui.notify(error_msg, type='negative')