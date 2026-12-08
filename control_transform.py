import datetime
from decimal import Decimal


def to_date(value):
    """Приводит значение из БД к datetime.date."""
    if isinstance(value, datetime.datetime):
        return value.date()
    if isinstance(value, datetime.date):
        return value
    return None

def to_decimal_str(value):
    """Decimal/число -> строка с двумя знаками (для поля ввода)."""
    if value is None:
        return ''
    if isinstance(value, Decimal):
        return f'{value:.2f}'
    try:
        return f'{Decimal(str(value)):.2f}'
    except Exception:
        return str(value)

def is_decimal(value):
    """Проверка числа (пустая строка допустима)."""
    s = str(value).replace(',', '.').strip()
    try:
        Decimal(s)
        return True
    except Exception:
        return False

def to_decimal_or_none(value):
    if value is None or str(value).strip() == '':
        return None
    s = str(value).replace(',', '.').strip()
    try:
        return Decimal(s)
    except Exception:
        return None

def parse_date(value):
    """Парсит дату из строки дд.мм.гггг."""
    if not value:
        return None
    s = str(value).strip()
    try:
        return datetime.datetime.strptime(s, '%d.%m.%Y').date()
    except ValueError:
        return None