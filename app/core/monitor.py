import time
import threading
import ctypes
import psutil
from typing import Optional
from app.data.database import DatabaseHandler


class AppMonitor:
    def __init__(self):
        self.db = DatabaseHandler()
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self._interval = 5  # Проверка каждые 5 секунд

    def start(self):
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target = self._loop, daemon = True)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join()

    def _loop(self):
        """Бесконечный цикл проверки активного окна."""
        while self.running:
            app_name = self._get_active_window_process_name()

            if app_name:
                # Отсеиваем системные процессы если нужно (explorer.exe и т.д.)
                # Но пока пишем всё.
                self.db.increment_app_usage(app_name, self._interval)

            time.sleep(self._interval)

    def _get_active_window_process_name(self) -> Optional[str]:
        """Получает имя процесса активного окна (Windows specific)."""
        try:
            # Получаем ID активного окна
            hwnd = ctypes.windll.user32.GetForegroundWindow()
            if hwnd == 0:
                return None

            # Получаем ID процесса (PID) по ID окна
            pid = ctypes.c_ulong()
            ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))

            # Получаем имя файла процесса по PID
            process = psutil.Process(pid.value)
            name = process.name()
            return name
        except Exception:
            # Окна могут закрываться в момент проверки, игнорируем ошибки
            return None