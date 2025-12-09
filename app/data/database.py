import sqlite3
from datetime import datetime, date
from typing import List, Dict
from app.config import DB_PATH
from app.data.models import TimeEntry


class DatabaseHandler:
    def __init__(self):
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        return sqlite3.connect(DB_PATH)

    def _init_db(self) -> None:
        # Таблица ручного таймера
        query_timer = """
        CREATE TABLE IF NOT EXISTS time_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_name TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT
        )
        """
        # Таблица авто-трекинга (НОВАЯ)
        query_activity = """
        CREATE TABLE IF NOT EXISTS activities (
            date TEXT NOT NULL,
            app_name TEXT NOT NULL,
            seconds INTEGER DEFAULT 0,
            PRIMARY KEY (date, app_name)
        )
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query_timer)
            cursor.execute(query_activity)
            conn.commit()

    # --- Методы ручного таймера (оставляем как было, сокращено для примера) ---
    def add_entry(self, entry: TimeEntry) -> None:
        if not entry.end_time: return
        query = "INSERT INTO time_entries (task_name, start_time, end_time) VALUES (?, ?, ?)"
        with self._get_connection() as conn:
            conn.execute(query, (entry.task_name, entry.start_time.isoformat(), entry.end_time.isoformat()))

    def get_all_entries(self) -> List[TimeEntry]:
        query = "SELECT id, task_name, start_time, end_time FROM time_entries ORDER BY id DESC"
        entries = []
        with self._get_connection() as conn:
            for row in conn.execute(query):
                entries.append(TimeEntry(
                    id = row[0], task_name = row[1],
                    start_time = datetime.fromisoformat(row[2]),
                    end_time = datetime.fromisoformat(row[3]) if row[3] else None
                ))
        return entries

    def update_task_name(self, eid: int, name: str):
        with self._get_connection() as conn:
            conn.execute("UPDATE time_entries SET task_name = ? WHERE id = ?", (name, eid))

    def delete_entry(self, eid: int):
        with self._get_connection() as conn:
            conn.execute("DELETE FROM time_entries WHERE id = ?", (eid,))

    # --- НОВЫЕ Методы для авто-трекинга ---

    def increment_app_usage(self, app_name: str, seconds: int = 1) -> None:
        """Увеличивает время использования программы на сегодня."""
        today_str = date.today().isoformat()

        # Upsert (Вставить или Обновить)
        query = """
        INSERT INTO activities (date, app_name, seconds) VALUES (?, ?, ?)
        ON CONFLICT(date, app_name) DO UPDATE SET seconds = seconds + ?
        """
        try:
            with self._get_connection() as conn:
                conn.execute(query, (today_str, app_name, seconds, seconds))
        except sqlite3.OperationalError:
            pass  # Игнорируем блокировки БД если случаются

    def get_today_stats(self) -> Dict[str, int]:
        """Возвращает словарь {app_name: seconds} за сегодня."""
        today_str = date.today().isoformat()
        query = "SELECT app_name, seconds FROM activities WHERE date = ? ORDER BY seconds DESC"
        data = {}
        with self._get_connection() as conn:
            for row in conn.execute(query, (today_str,)):
                data[row[0]] = row[1]
        return data