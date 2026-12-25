from security import register_user, login_user
from file_manager import (
    show_disks,
    create_file,
    read_file,
    delete_file,
    export_to_json,
    import_from_json,
    create_zip,
    extract_zip
)

from database import init_db


def main():
    init_db()

    print("\n=== БЕЗОПАСНЫЙ ФАЙЛОВЫЙ МЕНЕДЖЕР ===")

    while True:
        print("\n1. Войти")
        print("2. Зарегистрироваться")
        print("0. Выход")

        choice = input("Выберите действие: ")

        if choice == "1":
            username = input("Логин: ")
            password = input("Пароль: ")

            user_id = login_user(username, password)

            if user_id:
                user_menu(user_id)

        elif choice == "2":
            username = input("Придумайте логин: ")
            password = input("Придумайте пароль: ")

            register_user(username, password)

        elif choice == "0":
            print("Работа программы завершена.")
            break

        else:
            print("Неверный выбор.")


def user_menu(user_id):
    while True:
        print("\n=== ГЛАВНОЕ МЕНЮ ===")
        print("1. Информация о диске")
        print("2. Создать файл")
        print("3. Прочитать файл")
        print("4. Удалить файл")
        print("5. Экспорт в JSON")
        print("6. Импорт из JSON")
        print("7. Создать ZIP-архив")
        print("8. Распаковать ZIP-архив")
        print("0. Выйти из аккаунта")

        choice = input("Выберите действие: ")

        try:
            if choice == "1":
                show_disks()

            elif choice == "2":
                filename = input("Имя файла: ")
                content = input("Содержимое: ")
                create_file(user_id, filename, content)

            elif choice == "3":
                filename = input("Имя файла: ")
                read_file(user_id, filename)

            elif choice == "4":
                filename = input("Имя файла: ")
                delete_file(user_id, filename)

            elif choice == "5":
                export_to_json(user_id)

            elif choice == "6":
                import_from_json(user_id)
            
            elif choice == "7":
                filename = input("Имя исходного файла: ")
                archive = input("Имя ZIP-архива: ")
                create_zip(user_id, filename, archive)

            elif choice == "8":
                archive = input("Имя ZIP-архива: ")
                extract_zip(archive, user_id)


            elif choice == "0":
                print("Выход из аккаунта.")
                break

            else:
                print("Неверный выбор.")

        except (ValueError, OSError, Exception) as error:
            print(f"Ошибка: {error}")


if __name__ == "__main__":
    main()
