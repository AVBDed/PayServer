import forconnect
import bcrypt
from nicegui import ui

id_pos = 0
pswd_pos = 1
fullname_pos = 2

class employees:

    def __init__(self):
        self._imployeelist = None

    def LoadEmployees(self):
        _con_pay_server = forconnect.FirebirdConnection().get()

        with _con_pay_server as con:
            cur = _con_pay_server.cursor()
            cur.execute("SELECT id, pswd, fullname FROM employees where status_id=1 order by fullname")

            self._imployeelist = cur.fetchall()

    def getimployeelist(self):
        if self._imployeelist == None:
            self.LoadEmployees()

        return self._imployeelist
    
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

    def GetIdEmployees(self, id):
        _con_pay_server = forconnect.FirebirdConnection().get()

        with _con_pay_server as con:
            cur = _con_pay_server.cursor()
            cur.execute("SELECT id, pswd, fullname FROM employees where id=?", [id])

        return cur.fetchall()

    def GetValEmployees(self, name):        
        _con_pay_server = forconnect.FirebirdConnection().get()

        with _con_pay_server as con:
            cur = _con_pay_server.cursor()
            cur.execute("SELECT FIRST 1 id, pswd, fullname FROM employees where fullname=?", [name])

        return cur.fetchall()

    def SetLastConnectDate(self, id, client_id):
        _con_pay_server = forconnect.FirebirdConnection().get()
        cur = _con_pay_server.cursor()
        cur.execute("SELECT * FROM SET_LAST_CONNECT(?, ?)", [id, client_id])
        r = cur.fetchall()
        _con_pay_server.commit()
        cur.close()

    def SetLastDisconnectDate(self, id, client_id):
        _con_pay_server = forconnect.FirebirdConnection().get()
        cur = _con_pay_server.cursor()
        cur.execute("SELECT * FROM SET_LAST_DISCONNECT(?, ?)", [id, client_id])
        r = cur.fetchall()
        _con_pay_server.commit()
        cur.close()
