import customtkinter as ctk
import threading
from PIL import Image, ImageDraw
import pystray
from typing import Optional

from .controller import TimerController
from .config import APP_TITLE, APP_SIZE, THEME, APPEARANCE_MODE

ctk.set_appearance_mode(APPEARANCE_MODE)
ctk.set_default_color_theme(THEME)


class TimeTrackerApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.controller = TimerController()
        self.tray_icon = None  # Ссылка на объект иконки трея

        # Настройка окна
        self.title(APP_TITLE)
        self.geometry(APP_SIZE)
        self.minsize(500, 400)  # Чуть увеличили минимальный размер
        self.resizable(True, True)

        # Перехват события закрытия окна (нажатие на крестик)
        self.protocol("WM_DELETE_WINDOW", self._minimize_to_tray)

        # UI Компоненты
        self._setup_ui()

        # Запуск цикла обновления таймера
        self._update_timer_display()

    def _setup_ui(self) -> None:
        """Инициализация всех виджетов."""
        self.grid_columnconfigure(0, weight = 1)
        self.grid_rowconfigure(2, weight = 1)

        # --- Верхняя панель (Ввод) ---
        self.input_frame = ctk.CTkFrame(self)
        self.input_frame.grid(row = 0, column = 0, padx = 20, pady = 20, sticky = "ew")

        self.task_entry = ctk.CTkEntry(self.input_frame, placeholder_text = "Над чем работаем?")
        self.task_entry.pack(side = "left", fill = "x", expand = True, padx = (10, 10), pady = 10)

        self.action_button = ctk.CTkButton(
            self.input_frame,
            text = "Старт",
            command = self._on_action_button_click,
            fg_color = "green",
            hover_color = "darkgreen"
        )
        self.action_button.pack(side = "right", padx = (0, 10))

        # --- Табло таймера ---
        self.timer_label = ctk.CTkLabel(
            self,
            text = "00:00:00",
            font = ("Roboto Medium", 60)
        )
        self.timer_label.grid(row = 1, column = 0, pady = (0, 20))

        # --- История (Список) ---
        self.history_frame = ctk.CTkScrollableFrame(self, label_text = "История задач")
        self.history_frame.grid(row = 2, column = 0, padx = 20, pady = (0, 20), sticky = "nsew")

        self._refresh_history_ui()

    def _create_tray_icon_image(self):
        """Программная генерация иконки (синий круг с белой точкой), чтобы не тащить файлы."""
        width = 64
        height = 64
        color1 = "#1f538d"  # Цвет CustomTkinter Blue
        color2 = "white"

        image = Image.new('RGB', (width, height), color1)
        dc = ImageDraw.Draw(image)
        dc.ellipse((16, 16, 48, 48), fill = color2)
        return image

    def _minimize_to_tray(self):
        """Сворачивание окна в трей."""
        self.withdraw()  # Скрываем окно Tkinter

        # Создаем иконку, если её нет
        if not self.tray_icon:
            image = self._create_tray_icon_image()
            menu = pystray.Menu(
                pystray.MenuItem('Открыть', self._restore_window),
                pystray.MenuItem('Полный выход', self._quit_app)
            )
            self.tray_icon = pystray.Icon("TimeTracker", image, "Хронометраж", menu)

        # Запускаем иконку в отдельном потоке, чтобы не блокировать mainloop
        threading.Thread(target = self.tray_icon.run, daemon = True).start()

    def _restore_window(self, icon, item):
        """Восстановление окна из трея."""
        # pystray работает в своем потоке, поэтому команды UI шлём через after
        self.after(0, self._restore_window_main_thread)

    def _restore_window_main_thread(self):
        """Логика восстановления в главном потоке."""
        self.tray_icon.stop()  # Останавливаем цикл трея
        self.tray_icon = None  # Сбрасываем объект
        self.deiconify()  # Показываем окно
        self.lift()  # Поднимаем на передний план
        self.focus_force()

    def _quit_app(self, icon, item):
        """Полное закрытие приложения."""
        self.tray_icon.stop()
        self.quit()

    def _on_action_button_click(self) -> None:
        if not self.controller.is_running:
            task_name = self.task_entry.get()
            self.controller.start_timer(task_name)
            self.action_button.configure(text = "Стоп", fg_color = "red", hover_color = "darkred")
            self.task_entry.configure(state = "disabled")
        else:
            self.controller.stop_timer()
            self.action_button.configure(text = "Старт", fg_color = "green", hover_color = "darkgreen")
            self.task_entry.configure(state = "normal")
            self.task_entry.delete(0, 'end')
            self.timer_label.configure(text = "00:00:00")
            self._refresh_history_ui()

    def _update_timer_display(self) -> None:
        if self.controller.is_running:
            time_str = self.controller.get_elapsed_time_str()
            self.timer_label.configure(text = time_str)
        # Если окно свернуто, таймер все равно тикает, так как mainloop жив
        self.after(1000, self._update_timer_display)

    def _refresh_history_ui(self) -> None:
        """Перерисовка списка истории."""
        for widget in self.history_frame.winfo_children():
            widget.destroy()

        entries = self.controller.get_history()

        for entry in entries:
            row = ctk.CTkFrame(self.history_frame)
            row.pack(fill = "x", pady = 2)
            row.grid_columnconfigure(0, weight = 1)

            # --- Название задачи ---
            lbl_task = ctk.CTkLabel(row, text = entry.task_name, anchor = "w", font = ("Arial", 14, "bold"))
            lbl_task.grid(row = 0, column = 0, padx = 10, pady = 5, sticky = "ew")

            # --- Дата (НОВОЕ) ---
            # Выводим дату серым мелким шрифтом
            lbl_date = ctk.CTkLabel(row, text = entry.date_str, text_color = "gray60", font = ("Arial", 12))
            lbl_date.grid(row = 0, column = 1, padx = (5, 5))

            # --- Время ---
            lbl_time = ctk.CTkLabel(row, text = entry.duration, text_color = "gray90")
            lbl_time.grid(row = 0, column = 2, padx = (5, 10))

            # --- Кнопки ---
            btn_edit = ctk.CTkButton(
                row, text = "✎", width = 30, fg_color = "transparent",
                text_color = ("gray10", "gray90"), hover_color = ("gray70", "gray30"),
                command = lambda e=entry: self._on_edit_click(e)
            )
            btn_edit.grid(row = 0, column = 3, padx = (0, 5))

            btn_delete = ctk.CTkButton(
                row, text = "✕", width = 30, fg_color = "transparent",
                text_color = "red", hover_color = ("#faa", "#500"),
                command = lambda id=entry.id: self._on_delete_click(id)
            )
            btn_delete.grid(row = 0, column = 4, padx = (0, 5))

    def _on_edit_click(self, entry) -> None:
        dialog = ctk.CTkInputDialog(text = "Новое название задачи:", title = "Редактирование")
        new_name = dialog.get_input()
        if new_name:
            self.controller.rename_task(entry.id, new_name)
            self._refresh_history_ui()

    def _on_delete_click(self, entry_id: int) -> None:
        self.controller.delete_task(entry_id)
        self._refresh_history_ui()