from datetime import datetime
from typing import Optional
from .models import TimeEntry
from .database import DatabaseHandler


class TimerController:
    def __init__(self):
        self.db = DatabaseHandler()
        self.current_start_time: Optional[datetime] = None
        self.current_task_name: str = ""
        self.is_running: bool = False

    def start_timer(self, task_name: str) -> None:
        if not task_name.strip():
            task_name = "Без названия"

        self.current_task_name = task_name
        self.current_start_time = datetime.now()
        self.is_running = True

    def stop_timer(self) -> Optional[TimeEntry]:
        if not self.is_running or not self.current_start_time:
            return None

        end_time = datetime.now()
        entry = TimeEntry(
            task_name = self.current_task_name,
            start_time = self.current_start_time,
            end_time = end_time
        )
        self.db.add_entry(entry)

        self.is_running = False
        self.current_start_time = None
        self.current_task_name = ""
        return entry

    def get_elapsed_time_str(self) -> str:
        if not self.is_running or not self.current_start_time:
            return "00:00:00"

        delta = datetime.now() - self.current_start_time
        total_seconds = int(delta.total_seconds())
        hours, remainder = divmod(total_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{hours:02}:{minutes:02}:{seconds:02}"

    def get_history(self) -> list[TimeEntry]:
        return self.db.get_all_entries()

    def rename_task(self, entry_id: int, new_name: str) -> None:
        """Переименование задачи по ID."""
        if new_name.strip():
            self.db.update_task_name(entry_id, new_name)

    def delete_task(self, entry_id: int) -> None:
        """Удаление задачи по ID."""
        self.db.delete_entry(entry_id)