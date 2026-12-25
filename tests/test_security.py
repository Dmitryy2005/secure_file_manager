import sqlite3

import pytest

import security


@pytest.fixture
def test_db(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"

    def get_test_connection():
        connection = sqlite3.connect(db_path)
        connection.row_factory = sqlite3.Row
        return connection

    connection = get_test_connection()
    connection.execute("""
        CREATE TABLE Users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)
    connection.commit()
    connection.close()

    monkeypatch.setattr(security, "get_connection", get_test_connection)


def test_password_hash_is_not_plain_text():
    password = "SecurePass123"
    stored_hash = security.hash_password(password)

    assert stored_hash != password
    assert ":" in stored_hash


def test_password_verification():
    password = "SecurePass123"
    stored_hash = security.hash_password(password)

    assert security.verify_password(password, stored_hash)
    assert not security.verify_password("WrongPassword", stored_hash)


def test_invalid_hash_returns_false():
    assert not security.verify_password("password", "invalid-hash")


def test_register_and_login_user(test_db):
    assert security.register_user("test_user", "SecurePass123")
    assert security.login_user("test_user", "SecurePass123") is not None


def test_duplicate_registration_is_rejected(test_db):
    assert security.register_user("test_user", "SecurePass123")
    assert not security.register_user("test_user", "AnotherPass123")


def test_short_password_is_rejected(test_db):
    assert not security.register_user("short_user", "123")


def test_sql_injection_is_rejected(test_db):
    result = security.login_user("' OR '1'='1", "anything")

    assert result is None
