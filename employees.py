import logging
import threading
import time

import bcrypt

import browser_storage
import forconnect
import session_state

log = logging.getLogger('payserver')

id_pos = 0
pswd_pos = 1
fullname_pos = 2

# справочник сотрудников одинаков для всех, поэтому кэшируем его на процесс
_list_ttl = 60.0
_list_lock = threading.Lock()
_list_cache = None
_list_loaded_at = 0.0


def _write_auth_user(user_id) -> None:
    """Запомнить/забыть вход в локальных настройках на компьютере пользователя."""
    browser_storage.save(**{browser_storage.AUTHORIZED_USER: user_id})


class _Employees:
    """Данные сотрудников в рамках ОДНОГО сеанса.

    У каждого пользователя свой экземпляр (см. employees()), поэтому
    авторизация одного не влияет на другого.
    """

    def __init__(self):
        self.autorized_user = None
        self.user_profile = None

    def LoadEmployees(self):
        global _list_cache, _list_loaded_at

        conn = forconnect.FirebirdConnection().get()
        cur = conn.cursor()
        try:
            cur.execute("SELECT id, pswd, fullname FROM employees where status_id=1 order by fullname")
            rows = cur.fetchall()
        finally:
            cur.close()

        with _list_lock:
            _list_cache = rows
            _list_loaded_at = time.monotonic()

        return rows

    def hash_password(self, plain_password: str) -> str:
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(plain_password.encode('utf-8'), salt)
        return hashed.decode('utf-8')

    def verify_password(self, plain_password: str, stored_hash: str) -> bool:
        if not stored_hash:
            b = False
        else:
            b = bcrypt.checkpw(plain_password.encode('utf-8'), stored_hash.encode('utf-8'))
        return b

    def set_autorized_user(self, user_id, persist: bool = True):
        """Запомнить вошедшего сотрудника в сеансе.

        persist=False — не писать в настройки на компьютере пользователя
        (используется при восстановлении уже сохранённого входа).
        """
        self.autorized_user = user_id
        self.user_profile = None      # профиль относился к прежнему пользователю
        if persist:
            _write_auth_user(user_id)

    def get_autorized_user(self):
        return self.autorized_user

    def logout(self):
        """Забыть авторизацию: следующий вход должен быть снова с паролем."""
        user_id = self.autorized_user
        self.autorized_user = None
        self.user_profile = None

        # дата выхода в БД — только если в этом сеансе кто-то был авторизован
        if user_id is not None:
            try:
                self.SetLastDisconnectDate(user_id, session_state.client_ip())
            except Exception as ex:
                log.warning(f'Не удалось записать дату выхода сотрудника {user_id}: {ex}')

        _write_auth_user(None)

    def get_user_profile(self) -> int:
        user_id = self.get_autorized_user()
        if user_id is None:
            return -1

        if self.user_profile is None:
            conn = forconnect.FirebirdConnection().get()
            cur = conn.cursor()
            try:
                cur.execute("SELECT coalesce(profile_id, -1) FROM employees where id=?", [user_id])

                res = cur.fetchone()
                self.user_profile = res[0] if res is not None else -1
            finally:
                cur.close()

        return self.user_profile

    def save_pwds_autorized_user(self, new_pwsd):
        user_id = self.get_autorized_user()
        if user_id is not None:
            conn = forconnect.FirebirdConnection().get()
            cur = conn.cursor()
            try:
                cur.execute('UPDATE EMPLOYEES SET PSWD=? WHERE id=?', [self.hash_password(new_pwsd), user_id])
                conn.commit()
            finally:
                cur.close()

    def getimployeelist(self):
        with _list_lock:
            fresh = _list_cache is not None and (time.monotonic() - _list_loaded_at) < _list_ttl
            rows = _list_cache

        if fresh:
            return rows

        return self.LoadEmployees()

    def GetIdEmployees(self, id):
        _con_pay_server = forconnect.FirebirdConnection().get()

        with _con_pay_server as con:
            cur = _con_pay_server.cursor()
            cur.execute("SELECT id, pswd, fullname FROM employees where id=?", [id])
            res = cur.fetchall()
            cur.close()
            con.commit()

        return res

    def GetValEmployees(self, name):
        _con_pay_server = forconnect.FirebirdConnection().get()

        with _con_pay_server as con:
            cur = _con_pay_server.cursor()
            cur.execute("SELECT FIRST 1 id, pswd, fullname FROM employees where fullname=?", [name])
            res = cur.fetchall()
            cur.close()
            con.commit()

        return res

    def SetLastConnectDate(self, id, client_id):
        _con_pay_server = forconnect.FirebirdConnection().get()
        cur = _con_pay_server.cursor()
        try:
            cur.execute("SELECT * FROM SET_LAST_CONNECT(?, ?)", [id, client_id])
            cur.fetchall()
        finally:
            cur.close()
        _con_pay_server.commit()

    def SetLastDisconnectDate(self, id, client_id):
        _con_pay_server = forconnect.FirebirdConnection().get()
        cur = _con_pay_server.cursor()
        try:
            cur.execute("SELECT * FROM SET_LAST_DISCONNECT(?, ?)", [id, client_id])
            cur.fetchall()
        finally:
            cur.close()
        _con_pay_server.commit()


def employees() -> _Employees:
    """Сотрудник текущего сеанса: у каждого пользователя свой экземпляр."""
    return session_state.get('employees', _Employees)


def logout():
    """Выход из программы: сбрасывает авторизацию и права текущего сеанса."""
    employees().logout()
    forconnect.UserRights.clear()
