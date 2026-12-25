import hashlib
import hmac
import os
import sqlite3

from database import get_connection


def hash_password(password):
    salt = os.urandom(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        200_000
    )

    return salt.hex() + ":" + password_hash.hex()


def verify_password(password, stored_hash):
    try:
        salt_hex, hash_hex = stored_hash.split(":")
        salt = bytes.fromhex(salt_hex)

        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            200_000
        )

        return hmac.compare_digest(
            password_hash.hex(),
            hash_hex
        )
    except (ValueError, TypeError):
        return False


def register_user(username, password):
    if not username.strip() or len(password) < 8:
        print("Логин не должен быть пустым, пароль — минимум 8 символов.")
        return False

    connection = get_connection()

    try:
        connection.execute(
            "INSERT INTO Users (username, password_hash) VALUES (?, ?)",
            (username, hash_password(password))
        )

        connection.commit()
        print("Пользователь успешно зарегистрирован.")
        return True

    except sqlite3.IntegrityError:
        print("Такой пользователь уже существует.")
        return False

    finally:
        connection.close()


def login_user(username, password):
    connection = get_connection()

    try:
        user = connection.execute(
            "SELECT * FROM Users WHERE username = ?",
            (username,)
        ).fetchone()

        if user and verify_password(password, user["password_hash"]):
            print("Авторизация успешна.")
            return user["id"]

        print("Неверный логин или пароль.")
        return None

    finally:
        connection.close()
