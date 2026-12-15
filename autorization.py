from nicegui import ui
import employees

def autorization_action(employees_lst, selected_key, pswd_entred, client_ip) -> bool:

    b = False
    _lst = employees_lst.getimployeelist()

    selected_tuple = next((t for t in _lst if t[0] == selected_key), None)

    employee_id, pswd_db, fullname = selected_tuple[0], selected_tuple[1], selected_tuple[2]

    if selected_tuple is None:
        ui.notify('Пользователь не найден', type='negative')
    
    if employees_lst.verify_password(pswd_entred.value, pswd_db):
        employees_lst.SetLastConnectDate(employee_id, client_ip)
        employees_lst.set_autorized_user(employee_id)
        ui.notify(f"Авторизация успешна: id: {employee_id}, пользователь: {fullname} (IP: {client_ip})")
        b = True
    else:
        if client_ip=='127.0.0.1':
            ui.notify(f"Пароль не верен! {employees.employees().hash_password(pswd_entred.value)}")
        else:
            ui.notify(f"Пароль не верен!")

    return b
