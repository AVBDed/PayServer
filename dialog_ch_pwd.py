from nicegui import ui
import employees

ui.add_head_html('''
<style>
/* Переопределение фона автозаполнения Chrome/Safari/Edge */
input:-webkit-autofill,
input:-webkit-autofill:hover,
input:-webkit-autofill:focus {
    -webkit-box-shadow: 0 0 0px 1000px white inset !important;
    -webkit-text-fill-color: #000 !important;
    transition: background-color 5000s ease-in-out 0s;
}
</style>
''', shared=True)

def change_password():
    with ui.dialog() as dialog, ui.card():
        ui.label('Введите пароль:')
        input_pwd1 = ui.input(
            label='пароль:',
            placeholder='введите пароль',
            password=True,
        ).props('autocomplete="new-password"')

        ui.label('Подтвердите пароль:')
        input_pwd2 = ui.input(
            label='пароль:',
            placeholder='подтвердите пароль',
            password=True,
        ).props('autocomplete="new-password"')

        def submit():
            if input_pwd1.value == input_pwd2.value:
                ui.notify(f'Пароли совпадают. Пароль изменен')
                employees.employees().save_pwds_autorized_user(input_pwd1.value)
            else:
                ui.notify(f'Пароли НЕ совпадают!')
            dialog.close()

        with ui.row():
            ui.button('OK', on_click=submit)
            ui.button('Отмена', on_click=dialog.close)

    dialog.open()