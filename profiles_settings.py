# возможность редактирования данных и видимость данных
# Бит-0  - возможность редактирования данных
# Бит-1  - видимость данных всех пользователей

# Администратор
_visible_pages_admin = {
                'RATES'    :True,
                'BALANCE'  :True,
                'AVITO'    :True,
                'PHOTO'    :True,
                'BANNER'   :True,
                'DEPOSIT'  :True,
                'DEALS'    :True,
                'USERS'    :True,
            }

_edit_visible_data_admin = {
                'RATES'    :3,
                'BALANCE'  :3,
                'AVITO'    :3,
                'PHOTO'    :3,
                'BANNER'   :3,
                'DEPOSIT'  :3,
                'DEALS'    :3,
                'USERS'    :3,
            }

# Эксперт
_visible_pages_expert = {
                'RATES'    :True,
                'BALANCE'  :True,
                'AVITO'    :True,
                'PHOTO'    :True,
                'BANNER'   :True,
                'DEPOSIT'  :True,
                'DEALS'    :True,
                'USERS'    :False,
            }

_edit_visible_data_expert = {
                'RATES'    :2,
                'BALANCE'  :2,
                'AVITO'    :1,
                'PHOTO'    :1,
                'BANNER'   :1,
                'DEPOSIT'  :1,
                'DEALS'    :1,
                'USERS'    :0,
            }

# Юрист
_visible_pages_lawyer = {
                'RATES'    :True,
                'BALANCE'  :True,
                'AVITO'    :False,
                'PHOTO'    :False,
                'BANNER'   :False,
                'DEPOSIT'  :True,
                'DEALS'    :True,
                'USERS'    :False,
            }

_edit_visible_data_lawyer = {
                'RATES'    :2,
                'BALANCE'  :2,
                'AVITO'    :0,
                'PHOTO'    :0,
                'BANNER'   :0,
                'DEPOSIT'  :1,
                'DEALS'    :1,
                'USERS'    :0,
            }

# роли пользователя по профилю (DICT_PROFILES: 1-Администратор, 2-Пользователь/Эксперт, 3-Юрист)
_profile_roles = {
    1: ('admin',),
    2: ('expert',),
    3: ('lawyer',),
}


def roles_for_profile(profile_id) -> list:
    """Роли пользователя по его профилю (используются в UserRights)."""
    return list(_profile_roles.get(profile_id, ()))


def bit_is_set(n: int, i: int) -> bool:
    if n is None:
        return False
    return (n >> i) & 1 != 0

def can_visible(value :str, profile_id :int):
    result = False

    match profile_id:
        case 1:
            pages = _visible_pages_admin
        case 2:
            pages = _visible_pages_expert
        case 3:
            pages = _visible_pages_lawyer
        case _:
            pages = {}
            result = False
            return result

    try:
        result = pages.get(value)

    except Exception as ex:
        print(f'Ошибка : {ex}')

    return result

def can_edit(value :str, profile_id :int):
    result = False

    match profile_id:
        case 1:
            param_list = _edit_visible_data_admin
        case 2:
            param_list = _edit_visible_data_expert
        case 3:
            param_list = _edit_visible_data_lawyer
        case _:
            param_list = {}
            result = False
            return result

    try:
        result = bit_is_set(param_list.get(value), 0)

    except Exception as ex:
        print(f'Ошибка : {ex}')

    return result

def view_all(value :str, profile_id :int):
    result = False

    match profile_id:
        case 1:
            param_list = _edit_visible_data_admin
        case 2:
            param_list = _edit_visible_data_expert
        case 3:
            param_list = _edit_visible_data_lawyer
        case _:
            param_list = {}
            result = False
            return result

    try:
        # Бит-1 - видимость данных всех пользователей (см. шапку файла)
        result = bit_is_set(param_list.get(value), 1)

    except Exception as ex:
        print(f'Ошибка : {ex}')

    return result
