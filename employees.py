import forconnect

def LoadEmployees(ui):
    _connection = forconnect.FirebirdConnection
    _con_pay_server = _connection.get()
    with _con_pay_server as con:
        cur = _con_pay_server.cursor()
        cur.execute("SELECT id, fullname FROM employees where status_id=1 order by fullname")

        rows = cur.fetchall()
        for row in rows:
            ui.item(row[1])

def GetIdEmployees():
    i = 1

def GetValEmployees():
    i = 1