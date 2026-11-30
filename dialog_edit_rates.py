from nicegui import ui
import datetime
from decimal import Decimal


# ---------------------------------------------------------------------------
# Имена справочников — при необходимости поменяйте под вашу схему
# ---------------------------------------------------------------------------
DICT_RATES_TABLE = 'DICT_RATES'        # справочник RATES_ID  (ID, NAME)
DICT_RATE_SORT_TABLE = 'DICT_RATE_SORT'     # справочник RATES_SORT_ID (ID, NAME)


def edit_insert_rate(connection, row_id, on_close=None):
    """
    Открывает диалог редактирования одной записи тарифа по её ID.
    :param connection: активное соединение с Firebird
    :param row_id: идентификатор записи (ID) в таблице RATES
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

    data = _load_rate_by_id(connection, row_id)
    if data is None:
        ui.notify(f'Запись с ID {row_id} не найдена', type='negative')
        return

    rates_dict = _load_dict(connection, DICT_RATES_TABLE)
    rate_sort_dict = _load_dict(connection, DICT_RATE_SORT_TABLE)

    _build_edit_dialog(connection, data, rates_dict, rate_sort_dict, on_close)


# ---------------------------------------------------------------------------
# Чтение данных
# ---------------------------------------------------------------------------

def _load_rate_by_id(connection, row_id):
    """Читает одну запись по ID."""
    cur = connection.cursor()
    try:
        cur.execute("""
            SELECT ID, CREATEDATE, RATES_ID, RATES_SORT_ID, AMOUNT, COMMENT
            FROM RATES
            WHERE ID = ?
        """, [row_id])
        record = cur.fetchone()
        if record is None:
            return None
        return {
            'ID'            : record[0],
            'DATA_OF'       : record[1],
            'RATES_ID'      : record[2],
            'RATES_SORT_ID' : record[3],
            'RATE_SUM'      : record[4],
            'COMMENT'       : record[5],
        }
    finally:
        cur.close()


def _load_dict(connection, table_name):
    """Загружает справочник (ID, NAME) -> список кортежей."""
    cur = connection.cursor()
    try:
        cur.execute(f"SELECT ID, NAME FROM {table_name} ORDER BY NAME")
        return [(r[0], r[1]) for r in cur.fetchall()]
    finally:
        cur.close()

def _to_date(value):
    """Приводит значение из БД к datetime.date."""
    if isinstance(value, datetime.datetime):
        return value.date()
    if isinstance(value, datetime.date):
        return value
    return None

def _to_decimal_str(value):
    """Decimal/число -> строка с двумя знаками (для поля ввода)."""
    if value is None:
        return ''
    if isinstance(value, Decimal):
        return f'{value:.2f}'
    try:
        return f'{Decimal(str(value)):.2f}'
    except Exception:
        return str(value)

def _is_decimal(value):
    """Проверка числа (пустая строка допустима)."""
    if value is None or str(value).strip() == '':
        return True
    s = str(value).replace(',', '.').strip()
    try:
        Decimal(s)
        return True
    except Exception:
        return False

def _to_decimal_or_none(value):
    if value is None or str(value).strip() == '':
        return None
    s = str(value).replace(',', '.').strip()
    try:
        return Decimal(s)
    except Exception:
        return None

def _parse_date(value):
    """Парсит дату из строки дд.мм.гггг."""
    if not value:
        return None
    s = str(value).strip()
    try:
        return datetime.datetime.strptime(s, '%d.%m.%Y').date()
    except ValueError:
        return None

# ---------------------------------------------------------------------------
# Диалог
# ---------------------------------------------------------------------------

def _build_edit_dialog(connection, data, rates_dict, rate_sort_dict, on_close=None):
    rates_options = {r[0]: r[1] for r in rates_dict}
    rate_sort_options = {r[0]: r[1] for r in rate_sort_dict}

    initial_date = _to_date(data.get('DATA_OF'))
    initial_rate_sum = _to_decimal_str(data.get('RATE_SUM'))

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

        title = ui.label(f'Редактирование тарифа (ID: {data["ID"]})') \
            .classes('text-h6 q-mb-md')

        with ui.column().classes('w-full q-gutter-sm'):
            with ui.row().classes('w-full items-center'):
                ui.label('Дата').classes('w-32 text-caption text-grey-8')
                date_input = ui.input(
                    value=initial_date.strftime('%d.%m.%Y') if initial_date else ''
                ).props('mask="##.##.####"').classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Тариф (RATES)').classes('w-32 text-caption text-grey-8')
                rates_select = ui.select(
                    options=rates_options,
                    value=data.get('RATES_ID'),
                    with_input=True,
                ).classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Наименование').classes('w-32 text-caption text-grey-8')
                rates_sort_select = ui.select(
                    options=rate_sort_options,
                    value=data.get('RATES_SORT_ID'),
                    with_input=True,
                ).classes('flex-1')

            with ui.row().classes('w-full items-center'):
                ui.label('Сумма').classes('w-32 text-caption text-grey-8')
                rate_sum_input = ui.input(
                    value=initial_rate_sum,
                    validation={'Некорректное число': lambda v: _is_decimal(v)},
                ).classes('flex-1')

            with ui.row().classes('w-full items-start'):
                ui.label('Комментарий').classes('w-32 text-caption text-grey-8 q-pt-sm')
                comment_input = ui.textarea(
                    value=data.get('COMMENT') or ''
                ).classes('flex-1')

        save_as_new = ui.checkbox('Сохранить как новый', value=False).classes('q-mt-sm')

        def on_mode_changed(e):
            is_new = bool(e.value) if hasattr(e, 'value') else bool(save_as_new.value)
            title.text = (f'Создание новой записи (на основе ID: {data["ID"]})'
                          if is_new else f'Редактирование тарифа (ID: {data["ID"]})')
            save_btn.text = 'Создать' if is_new else 'Сохранить'

        # кнопки создаём ДО on_mode_changed, чтобы save_btn был доступен
        with ui.row().classes('w-full justify-end q-mt-md'):
            ui.button('Отмена', on_click=lambda: _finish('cancel')).props('flat')

            def save():
                _save_rate(
                    connection, data['ID'],
                    {
                        'DATA_OF':       date_input.value,
                        'RATES_ID':      rates_select.value,
                        'RATES_SORT_ID': rates_sort_select.value,
                        'RATE_SUM':      rate_sum_input.value,
                        'COMMENT':       comment_input.value,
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

def _save_rate(connection, row_id, values, as_new=False, finish=None):
    """
    finish(result): result = 'saved' | 'created'.
    При ошибке finish НЕ вызывается — диалог остаётся открытым.
    """
    date_val = _parse_date(values['DATA_OF'])
    if date_val is None:
        ui.notify('Некорректная дата (ожидается дд.мм.гггг)', type='negative')
        return

    rate_sum = _to_decimal_or_none(values['RATE_SUM'])

    if values['RATES_ID'] is None:
        ui.notify('Не выбран тариф (RATES)', type='negative')
        return
    if values['RATES_SORT_ID'] is None:
        ui.notify('Не выбрано наименование', type='negative')
        return

    is_new_flag = 1 if as_new else 0
    result = None
    error_msg = None

    cur = connection.cursor()
    try:
        cur.execute(
            "SELECT RES_CODE FROM SAVE_RATE(?, ?, ?, ?, ?, ?, ?)",
            [
                row_id,
                date_val,
                values['RATES_ID'],
                values['RATES_SORT_ID'],
                rate_sum,
                values['COMMENT'] or None,
                is_new_flag,
            ],
        )
        row_one = cur.fetchone()

        if row_one is not None and row_one[0] == 0:
            connection.commit()
            result = 'created' if as_new else 'saved'
        else:
            error_msg = (
                f'Тариф с датой - {date_val.strftime("%d.%m.%Y")}, '
                f'видом тарифа - {values["RATES_ID"]}, '
                f'наименованием - {values["RATES_SORT_ID"]} уже существует'
            )
    except Exception as e:
        try:
            connection.rollback()
        except Exception:
            pass
        error_msg = f'Ошибка сохранения: {e}'
    finally:
        cur.close()          # <-- курсор закрыт ДО finish, иначе refresh упадёт

    if result is not None:
        ui.notify('Создана новая запись' if result == 'created' else 'Изменения сохранены',
                  type='positive')
        if finish is not None:
            finish(result)
    else:
        ui.notify(error_msg, type='negative')
