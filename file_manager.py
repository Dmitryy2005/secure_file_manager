import base64
import os
import shutil
import json
import zipfile

from pathlib import Path
from datetime import datetime
from database import get_connection


STORAGE_DIR = Path("storage").resolve()
JSON_PATH = Path("data/files_export.json")

MAX_FILE_SIZE = 20 * 1024 * 1024
MAX_ARCHIVE_SIZE = 50 * 1024 * 1024


def get_safe_path(filename):
    if not filename or Path(filename).name != filename:
        raise ValueError("Недопустимое имя файла.")

    path = (STORAGE_DIR / filename).resolve()

    if path.parent != STORAGE_DIR:
        raise ValueError("Доступ за пределы хранилища запрещён.")

    return path


def show_disks():
    total, used, free = shutil.disk_usage("/")

    print("\n=== ИНФОРМАЦИЯ О ДИСКЕ ===")
    print(f"Общий объём: {total // (1024 ** 3)} ГБ")
    print(f"Использовано: {used // (1024 ** 3)} ГБ")
    print(f"Свободно: {free // (1024 ** 3)} ГБ")


def log_operation(user_id, action, file_id=None):
    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO Operations
            (operation_time, action_type, file_id, user_id)
            VALUES (?, ?, ?, ?)
            """,
            (datetime.now().isoformat(), action, file_id, user_id)
        )
        connection.commit()
    finally:
        connection.close()


def create_file(user_id, filename, content):
    path = get_safe_path(filename)

    if path.exists():
        print("Файл уже существует.")
        return

    path.write_text(content, encoding="utf-8")

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            INSERT INTO Files
            (name, date_created, size, path, owner_id)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                filename,
                datetime.now().isoformat(),
                path.stat().st_size,
                str(path),
                user_id
            )
        )

        connection.execute(
            """
            INSERT INTO Operations
            (operation_time, action_type, file_id, user_id)
            VALUES (?, ?, ?, ?)
            """,
            (
                datetime.now().isoformat(),
                "CREATE",
                cursor.lastrowid,
                user_id
            )
        )

        connection.commit()
        print("Файл успешно создан.")

    except Exception:
        connection.rollback()
        path.unlink(missing_ok=True)
        raise

    finally:
        connection.close()


def read_file(user_id, filename):
    connection = get_connection()

    try:
        record = connection.execute(
            """
            SELECT id, path FROM Files
            WHERE name = ? AND owner_id = ?
            """,
            (filename, user_id)
        ).fetchone()

        if not record:
            print("Файл не найден или доступ запрещён.")
            return

        path = get_safe_path(filename)

        if not path.is_file():
            print("Файл отсутствует в хранилище.")
            return

        content = path.read_text(encoding="utf-8")

        print("\n=== СОДЕРЖИМОЕ ФАЙЛА ===")
        print(content)

        connection.execute(
            """
            INSERT INTO Operations
            (operation_time, action_type, file_id, user_id)
            VALUES (?, ?, ?, ?)
            """,
            (
                datetime.now().isoformat(),
                "READ",
                record["id"],
                user_id
            )
        )

        connection.commit()

    finally:
        connection.close()


def delete_file(user_id, filename):
    connection = get_connection()

    try:
        record = connection.execute(
            """
            SELECT id FROM Files
            WHERE name = ? AND owner_id = ?
            """,
            (filename, user_id)
        ).fetchone()

        if not record:
            print("Файл не найден или доступ запрещён.")
            return

        path = get_safe_path(filename)

        if path.exists():
            path.unlink()

        connection.execute(
            """
            INSERT INTO Operations
            (operation_time, action_type, file_id, user_id)
            VALUES (?, ?, ?, ?)
            """,
            (
                datetime.now().isoformat(),
                "DELETE",
                record["id"],
                user_id
            )
        )

        connection.execute(
            "DELETE FROM Files WHERE id = ? AND owner_id = ?",
            (record["id"], user_id)
        )

        connection.commit()
        print("Файл успешно удалён.")

    finally:
        connection.close()


def export_to_json(user_id):
    connection = get_connection()

    try:
        records = connection.execute(
            """
            SELECT name, date_created, size, path
            FROM Files
            WHERE owner_id = ?
            """,
            (user_id,)
        ).fetchall()

        data = []

        for record in records:
            item = dict(record)
            path = get_safe_path(item["name"])

            if not path.is_file():
                continue

            if path.stat().st_size > MAX_FILE_SIZE:
                print(f"Файл {item['name']} превышает допустимый размер.")
                continue

            content = path.read_bytes()
            item["content"] = base64.b64encode(content).decode("ascii")

            data.append(item)

        JSON_PATH.parent.mkdir(parents=True, exist_ok=True)

        with JSON_PATH.open("w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=4)

        print(f"Экспортировано файлов: {len(data)}")
        print(f"Данные сохранены: {JSON_PATH}")

    finally:
        connection.close()

def import_from_json(user_id):
    if not JSON_PATH.exists():
        print("JSON-файл не найден.")
        return

    try:
        with JSON_PATH.open("r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, list):
            print("Некорректный формат JSON.")
            return

        connection = get_connection()
        restored = 0

        try:
            for item in data:
                if not isinstance(item, dict):
                    continue

                filename = item.get("name")
                content = item.get("content")

                if not isinstance(filename, str):
                    continue

                if not isinstance(content, str):
                    continue

                path = get_safe_path(filename)

                try:
                    file_bytes = base64.b64decode(content, validate=True)
                except (ValueError, base64.binascii.Error):
                    print(f"Некорректные данные файла: {filename}")
                    continue

                if len(file_bytes) > MAX_FILE_SIZE:
                    print(f"Файл {filename} превышает допустимый размер.")
                    continue

                exists = connection.execute(
                    """
                    SELECT id FROM Files
                    WHERE name = ? AND owner_id = ?
                    """,
                    (filename, user_id)
                ).fetchone()

                if exists or path.exists():
                    continue

                path.write_bytes(file_bytes)

                cursor = connection.execute(
                    """
                    INSERT INTO Files
                    (name, date_created, size, path, owner_id)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        filename,
                        datetime.now().isoformat(),
                        len(file_bytes),
                        str(path),
                        user_id
                    )
                )

                connection.execute(
                    """
                    INSERT INTO Operations
                    (operation_time, action_type, file_id, user_id)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        datetime.now().isoformat(),
                        "IMPORT_JSON",
                        cursor.lastrowid,
                        user_id
                    )
                )

                restored += 1

            connection.commit()

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

        print(f"Восстановлено файлов: {restored}")

    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"Ошибка импорта: {error}")

def create_zip(user_id, filename, archive_name):
    if not archive_name.lower().endswith(".zip"):
        archive_name += ".zip"

    source = get_safe_path(filename)
    archive_path = get_safe_path(archive_name)

    if not source.is_file():
        print("Исходный файл не найден.")
        return

    if archive_path.exists():
        print("Архив с таким именем уже существует.")
        return

    connection = get_connection()

    try:
        record = connection.execute(
            """
            SELECT id FROM Files
            WHERE name = ? AND owner_id = ?
            """,
            (filename, user_id)
        ).fetchone()

        if not record:
            print("Нет доступа к исходному файлу.")
            return

        with zipfile.ZipFile(
            archive_path,
            "w",
            compression=zipfile.ZIP_DEFLATED
        ) as archive:
            archive.write(source, arcname=filename)

        cursor = connection.execute(
            """
            INSERT INTO Files
            (name, date_created, size, path, owner_id)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                archive_name,
                datetime.now().isoformat(),
                archive_path.stat().st_size,
                str(archive_path),
                user_id
            )
        )

        connection.execute(
            """
            INSERT INTO Operations
            (operation_time, action_type, file_id, user_id)
            VALUES (?, ?, ?, ?)
            """,
            (
                datetime.now().isoformat(),
                "ZIP_CREATE",
                cursor.lastrowid,
                user_id
            )
        )

        connection.commit()
        print("ZIP-архив успешно создан.")

    except Exception:
        connection.rollback()
        archive_path.unlink(missing_ok=True)
        raise

    finally:
        connection.close()


def extract_zip(archive_name, user_id, destination="storage/extracted"):
    archive_path = get_safe_path(archive_name)

    destination_path = Path(destination).resolve()

    if destination_path != STORAGE_DIR and STORAGE_DIR not in destination_path.parents:
        print("Недопустимая папка для распаковки.")
        return

    connection = get_connection()

    try:
        record = connection.execute(
            """
            SELECT id FROM Files
            WHERE name = ? AND owner_id = ?
            """,
            (archive_name, user_id)
        ).fetchone()

        if not record:
            print("Архив не найден или доступ запрещён.")
            return

        if not archive_path.is_file():
            print("Архив отсутствует.")
            return

        destination_path.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(archive_path, "r") as archive:
            members = archive.infolist()
            total_size = 0

            for member in members:
                if member.flag_bits & 0x1:
                    raise ValueError("Зашифрованные архивы не поддерживаются.")

                member_path = (destination_path / member.filename).resolve()

                if member_path != destination_path and destination_path not in member_path.parents:
                    raise ValueError("Обнаружена попытка Zip Slip.")

                if member.file_size > MAX_FILE_SIZE:
                    raise ValueError("Слишком большой файл в архиве.")

                total_size += member.file_size

                if total_size > MAX_ARCHIVE_SIZE:
                    raise ValueError("Общий размер архива превышает лимит.")

            archive.extractall(destination_path)

        connection.execute(
            """
            INSERT INTO Operations
            (operation_time, action_type, file_id, user_id)
            VALUES (?, ?, ?, ?)
            """,
            (
                datetime.now().isoformat(),
                "ZIP_EXTRACT",
                record["id"],
                user_id
            )
        )

        connection.commit()
        print(f"Архив успешно распакован в: {destination_path}")

    except (zipfile.BadZipFile, OSError, ValueError) as error:
        print(f"Ошибка распаковки: {error}")

    finally:
        connection.close()

