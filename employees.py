import forconnect
import bcrypt
from nicegui import ui

id_pos = 0
pswd_pos = 1
fullname_pos = 2

class employees:

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if not self._initialized:
            self._imployeelist = None
            self.autorized_user = None
            self.user_profile = None

        self._initialized = True

    def LoadEmployees(self):
        conn = forconnect.FirebirdConnection().get()
        cur = conn.cursor()
        try:
            cur.execute("SELECT id, pswd, fullname FROM employees where status_id=1 order by fullname")

            self._imployeelist = cur.fetchall()
        finally:
            cur.close()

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

    def set_autorized_user(self, user_id):
        self.autorized_user = user_id

    def get_autorized_user(self) -> int:
        return self.autorized_user

    def get_user_profile(self) -> int:
        if self.user_profile is None:

            conn = forconnect.FirebirdConnection().get()
            cur = conn.cursor()
            try:
                cur.execute("SELECT coalesce(profile_id, -1) FROM employees where id=?", [self.autorized_user])

                res = cur.fetchone()
                self.user_profile = res[0] if res is not None else -1
            finally:
                cur.close()

        return self.user_profile

    def save_pwds_autorized_user(self, new_pwsd):
        if self.autorized_user!=None:
            conn = forconnect.FirebirdConnection().get()
            cur = conn.cursor()
            cur.execute('UPDATE EMPLOYEES SET PSWD=? WHERE id=?', [self.hash_password(new_pwsd), self.autorized_user])
            conn.commit()
            cur.close()

    def getimployeelist(self):
        if self._imployeelist == None:
            self.LoadEmployees()

        return self._imployeelist
    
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
        cur.execute("SELECT * FROM SET_LAST_CONNECT(?, ?)", [id, client_id])
        r = cur.fetchall()
        cur.close()
        _con_pay_server.commit()

    def SetLastDisconnectDate(self, id, client_id):
        _con_pay_server = forconnect.FirebirdConnection().get()
        cur = _con_pay_server.cursor()
        cur.execute("SELECT * FROM SET_LAST_DISCONNECT(?, ?)", [id, client_id])
        r = cur.fetchall()
        cur.close()
        _con_pay_server.commit()
