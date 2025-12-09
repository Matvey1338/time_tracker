import sqlite3
from datetime import datetime
from typing import List
from .config import DB_PATH
from .models import TimeEntry

class DatabaseHandler:
    def __init__(self):
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        return sqlite3.connect(DB_PATH)

    def _init_db(self) -> None:
        query = """
        CREATE TABLE IF NOT EXISTS time_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_name TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT
        )
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            conn.commit()

    def add_entry(self, entry: TimeEntry) -> None:
        if not entry.end_time:
            return

        query = "INSERT INTO time_entries (task_name, start_time, end_time) VALUES (?, ?, ?)"
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (
                entry.task_name,
                entry.start_time.isoformat(),
                entry.end_time.isoformat()
            ))
            conn.commit()

    def get_all_entries(self) -> List[TimeEntry]:
        query = "SELECT id, task_name, start_time, end_time FROM time_entries ORDER BY id DESC"
        entries = []
        with self._get_connection() as conn:
            cursor = conn.cursor()
            for row in cursor.execute(query):
                entry = TimeEntry(
                    id=row[0],
                    task_name=row[1],
                    start_time=datetime.fromisoformat(row[2]),
                    end_time=datetime.fromisoformat(row[3]) if row[3] else None
                )
                entries.append(entry)
        return entries

    def update_task_name(self, entry_id: int, new_name: str) -> None:
        """Обновление названия задачи."""
        query = "UPDATE time_entries SET task_name = ? WHERE id = ?"
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (new_name, entry_id))
            conn.commit()

    def delete_entry(self, entry_id: int) -> None:
        """Удаление записи."""
        query = "DELETE FROM time_entries WHERE id = ?"
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, (entry_id,))
            conn.commit()