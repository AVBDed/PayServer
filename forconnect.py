from firebird.driver import connect
import threading

import session_state

pswd = "54321"
fb_user = "sysdba"
con_str = "localhost/3050:D:/DB_Firebird/pay_server.gdb"

# ключ, под которым соединение лежит в хранилище сеанса (client.storage)
CONN_KEY = 'firebird_connection'


class FirebirdConnection:
    """Соединение с БД.

    У каждого пользователя (сеанса NiceGUI) своё соединение, поэтому
    транзакции одновременно работающих пользователей не перемешиваются.
    """

    _instance = None
    _create_lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def _connect(self):
        with self._create_lock:
            conn = connect(con_str, user=fb_user, password=pswd, charset='UTF8')
            conn.info.autocommit = False
        return conn

    def get(self):
        """Соединение текущего сеанса (потерянное соединение пересоздаётся)."""
        return session_state.get(CONN_KEY, self._connect, is_valid=self._is_alive)

    def _is_alive(self, conn) -> bool:
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT 1 FROM RDB$DATABASE")
                cur.fetchall()
            if conn.main_transaction.is_active():
                # проверка не должна оставлять транзакцию открытой
                conn.rollback()
            return True
        except Exception:
            return False


def close_session_connection() -> None:
    """Закрывает соединение текущего сеанса (вызывается при отключении клиента)."""
    conn = session_state.pop(CONN_KEY, None)
    if conn is None:
        return

    try:
        if conn.main_transaction.is_active():
            conn.rollback()
    except Exception:
        pass

    try:
        conn.close()
    except Exception:
        pass


class UserRights:
    """Права пользователя текущего сеанса: owner / profile_id / roles.

    Хранятся в хранилище сеанса (client.storage), поэтому у каждого
    подключения свои: вход второго пользователя не меняет права первого.
    """

    _KEY = 'user_rights'

    @classmethod
    def _empty(cls) -> dict:
        return {'user_id': None, 'owner': None, 'profile_id': None, 'roles': []}

    @classmethod
    def set(cls, user_id, owner=None, roles=None, profile_id=None) -> dict:
        """Запомнить права вошедшего пользователя в текущем сеансе."""
        rights = {
            'user_id': user_id,
            'owner': owner if owner is not None else user_id,
            'profile_id': profile_id,
            'roles': list(roles) if roles else [],
        }
        session_state.put(cls._KEY, rights)
        return rights

    @classmethod
    def get(cls) -> dict:
        """Права текущего сеанса (пустые, если никто не вошёл)."""
        return session_state.get(cls._KEY, cls._empty)

    @classmethod
    def clear(cls) -> None:
        """Сбросить права текущего сеанса (выход из программы)."""
        session_state.pop(cls._KEY, None)

    @classmethod
    def user_id(cls):
        return cls.get()['user_id']

    @classmethod
    def owner(cls):
        return cls.get()['owner']

    @classmethod
    def profile_id(cls):
        return cls.get()['profile_id']

    @classmethod
    def roles(cls) -> list:
        return list(cls.get()['roles'])

    @classmethod
    def has_role(cls, role: str) -> bool:
        return role in cls.get()['roles']
