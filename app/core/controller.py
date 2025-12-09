from datetime import datetime
from typing import Optional, Dict
from app.data.models import TimeEntry
from app.data.database import DatabaseHandler
from app.core.monitor import AppMonitor


class TimerController:
    def __init__(self):
        self.db = DatabaseHandler()
        self.monitor = AppMonitor()

        # Данные таймера
        self.current_start_time: Optional[datetime] = None
        self.current_task_name: str = ""
        self.is_running: bool = False

        # Запускаем фоновый мониторинг сразу при старте приложения
        self.monitor.start()

    def stop_all_threads(self):
        """Вызывать при полном выходе."""
        self.monitor.stop()

    # --- Методы таймера (без изменений) ---
    def start_timer(self, task_name: str) -> None:
        if not task_name.strip(): task_name = "Без названия"
        self.current_task_name = task_name
        self.current_start_time = datetime.now()
        self.is_running = True

    def stop_timer(self) -> Optional[TimeEntry]:
        if not self.is_running or not self.current_start_time: return None
        end_time = datetime.now()
        entry = TimeEntry(task_name = self.current_task_name, start_time = self.current_start_time, end_time = end_time)
        self.db.add_entry(entry)
        self.is_running = False
        self.current_start_time = None
        return entry

    def get_elapsed_time_str(self) -> str:
        if not self.is_running or not self.current_start_time: return "00:00:00"
        delta = datetime.now() - self.current_start_time
        total_seconds = int(delta.total_seconds())
        h, r = divmod(total_seconds, 3600)
        m, s = divmod(r, 60)
        return f"{h:02}:{m:02}:{s:02}"

    def get_history(self) -> list[TimeEntry]:
        return self.db.get_all_entries()

    def rename_task(self, entry_id: int, new_name: str) -> None:
        if new_name.strip(): self.db.update_task_name(entry_id, new_name)

    def delete_task(self, entry_id: int) -> None:
        self.db.delete_entry(entry_id)

    # --- Новые методы для графиков ---
    def get_activity_stats(self) -> Dict[str, int]:
        return self.db.get_today_stats()