from firebird.driver import connect

pswd = "54321"
fb_user = "sysdba"
con_str = "localhost/3050:D:/DB_Firebird/pay_server.gdb"

class FirebirdConnection:
    _instance = None
    _connection = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def _connect(self):
        return connect(con_str, user=fb_user, password=pswd)

    def get(self):
        if self._connection is None:
            self._connection = self._connect()
            return self._connection

        try:
            cur = self._connection.cursor()
            try:
                cur.execute("SELECT 1 FROM RDB$DATABASE")
                # потом проверить есть ли автоматическое восстановление соединения
                cur.fetchall()
            finally:
                cur.close()
                try:
                    self._connection.rollback()
                except Exception:
                    pass
        except Exception:
            try:
                self._connection.close()
            except Exception:
                pass
            self._connection = self._connect()

        return self._connection

if __name__ == '__main__':
    _connection = FirebirdConnection().get()
    cur = _connection.cursor()
    cur.execute("SELECT id, fullname FROM employees where status_id=1 order by fullname")

    rows = cur.fetchall()
    for row in rows:
        print(row[1])

    cur.close()
    _connection.close()