import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "nexus_memory.db"


def init_db():
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Добавляем новые поля к уже существующей базе
        columns = {
            row[1]
            for row in connection.execute(
                "PRAGMA table_info(memories)"
            ).fetchall()
        }

        new_columns = {
            "importance": "INTEGER DEFAULT 3",
            "source": "TEXT DEFAULT 'conversation'",
            "last_used": "TIMESTAMP",
            "access_count": "INTEGER DEFAULT 0",
            "updated_at": "TIMESTAMP",
            "expires_at": "TIMESTAMP"
        }

        for column, definition in new_columns.items():
            if column not in columns:
                connection.execute(
                    f"ALTER TABLE memories ADD COLUMN {column} {definition}"
                )


def save_memory(category, content, importance=3, source="conversation"):
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            INSERT INTO memories
            (category, content, importance, source, updated_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (category, content, importance, source))


def get_memories():
    with sqlite3.connect(DB_PATH) as connection:
        return connection.execute("""
            SELECT id, category, content
            FROM memories
            ORDER BY importance DESC, id
        """).fetchall()


def mark_memory_used(memory_id):
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            UPDATE memories
            SET last_used = CURRENT_TIMESTAMP,
                access_count = access_count + 1
            WHERE id = ?
        """, (memory_id,))


def delete_memory(memory_id):
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            "DELETE FROM memories WHERE id = ?",
            (memory_id,)
        )


if __name__ == "__main__":
    init_db()
    print("Memory Manager: база данных обновлена!")
    print("Количество воспоминаний:", len(get_memories()))