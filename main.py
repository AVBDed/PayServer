from nicegui import app, ui
import employees

STORAGE_KEY = 'global_last_selected_id_user_payserver'

@ui.page('/')
def main2():
    # 1. При запуске чтение последнего глобального сохранённого значения
    last_value = app.storage.general.get(STORAGE_KEY, 'A')

    # 2. Создание выпадающего списка и устанавка начального значения
    ui.select(
        options=['A', 'B', 'C'],
        value=last_value,
        label='Пользователь',
        on_change=lambda e: save_selection(e.value)
    )

    employees.LoadEmployees(ui.dropdown_button('укажите пользователя', auto_close=True))
        # ui.item('Элемент 1', on_click=lambda: ui.notify('Пользователь 1'))
        # ui.item('Элемент 2', on_click=lambda: ui.notify('Пользователь 2'))

    ui.input(label='Пароль:', placeholder='введите пароль', password=True)
    result = ui.label()

def save_selection(value):
    # 3. При изменении записывается в глобальное хранилище
    app.storage.general[STORAGE_KEY] = value
    ui.notify(f'Пользователь: {value}')

ui.run()