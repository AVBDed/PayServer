from nicegui import ui
import datetime
import employees
import control_transform
from dict_utils import _load_dict

# ---------------------------------------------------------------------------
# Имена справочников — при необходимости поменяйте под вашу схему
# ---------------------------------------------------------------------------
DICT_STATUS = 'DICT_STATUS_DEAL'                # справочник (ID, FULLNAME)

def edit_insert_deal(connection, row_id, on_close=None):
    """
    Открывает диалог редактирования одной записи сделкам, объектам по её ID.
    :param connection: активное соединение с Firebird
    :param row_id: идентификатор записи (ID) в таблице deal_objects
    :param on_close: необязательный колбэк, вызывается при любом закрытии
                     диалога с результатом:
                        'cancel'  — отмена / закрытие без сохранения
                        'saved'   — сохранено (UPDATE)
                        'created' — создано (INSERT, новая запись, row_id = -1)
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

    status_dict = _load_dict(connection, DICT_STATUS, 'id', 'name', '')

    _build_edit_dialog(connection, data, status_dict, on_close)

# ---------------------------------------------------------------------------
# Чтение данных
# ---------------------------------------------------------------------------

def _load_data_by_id(connection, row_id):
    """Читает одну запись по ID."""
    cur = connection.cursor()
    try:
        # возможно далее потребуется
        if employees.employees().get_user_profile()==1:
            _imployee_id = None
        else:
            _imployee_id = employees.employees().get_autorized_user()

        if row_id==-1:
            result = {
                'ID'               : -1,
                'DATA_OF'          : datetime.datetime.now().date(),
                'COMMON_INFO'      : '',
                'DRAFT_RECORDS_ID' : None,
                'STATUS_ID'        : None,
                'COMMIS_REWARD'    : 0,
                'COMMIS_PERCENT'   : 0,
                'COMMIS_EMPLOYEE'  : 0,
                'COMMENT'          : '',
            }
        else:
            cur.execute("""
                SELECT
                    DDL.ID,
                    DDL.CREATEDATE,
                    'Эксперт:  '||EE.FULLNAME||ASCII_CHAR(13)||ASCII_CHAR(10)||
                    'Номер объекта:  '||DDR.NUM_OBJECT||ASCII_CHAR(13)||ASCII_CHAR(10)||
                    'Адрес:  '||DDR.ADDRESS||ASCII_CHAR(13)||ASCII_CHAR(10)||
                    'Тип объекта:  '||DSS.NAME||ASCII_CHAR(13)||ASCII_CHAR(10)||
                    'Сумма К.В.:  '||CAST(CAST(DDR.KV_SUM AS NUMERIC(18, 2)) AS VARCHAR(30))||ASCII_CHAR(13)||ASCII_CHAR(10)||
                    'Юрист:  '||EEL.FULLNAME||ASCII_CHAR(13)||ASCII_CHAR(10)||
                    'Тип клиента:  '||DCT.NAME||ASCII_CHAR(13)||ASCII_CHAR(10),
                    DDL.SUM_DEAL,
                    DDL.DRAFT_RECORDS_ID,
                    DDL.STATUS_ID,
                    DDL.COMMIS_REWARD,
                    DDL.COMMIS_PERCENT,
                    DDL.COMMIS_EMPLOYEE,
                    DDL.COMMIS_REWARD - DDL.COMMIS_EMPLOYEE AS COMMIS_COMPANY,
                    DDL.COMMENT
                FROM DEAL_OBJECTS DDL
                                    LEFT JOIN DRAFT_RECORDS DDR ON DDR.ID=DDL.DRAFT_RECORDS_ID
                                    LEFT JOIN EMPLOYEES EE ON EE.ID=DDR.EMPLOYEE_ID
                                    LEFT JOIN DICT_STATUS_DEAL DSD ON DSD.ID=DDL.STATUS_ID
                                    LEFT JOIN EMPLOYEES EEL ON EEL.ID=DDR.LAWYER_ID
                                    LEFT JOIN DICT_CLIENT_TYPE DCT ON DCT.ID=DDR.CLIENT_TYPE_ID
                                    LEFT JOIN DICT_SORTSERVICE DSS ON DSS.ID=DDR.OBJECT_TYPE_ID
                WHERE
                    DDL.ID=?
            """, [row_id])
            record = cur.fetchone()
            if record is None:
                result = None
            else:
                result = {
                    'ID'               : record[0],
                    'DATA_OF'          : record[1],
                    'COMMON_INFO'      : record[2],
                    'SUM_DEAL'         : record[3],
                    'DRAFT_RECORDS_ID' : record[4],
                    'STATUS_ID'        : record[5],
                    'COMMIS_REWARD'    : record[6],
                    'COMMIS_PERCENT'   : record[7],
                    'COMMIS_EMPLOYEE'  : record[8],
                    'COMMIS_COMPANY'   : record[9],
                    'COMMENT'          : record[10],
                }

    finally:
        cur.close()

    return result

# ---------------------------------------------------------------------------
# Диалог
# ---------------------------------------------------------------------------

def _build_edit_dialog(connection, data, status_dict, on_close=None):
    status_options = {r[0]: r[1] for r in status_dict}

    initial_date = control_transform.to_date(data.get('DATA_OF'))
    initial_sum_deal        = control_transform.to_decimal_str(data.get('SUM_DEAL'))
    initial_commis_reward   = control_transform.to_decimal_str(data.get('COMMIS_REWARD'))
    initial_commis_percent  = control_transform.to_decimal_str(data.get('COMMIS_PERCENT'))
    initial_commis_employee = control_transform.to_decimal_str(data.get('COMMIS_EMPLOYEE'))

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

        # новая запись — только если ID == -1 (флаг «Сохранить как новый» убран)
        is_new_record = (data['ID'] == -1)

        title = ui.label(
            'Создание новой записи' if is_new_record
            else f'Редактирование информации о записи (ID: {data["ID"]})'
        ).classes('text-h6 q-mb-md')

        with ui.column().classes('w-full q-gutter-xs'):   # >>> ИЗМЕНЕНО!!!: q-gutter-sm → q-gutter-xs
            with ui.row().classes('w-full items-center'):
                ui.label('Общая информация').classes('w-32 text-caption text-grey-8')
                ui.textarea(
                    value=data.get('COMMON_INFO') or ''
                ).props('dense hide-bottom-space rows=7 readonly').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Дата').classes('w-32 text-caption text-grey-8')
                date_input = ui.input(
                    value=initial_date.strftime('%d.%m.%Y') if initial_date else ''
                ).props('mask="##.##.####" dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Сумма').classes('w-32 text-caption text-grey-8')
                sum_deal_input = ui.input(
                    value=initial_sum_deal,
                    validation={'Некорректное число': lambda v: control_transform.is_decimal(v)},
                ).props('dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Статус сделки').classes('w-32 text-caption text-grey-8')
                status_select = ui.select(
                    options=status_options,
                    value=(data.get('STATUS_ID')
                           if data.get('STATUS_ID') is not None else next(iter(status_options))),
                    with_input=True,
                ).props('dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('К.В.').classes('w-32 text-caption text-grey-8')
                commis_reward_input = ui.input(
                    value=initial_commis_reward,
                    validation={'Некорректное число': lambda v: control_transform.is_decimal(v)},
                ).props('dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('% К.В. эксперта').classes('w-32 text-caption text-grey-8')
                commis_percent_input = ui.input(
                    value=initial_commis_percent,
                    validation={'Некорректное число': lambda v: control_transform.is_decimal(v)},
                ).props('dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Сумма К.В. эксперта').classes('w-32 text-caption text-grey-8')
                commis_employee_input = ui.input(
                    value=initial_commis_employee,
                    validation={'Некорректное число': lambda v: control_transform.is_decimal(v)},
                ).props('dense hide-bottom-space').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Комментарий').classes('w-32 text-caption text-grey-8')
                comment_input = ui.textarea(
                    value=data.get('COMMENT') or ''
                ).props('dense hide-bottom-space rows=3').classes('flex-1')

        with ui.row().classes('w-full justify-end q-mt-md'):
            ui.button('Отмена', on_click=lambda: _finish('cancel')).props('flat')

            def save():
                _save_data(
                    connection, data['ID'],
                    {
                        'DATA_OF'          : date_input.value,
                        'SUM_DEAL'         : sum_deal_input.value,
                        'STATUS_ID'        : status_select.value,
                        'DRAFT_RECORDS_ID' : data.get('DRAFT_RECORDS_ID'),
                        'COMMIS_REWARD'    : commis_reward_input.value,
                        'COMMIS_PERCENT'   : commis_percent_input.value,
                        'COMMIS_EMPLOYEE'  : commis_employee_input.value,
                        'COMMENT'          : comment_input.value,
                    },
                    as_new=is_new_record,
                    finish=_finish,
                )

            save_btn = ui.button(
                'Создать' if is_new_record else 'Сохранить',
                color='primary', on_click=save,
            )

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

    if values['STATUS_ID'] is None:
        ui.notify('Не выбрано состояние объекта/сделки', type='negative')
        return

    _sum_deal = control_transform.to_decimal_or_none(values['SUM_DEAL'])
    if (_sum_deal<=0):
        ui.notify('сумма сделки должна быть больше нуля', type='negative')
        return

    _sum_commis_reward = control_transform.to_decimal_or_none(values['COMMIS_REWARD'])
    if (_sum_commis_reward<=0):
        ui.notify('сумма должна быть больше нуля', type='negative')
        return

    _sum_commis_percent = control_transform.to_decimal_or_none(values['COMMIS_PERCENT'])
    if (_sum_commis_percent<=0):
        ui.notify('сумма должна быть больше нуля', type='negative')
        return

    _sum_employee = control_transform.to_decimal_or_none(values['COMMIS_EMPLOYEE'])
    if (_sum_employee<=0):
        ui.notify('сумма должна быть больше нуля', type='negative')
        return

    is_new_flag = 1 if as_new else 0
    result = None
    error_msg = None

    cur = connection.cursor()
    try:
        cur.execute(
            " SELECT RES_CODE FROM SAVE_DEAL_OBJECTS(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                row_id,
                date_val,
                _sum_deal,
                values['DRAFT_RECORDS_ID'],
                values['STATUS_ID'],
                _sum_commis_reward,
                _sum_commis_percent,
                _sum_employee,
                values['COMMENT'],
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