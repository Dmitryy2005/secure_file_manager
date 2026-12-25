import sqlite3
import os

DB_PATH = "data/file_manager.db"


def get_connection():
    os.makedirs("data", exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            date_created TEXT NOT NULL,
            size INTEGER NOT NULL,
            path TEXT NOT NULL,
            owner_id INTEGER NOT NULL,
            FOREIGN KEY (owner_id) REFERENCES Users(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Operations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            operation_time TEXT NOT NULL,
            action_type TEXT NOT NULL,
            file_id INTEGER,
            user_id INTEGER NOT NULL,
            FOREIGN KEY (file_id) REFERENCES Files(id),
            FOREIGN KEY (user_id) REFERENCES Users(id)
        )
    """)

    connection.commit()
    connection.close()


if __name__ == "__main__":
    init_db()
    print("База данных успешно создана.")
