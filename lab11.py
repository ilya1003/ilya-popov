"""Лабораторная работа 11. Вариант 13: Распределение задач."""

from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk

STATUS_RESET_DELAY_MS = 2500
AVAILABLE_TASKS = [
    "Проектирование БД",
    "Реализация API",
    "Написание тестов",
    "Верстка интерфейса",
    "Документирование модуля",
]
TASK_STATUSES = ("В работе", "На проверке", "Выполнена")


@dataclass
class TaskAssignment:
    """Запись о назначении задачи исполнителю."""

    assignee: str
    task: str
    status: str = "В работе"

    def to_display(self) -> str:
        """Возвращает строковое представление записи для списка."""
        return f"{self.assignee} — {self.task} [{self.status}]"


class TaskDistributionApp:
    """Приложение событийного распределения задач с использованием Tkinter."""

    def __init__(self, root: tk.Tk) -> None:
        """Инициализирует состояние, виджеты и привязки событий."""
        self.root = root
        self.root.title("Распределение задач — Вариант 13")
        self.root.geometry("680x460")
        self.root.minsize(560, 380)

        self.assignee_var = tk.StringVar()
        self.task_var = tk.StringVar(value=AVAILABLE_TASKS[0])
        self.status_var = tk.StringVar(value="Готово")
        self.count_var = tk.StringVar(value="Задач: 0")

        self.assignments: list[TaskAssignment] = []
        self._status_timer_id: str | None = None

        self._build_ui()
        self._bind_events()
        self.assignee_entry.focus_set()

    def _build_ui(self) -> None:
        """Создает элементы интерфейса через единый менеджер grid."""
        frame = ttk.Frame(self.root, padding=16)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(1, weight=1)
        frame.columnconfigure(2, weight=1)
        frame.rowconfigure(3, weight=1)

        ttk.Label(frame, text="Исполнитель").grid(row=0, column=0, sticky="w", pady=5)
        self.assignee_entry = ttk.Entry(frame, textvariable=self.assignee_var)
        self.assignee_entry.grid(
            row=0, column=1, columnspan=2, sticky="ew", padx=(8, 0), pady=5
        )

        ttk.Label(frame, text="Задача").grid(row=1, column=0, sticky="w", pady=5)
        self.task_box = ttk.Combobox(
            frame,
            textvariable=self.task_var,
            state="readonly",
            values=AVAILABLE_TASKS,
        )
        self.task_box.grid(row=1, column=1, columnspan=2, sticky="ew", padx=(8, 0), pady=5)

        actions_frame = ttk.Frame(frame)
        actions_frame.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(8, 8))
        actions_frame.columnconfigure(0, weight=1)
        actions_frame.columnconfigure(1, weight=1)
        actions_frame.columnconfigure(2, weight=1)

        self.assign_button = ttk.Button(actions_frame, text="Назначить")
        self.assign_button.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self.status_button = ttk.Button(actions_frame, text="Сменить статус")
        self.status_button.grid(row=0, column=1, sticky="ew", padx=3)

        self.clear_button = ttk.Button(actions_frame, text="Очистить список")
        self.clear_button.grid(row=0, column=2, sticky="ew", padx=(6, 0))

        self.result_list = tk.Listbox(frame, height=11)
        self.result_list.grid(row=3, column=0, columnspan=3, sticky="nsew", pady=(0, 8))

        ttk.Label(frame, textvariable=self.count_var).grid(row=4, column=0, sticky="w")
        ttk.Label(frame, textvariable=self.status_var).grid(
            row=4, column=1, columnspan=2, sticky="e"
        )

    def _bind_events(self) -> None:
        """Регистрирует обработчики команд и событий клавиатуры."""
        self.assign_button.config(command=self.assign_task)
        self.status_button.config(command=self.cycle_selected_status)
        self.clear_button.config(command=self.clear_all)
        self.root.bind("<Return>", self._on_return_pressed)

    def _reset_status(self) -> None:
        """Возвращает строку состояния в исходное положение."""
        self._status_timer_id = None
        self.status_var.set("Готово")

    def set_status(self, message: str) -> None:
        """Обновляет строку состояния и планирует сброс через root.after."""
        if self._status_timer_id is not None:
            self.root.after_cancel(self._status_timer_id)
        self.status_var.set(message)
        self._status_timer_id = self.root.after(STATUS_RESET_DELAY_MS, self._reset_status)

    def _refresh_list(self, selected_index: int | None = None) -> None:
        """Синхронизирует виджет Listbox и счетчик с моделью данных."""
        self.result_list.delete(0, tk.END)
        for item in self.assignments:
            self.result_list.insert(tk.END, item.to_display())
        self.count_var.set(f"Задач: {len(self.assignments)}")

        if selected_index is not None and 0 <= selected_index < len(self.assignments):
            self.result_list.selection_clear(0, tk.END)
            self.result_list.selection_set(selected_index)
            self.result_list.activate(selected_index)

    def assign_task(self) -> None:
        """Проверяет ввод и добавляет новое назначение задачи без дубликатов."""
        assignee = self.assignee_var.get().strip()
        task = self.task_var.get().strip()

        if len(assignee) < 2:
            messagebox.showwarning("Проверка", "Введите имя исполнителя (не менее 2 символов).")
            self.assignee_entry.focus_set()
            return

        if not task:
            messagebox.showwarning("Проверка", "Выберите задачу.")
            self.task_box.focus_set()
            return

        is_duplicate = any(
            item.assignee.casefold() == assignee.casefold()
            and item.task.casefold() == task.casefold()
            for item in self.assignments
        )
        if is_duplicate:
            self.set_status("Такая задача уже назначена этому исполнителю")
            self.assignee_entry.focus_set()
            return

        new_item = TaskAssignment(assignee=assignee, task=task, status="В работе")
        self.assignments.append(new_item)
        self._refresh_list(selected_index=len(self.assignments) - 1)
        self.set_status("Задача назначена")
        self.assignee_var.set("")
        self.assignee_entry.focus_set()

    def _on_return_pressed(self, _event: tk.Event[tk.Misc]) -> None:
        """Адаптер события нажатия клавиши Enter для назначения задачи."""
        self.assign_task()

    def cycle_selected_status(self) -> None:
        """Переключает статус выбранной в списке задачи по кругу."""
        selection = self.result_list.curselection()
        if not selection:
            self.set_status("Выберите задачу в списке для смены статуса")
            return

        index = selection[0]
        current_item = self.assignments[index]
        next_idx = (TASK_STATUSES.index(current_item.status) + 1) % len(TASK_STATUSES)
        current_item.status = TASK_STATUSES[next_idx]

        self._refresh_list(selected_index=index)
        self.set_status(f"Статус обновлен: {current_item.status}")

    def clear_all(self) -> None:
        """Очищает список задач после подтверждения пользователя."""
        if not self.assignments:
            self.set_status("Список уже пуст")
            return

        if not messagebox.askyesno("Подтверждение", "Удалить все назначенные задачи?"):
            return

        self.assignments.clear()
        self._refresh_list()
        self.set_status("Список очищен")
        self.assignee_entry.focus_set()


def main() -> None:
    """Точка входа для запуска графического приложения."""
    root = tk.Tk()
    TaskDistributionApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
