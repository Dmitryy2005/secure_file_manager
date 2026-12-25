import sqlite3

import pytest

import file_manager


@pytest.fixture
def test_storage(tmp_path, monkeypatch):
    storage_dir = tmp_path / "storage"
    storage_dir.mkdir()

    monkeypatch.setattr(file_manager, "STORAGE_DIR", storage_dir)

    return storage_dir


@pytest.fixture
def test_db(tmp_path, monkeypatch):
    db_path = tmp_path / "files.db"

    def get_test_connection():
        connection = sqlite3.connect(db_path)
        connection.row_factory = sqlite3.Row
        return connection

    connection = get_test_connection()

    connection.execute("""
        CREATE TABLE Files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            date_created TEXT NOT NULL,
            size INTEGER NOT NULL,
            path TEXT NOT NULL,
            owner_id INTEGER NOT NULL
        )
    """)

    connection.execute("""
        CREATE TABLE Operations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            operation_time TEXT NOT NULL,
            action_type TEXT NOT NULL,
            file_id INTEGER,
            user_id INTEGER NOT NULL
        )
    """)

    connection.commit()
    connection.close()

    monkeypatch.setattr(file_manager, "get_connection", get_test_connection)


@pytest.mark.parametrize(
    "filename",
    [
        "../outside.txt",
        "../../secret.txt",
        "/tmp/hack.txt",
        ""
    ]
)
def test_path_traversal_is_blocked(test_storage, filename):
    with pytest.raises(ValueError):
        file_manager.get_safe_path(filename)


def test_safe_path_is_inside_storage(test_storage):
    path = file_manager.get_safe_path("test.txt")

    assert path.parent == test_storage
    assert path.name == "test.txt"


def test_create_file(test_storage, test_db):
    file_manager.create_file(1, "test.txt", "Тестовое содержимое")

    created_file = test_storage / "test.txt"

    assert created_file.exists()
    assert created_file.read_text(encoding="utf-8") == "Тестовое содержимое"

    connection = file_manager.get_connection()
    try:
        record = connection.execute(
            "SELECT name, owner_id FROM Files WHERE name = ?",
            ("test.txt",)
        ).fetchone()

        assert record is not None
        assert record["owner_id"] == 1

        operation = connection.execute(
            "SELECT action_type FROM Operations WHERE file_id = 1"
        ).fetchone()

        assert operation["action_type"] == "CREATE"
    finally:
        connection.close()
