from nicegui import ui

def run_module():
    """Функция, которая вызывается по кнопке."""
    ui.notify('Модуль запущен!')

    # Пример диалогового окна с полем ввода
    with ui.dialog() as dialog, ui.card():
        ui.label('Введите имя:')
        name_input = ui.input(placeholder='Ваше имя')

        def submit():
            ui.notify(f'Привет, {name_input.value or "аноним"}!')
            dialog.close()

        with ui.row():
            ui.button('OK', on_click=submit)
            ui.button('Отмена', on_click=dialog.close)

    dialog.open()