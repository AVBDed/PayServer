from nicegui import ui
import datetime
import employees
import control_transform
from dict_utils import _load_dict

# ---------------------------------------------------------------------------
# Имена справочников — при необходимости поменяйте под вашу схему
# ---------------------------------------------------------------------------
DICT_OFFICE =          'DICT_OFFICE'          # справочник (ID, NAME)
DICT_STATUS_EMPLOYEE = 'DICT_STATUS_EMPLOYEE' # справочник (ID, NAME)
DICT_PROFILE =         'DICT_PROFILES'        # справочник (ID, NAME)

def edit_insert_employee(connection, row_id, on_close=None):
    """
    Открывает диалог редактирования одной записи пользователю по ID.
    :param connection: активное соединение с Firebird
    :param row_id: идентификатор записи (ID) в таблице employees
    :param on_close: необязательный колбэк, вызывается при любом закрытии
                     диалога с результатом:
                        'cancel'  — отмена / закрытие без сохранения
                        'saved'   — сохранено (UPDATE)
                        'created' — создано (INSERT новой записи, передан ID = -1)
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

    office_dict =          _load_dict(connection, DICT_OFFICE,          'id', 'name', '')
    status_employee_dict = _load_dict(connection, DICT_STATUS_EMPLOYEE, 'id', 'name', '')
    profiles_dict =        _load_dict(connection, DICT_PROFILE,        'id', 'name', '')

    _build_edit_dialog(connection, data, office_dict, status_employee_dict, profiles_dict, on_close)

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
                'FULLNAME'       : '',
                'OFFICE_ID'      : None,
                'STATUS_ID'      : None,
                'PERCENT_PAY'    : 50,
                'PROFILE_ID'     : None,
            }
        else:
            cur.execute("""
                SELECT ID, CREATEDATE, FULLNAME, OFFICE_ID, STATUS_ID, PERCENT_PAY, PROFILE_ID
                    FROM EMPLOYEES
                    WHERE ID = ?
            """, [row_id])
            record = cur.fetchone()
            if record is None:
                result = None
            else:
                result = {
                    'ID'             : record[0],
                    'DATA_OF'        : record[1],
                    'FULLNAME'       : record[2],
                    'OFFICE_ID'      : record[3],
                    'STATUS_ID'      : record[4],
                    'PERCENT_PAY'    : record[5],
                    'PROFILE_ID'     : record[6],
                }

    finally:
        cur.close()

    return result

# ---------------------------------------------------------------------------
# Диалог
# ---------------------------------------------------------------------------

def _build_edit_dialog(connection, data, office_dict, status_employee_dict, profiles_dict, on_close=None):

    office_options = {r[0]: r[1] for r in office_dict}
    status_employee_options = {r[0]: r[1] for r in status_employee_dict}
    profiles_options = {r[0]: r[1] for r in profiles_dict}

    initial_date = control_transform.to_date(data.get('DATA_OF'))
    initial_percent = control_transform.to_decimal_str(data.get('PERCENT_PAY'))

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

        is_new = data['ID'] == -1      # новая запись: в диалог передан ID = -1 («Добавить»)

        ui.label('Создание новой записи' if is_new
                 else f'Редактирование информации о записи (ID: {data["ID"]})') \
            .classes('text-h6 q-mb-md')

        with ui.column().classes('w-full q-gutter-xs'):
            with ui.row().classes('w-full items-center'):
                ui.label('Дата').classes('w-32 text-caption text-grey-8')
                date_input = ui.input(
                    value=initial_date.strftime('%d.%m.%Y') if initial_date else ''
                ).props('mask="##.##.####" dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Ф.И.О.').classes('w-32 text-caption text-grey-8')
                fullname_input = ui.input(
                    value=data.get('FULLNAME') or ''
                ).props('dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Офис').classes('w-32 text-caption text-grey-8')
                office_select = ui.select(
                    options=office_options,
                    value=(data.get('OFFICE_ID')
                           if data.get('OFFICE_ID') is not None else next(iter(office_options))),
                    with_input=True,
                ).props('dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Статус').classes('w-32 text-caption text-grey-8')
                status_employee_select = ui.select(
                    options=status_employee_options,
                    value=(data.get('STATUS_ID')
                           if data.get('STATUS_ID') is not None else next(iter(status_employee_options))),
                    with_input=True,
                ).props('dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('% К.В.').classes('w-32 text-caption text-grey-8')
                percent_pay_input = ui.input(
                    value=initial_percent,
                    validation={'Некорректное число': lambda v: control_transform.is_decimal(v)},
                ).props('dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('состояние').classes('w-32 text-caption text-grey-8')
                profiles_select = ui.select(
                    options=profiles_options,
                    value=(data.get('PROFILE_ID')
                           if data.get('PROFILE_ID') is not None else next(iter(profiles_options))),
                    with_input=True,
                ).props('dense hide-bottom-space').classes('flex-1')

        with ui.row().classes('w-full justify-end q-mt-md'):
            ui.button('Отмена', on_click=lambda: _finish('cancel')).props('flat')

            def save():
                _save_data(
                    connection, data['ID'],
                    {
                        'DATA_OF'        : date_input.value,
                        'FULLNAME'       : fullname_input.value,
                        'OFFICE_ID'      : office_select.value,
                        'STATUS_ID'      : status_employee_select.value,
                        'PERCENT_PAY'    : percent_pay_input.value,
                        'PROFILE_ID'     : profiles_select.value,
                    },
                    finish=_finish,
                )

            ui.button('Создать' if is_new else 'Сохранить', color='primary', on_click=save)

    dialog.open()

# ---------------------------------------------------------------------------
# Сохранение
# ---------------------------------------------------------------------------

def _save_data(connection, row_id, values, finish=None):
    """
    finish(result): result = 'saved' | 'created'.
    При ошибке finish НЕ вызывается — диалог остаётся открытым.
    """
    date_val = control_transform.parse_date(values['DATA_OF'])
    if date_val is None:
        ui.notify('Некорректная дата (ожидается дд.мм.гггг)', type='negative')
        return

    if values['OFFICE_ID'] is None:
        ui.notify('Не указан офис', type='negative')
        return

    if values['STATUS_ID'] is None:
        ui.notify('Не выбрано состояние', type='negative')
        return

    if values['PROFILE_ID'] is None:
        ui.notify('Не указан тип профайла', type='negative')
        return

    _percent_pay = control_transform.to_decimal_or_none(values['PERCENT_PAY'])
    _profile = control_transform.to_decimal_or_none(values['PROFILE_ID'])
    if _percent_pay <= 0 and _profile in (1, 2):
        ui.notify('сумма должна быть больше нуля', type='negative')
        return

    if not (values['FULLNAME'] or '').strip():
        ui.notify('Не заполнено Ф.И.О.', type='negative')
        return

    # новая запись создаётся, когда в диалог передан ID = -1 («Добавить»)
    is_new_flag = 1 if row_id == -1 else 0
    result = None
    error_msg = None

    cur = connection.cursor()
    try:
        cur.execute(
            " SELECT RES_CODE FROM SAVE_EMPLOYEE(?, ?, ?, ?, ?, ?, ?, ?)",
            [
                row_id,
                date_val,
                values['FULLNAME'],
                values['OFFICE_ID'],
                values['STATUS_ID'],
                _percent_pay,
                values['PROFILE_ID'],
                is_new_flag,
            ],
        )

        row_one = cur.fetchone()

        if row_one is not None and row_one[0] == 0:
            connection.commit()
            result = 'created' if is_new_flag else 'saved'
        else:
            try:
                connection.rollback()
            except Exception: pass
            if row_one is None:
                error_msg = 'Процедура SAVE_EMPLOYEE не вернула результат'
            else:
                error_msg = f'Процедура SAVE_EMPLOYEE вернула код ошибки: {row_one[0]}'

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