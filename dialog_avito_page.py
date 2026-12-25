from nicegui import ui
import datetime
import employees
import control_transform
from dict_utils import _load_dict
from dict_utils import get_relation_of_sort
# import profiles_settings

# ---------------------------------------------------------------------------
# Имена справочников — при необходимости поменяйте под вашу схему
# ---------------------------------------------------------------------------
DICT_EMPLOYEES = 'EMPLOYEES'                # справочник (ID, FULLNAME)
DICT_STATUS_PAY = 'DICT_STATUS_PAYMENT'     # справочник (ID, NAME)
SORT_SERVICE = 'DICT_SORTSERVICE'           # справочник (ID, NAME)

def edit_insert_avito(connection, row_id, on_close=None):
    """
    Открывает диалог редактирования одной записи Авито по её ID.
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

    employees_dict =    _load_dict(connection, DICT_EMPLOYEES,  'id', 'fullname', 'WHERE STATUS_ID=1')
    status_pay_dict =   _load_dict(connection, DICT_STATUS_PAY, 'id', 'name', '')
    sort_service_dict = _load_dict(connection, SORT_SERVICE,    'id', 'name', ' WHERE SERVICE_TYPE_ID=1 ')

    _build_edit_dialog(connection, data, employees_dict, status_pay_dict, sort_service_dict, on_close)

# ---------------------------------------------------------------------------
# Чтение данных
# ---------------------------------------------------------------------------

def _load_data_by_id(connection, row_id):
    """Читает одну запись по ID."""
    cur = connection.cursor()
    try:

        if employees.employees().get_user_profile()==1:
            _imployee_id = None
        else:
            _imployee_id = employees.employees().get_autorized_user()

        if row_id==-1:
            result = {
                'ID'             : -1,
                'DATA_OF'        : datetime.datetime.now().date(),
                'EMPLOYEE_ID'    : _imployee_id,
                'NUM_OBJECT'     : '',
                'SORT_SERVICE_ID': None,
                'ADDRESS'        : '',
                'NUMOFDAYS'      : 30,
                'AMOUNT'         : 0,
                'STATUS_PAY_ID'  : 1,
                'COMMENT'        : '',
            }
        else:
            cur.execute("""
                SELECT
                    ID, CREATEDATE, EMPLOYEE_ID, NUM_OBJECT, SORT_SERVICE_ID, ADDRESS, NUMOFDAYS,
                    AMOUNT, STATUS_PAY_ID, COMMENT
                    FROM AVITOSERVICE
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
                    'SORT_SERVICE_ID': record[4],
                    'ADDRESS'        : record[5],
                    'NUMOFDAYS'      : record[6],
                    'AMOUNT'         : record[7],
                    'STATUS_PAY_ID'  : record[8],
                    'COMMENT'        : record[9],
                }

    finally:
        cur.close()

    return result

# ---------------------------------------------------------------------------
# Диалог
# ---------------------------------------------------------------------------

def _build_edit_dialog(connection, data, employees_dict, status_pay_dict, sort_service_dict, on_close=None):
    employees_options = {r[0]: r[1] for r in employees_dict}
    status_pay_options = {r[0]: r[1] for r in status_pay_dict}
    sort_service_options = {r[0]: r[1] for r in sort_service_dict}

    initial_date = control_transform.to_date(data.get('DATA_OF'))
    initial_sum = control_transform.to_decimal_str(data.get('AMOUNT'))

    with ui.dialog() as dialog, ui.card().classes('w-[600px]'):
        state = {'closed': False}
        
        if employees.employees().get_user_profile()==1:
            readonly_condition = ''
        else:
            readonly_condition = ' readonly'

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
                           if data.get('EMPLOYEE_ID') is not None else next(iter(employees_options))),
                    with_input=True,
                ).props('dense hide-bottom-space'+readonly_condition).classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('номер объекта').classes('w-32 text-caption text-grey-8')
                num_object_input = ui.input(
                    value=data.get('NUM_OBJECT') or ''
                ).props('dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Вид').classes('w-32 text-caption text-grey-8')

                def on_sort_service_change(e):
                    if e.value is None:
                        return
                    try:
                        new_value = get_relation_of_sort(connection, e.value)
                    except Exception as ex:
                        ui.notify(f'Ошибка получения суммы софинансирования: {ex}', type='negative')
                        return
                    amount_input.value = control_transform.to_decimal_str(new_value)

                sort_service_select = ui.select(
                    options=sort_service_options,
                    value=(data.get('SORT_SERVICE_ID')
                           if data.get('SORT_SERVICE_ID') is not None else next(iter(sort_service_options))),
                    with_input=True,
                    on_change=on_sort_service_change,
                ).props('dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Адрес').classes('w-32 text-caption text-grey-8')
                address_input = ui.textarea(
                    value=data.get('ADDRESS') or ''
                ).props('dense hide-bottom-space rows=3').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Число дней').classes('w-32 text-caption text-grey-8')
                numofdays_input = ui.input(
                    value=data.get('NUMOFDAYS') or 1,
                    validation={'Некорректное число': lambda v: control_transform.is_decimal(v)},
                ).props('dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Софинансирование рекламы').classes('w-32 text-caption text-grey-8')
                amount_input = ui.input(
                    value=initial_sum,
                    validation={'Некорректное число': lambda v: control_transform.is_decimal(v)},
                ).props('dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('состояние').classes('w-32 text-caption text-grey-8')
                status_pay_select = ui.select(
                    options=status_pay_options,
                    value=(data.get('STATUS_ID')
                           if data.get('STATUS_ID') is not None else next(iter(status_pay_options))),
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
                        'SORT_SERVICE_ID' :sort_service_select.value,
                        'ADDRESS'         :address_input.value,
                        'NUMOFDAYS'       :numofdays_input.value,
                        'AMOUNT'          :amount_input.value,
                        'STATUS_ID'       :status_pay_select.value,
                        'COMMENT'         :comment_input.value,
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
    if values['STATUS_ID'] is None:
        ui.notify('Не выбрано состояние', type='negative')
        return

    num_object = values.get('NUM_OBJECT')

    if num_object is None or str(num_object).strip() == '':
        ui.notify('Не заполнено поле номер объекта', type='negative')
        return

    if not num_object.isdigit():
        ui.notify('Номер объекта должен содержать только цифры', type='negative')
        return

    if len(num_object) != 10:
        ui.notify('Номер объекта должен содержать ровно 10 цифр', type='negative')
        return

    _sum = control_transform.to_decimal_or_none(values['AMOUNT'])
    if (_sum<=0):
        ui.notify('сумма должна быть больше нуля', type='negative')
        return

    if not (values['ADDRESS'] or '').strip():
        ui.notify('Не заполнен адрес', type='negative')
        return

    is_new_flag = 1 if as_new else 0
    result = None
    error_msg = None

    cur = connection.cursor()
    try:
        cur.execute(
            " SELECT RES_CODE FROM SAVE_AVITO(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                row_id,
                date_val,
                values['EMPLOYEE_ID'],
                num_object,
                values['SORT_SERVICE_ID'],
                values['ADDRESS'],
                values['NUMOFDAYS'],
                _sum,
                values['STATUS_ID'],
                values['COMMENT'] or None,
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
                error_msg = 'Процедура SAVE_AVITO не вернула результат'
            else:
                error_msg = f'Процедура SAVE_AVITO вернула код ошибки: {row_one[0]}'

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