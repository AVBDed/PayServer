def _load_dict(
        connection,
        table_name: str = "",
        field_id: str = "id",
        field_val: str = "name",
        sub_sql: str = ""):
    
    cur = connection.cursor()
    try:
        cur.execute(f"SELECT {field_id}, {field_val} FROM {table_name} {sub_sql} ORDER BY {field_val}")
        return [(r[0], r[1]) for r in cur.fetchall()]
    finally:
        cur.close()

def get_relation_of_sort(connection, source_id):
    cur = connection.cursor()
    try:
        cur.execute(f"SELECT SUM_CO_FIN FROM GET_SUM_RATE(?)", [source_id])
        res = cur.fetchone()
        return res[0]
    finally:
        cur.close()
