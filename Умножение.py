import tkinter as tk
from tkinter import ttk, messagebox
import random
import sqlite3
import os
from datetime import datetime
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


class MultiplicationTrainer:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Тренажер таблицы умножения")
        self.root.geometry("500x400")
        self.root.resizable(False, False)

        self.uncorrect_answers = set()
        self.examples_queue = []
        self.current_example = None
        self.is_checking = False
        self.start_time = None
        self.db_file = "multiplication_trainer.db"

        self.init_database()
        self.setup_start_screen()

    def init_database(self):
        """Инициализация базы данных и создание таблиц если их нет"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()

        # Таблица для неправильных ответов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS incorrect_answers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                num1 INTEGER NOT NULL,
                num2 INTEGER NOT NULL,
                result INTEGER NOT NULL,
                created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Таблица для статистики
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS statistics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                date TEXT NOT NULL,
                total INTEGER NOT NULL,
                wrong INTEGER NOT NULL,
                percent_wrong REAL NOT NULL,
                duration_min REAL NOT NULL
            )
        ''')

        conn.commit()
        conn.close()

    def setup_start_screen(self):
        self.clear_screen()

        title_label = ttk.Label(self.root, text="Настройки тренировки", font=("Arial", 16, "bold"))
        title_label.pack(pady=20)

        count_frame = ttk.Frame(self.root)
        count_frame.pack(pady=10)
        ttk.Label(count_frame, text="Количество примеров:").pack(side=tk.LEFT)
        self.count_var = tk.IntVar(value=15)
        count_spinbox = ttk.Spinbox(count_frame, from_=5, to=50, textvariable=self.count_var, width=10)
        count_spinbox.pack(side=tk.LEFT, padx=5)

        start_btn = ttk.Button(self.root, text="Начать тренировку", command=self.start_training)
        start_btn.pack(pady=20)

        # Кнопка просмотра статистики
        stats_btn = ttk.Button(self.root, text="Посмотреть статистику", command=self.show_stats_graph)
        stats_btn.pack(pady=5)

        # Кнопка очистки статистики
        clear_stats_btn = ttk.Button(self.root, text="Очистить статистику", command=self.clear_statistics)
        clear_stats_btn.pack(pady=5)

        start_btn.focus_set()

    def start_training(self):
        self.num_questions = self.count_var.get()
        self.wrong_count = 0
        self.total_questions = self.num_questions
        self.start_time = datetime.now()

        self.generate_examples()
        self.show_game_screen()

    def generate_examples(self):
        self.examples_queue = []
        for uncorrect_answer in self.read_uncorrect_answers():
            if len(self.examples_queue) >= self.num_questions:
                break
            else:
                self.examples_queue.append(uncorrect_answer)
        while len(self.examples_queue) < self.num_questions:
            num1 = random.randint(2, 9)
            num2 = random.randint(2, 9)
            if (num1, num2, num1 * num2) not in self.examples_queue:
                self.examples_queue.append((num1, num2, num1 * num2))

    def read_uncorrect_answers(self):
        """Чтение неправильных ответов из базы данных"""
        uncorrect_answers = []
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            cursor.execute("SELECT num1, num2, result FROM incorrect_answers")
            rows = cursor.fetchall()
            for row in rows:
                uncorrect_answers.append((row[0], row[1], row[2]))
            conn.close()
        except Exception as e:
            print("Ошибка чтения из базы данных:", e)
        return uncorrect_answers

    def write_uncorrect_answers(self, uncorrect_answers):
        """Запись неправильных ответов в базу данных"""
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()

            # Очищаем старые записи
            cursor.execute("DELETE FROM incorrect_answers")

            # Добавляем новые
            for num1, num2, result in uncorrect_answers:
                cursor.execute(
                    "INSERT INTO incorrect_answers (num1, num2, result) VALUES (?, ?, ?)",
                    (num1, num2, result)
                )

            conn.commit()
            conn.close()
        except Exception as e:
            print("Ошибка записи в базу данных:", e)

    def show_game_screen(self):
        self.clear_screen()

        title_label = ttk.Label(self.root, text="Тренировка умножения", font=("Arial", 16, "bold"))
        title_label.pack(pady=10)

        queue_frame = ttk.LabelFrame(self.root, text="Очередь примеров:")
        queue_frame.pack(pady=10, padx=50, fill="both")

        self.queue_text = tk.Text(queue_frame, height=6, width=40, font=("Arial", 10))
        self.queue_text.pack(pady=5, padx=5)
        self.update_queue_display()

        example_frame = ttk.Frame(self.root)
        example_frame.pack(pady=20)

        self.current_example = self.examples_queue[0]
        self.example_label = ttk.Label(example_frame,
                                       text=f"{self.current_example[0]} × {self.current_example[1]} = ?",
                                       font=("Arial", 20, "bold"))
        self.example_label.pack()

        input_frame = ttk.Frame(self.root)
        input_frame.pack(pady=10)

        ttk.Label(input_frame, text="Ответ:").pack(side=tk.LEFT)
        self.answer_var = tk.StringVar()
        self.answer_entry = ttk.Entry(input_frame, textvariable=self.answer_var, width=10, font=("Arial", 14))
        self.answer_entry.pack(side=tk.LEFT, padx=5)

        self.answer_entry.bind("<Return>", self.check_answer)

        self.check_btn = ttk.Button(self.root, text="Проверить", command=self.check_answer)
        self.check_btn.pack(pady=5)

        self.status_label = ttk.Label(self.root, text="Введите ответ")
        self.status_label.pack(pady=5)

        self.answer_entry.focus_set()

    def check_answer(self, event=None):
        if self.is_checking:
            return
        self.is_checking = True

        try:
            user_answer = int(self.answer_var.get())
        except ValueError:
            self.status_label.config(text="Введите число!")
            self.is_checking = False
            return

        if user_answer == self.current_example[2]:
            self.show_correct_answer()
        else:
            self.show_wrong_answer()

    def show_correct_answer(self):
        feedback = tk.Toplevel(self.root)
        feedback.geometry("400x150")
        feedback.title("Правильно!")
        feedback.configure(background="green")
        feedback.attributes("-topmost", True)

        label = tk.Label(feedback,
                         text=f"{self.current_example[0]} × {self.current_example[1]} = {self.current_example[2]}",
                         font=("Arial", 16, "bold"),
                         background="green",
                         foreground="white")
        label.pack(expand=True, padx=20, pady=20)

        self.examples_queue.pop(0)

        feedback.after(2000, feedback.destroy)
        self.root.after(2000, self.continue_after_feedback, True)

    def show_wrong_answer(self):
        feedback = tk.Toplevel(self.root)
        feedback.geometry("400x150")
        feedback.title("Неправильно!")
        feedback.configure(background="red")
        feedback.attributes("-topmost", True)

        label = tk.Label(feedback,
                         text=f"Неправильно!\nПравильный ответ:\n{self.current_example[0]} × {self.current_example[1]} =  {self.current_example[2]}",
                         font=("Arial", 16, "bold"),
                         background="red",
                         foreground="white",
                         wraplength=350)
        label.pack(expand=True, padx=20, pady=20)

        current_example = self.examples_queue.pop(0)
        self.examples_queue.append(current_example)
        self.uncorrect_answers.add(current_example)

        # Считаем ошибку
        self.wrong_count += 1

        feedback.after(3000, feedback.destroy)
        self.root.after(3000, self.continue_after_feedback, False)

    def continue_after_feedback(self, was_correct):
        self.is_checking = False

        if not self.examples_queue:
            self.save_statistics()
            self.write_uncorrect_answers(self.uncorrect_answers)
            self.show_results()
            return

        self.answer_var.set("")
        self.update_queue_display()
        self.current_example = self.examples_queue[0]
        self.example_label.config(text=f"{self.current_example[0]} × {self.current_example[1]} = ?")

        if was_correct:
            self.status_label.config(text="Введите ответ")
        else:
            self.status_label.config(text="Попробуйте снова!")

        self.answer_entry.focus_set()

    def update_queue_display(self):
        self.queue_text.delete(1.0, tk.END)
        for i, (a, b, _) in enumerate(self.examples_queue, 1):
            self.queue_text.insert(tk.END, f"{len(self.examples_queue)-i+1}. {a} × {b}\n")

    def show_results(self):
        self.clear_screen()
        ttk.Label(self.root, text="Тренировка завершена!", font=("Arial", 16, "bold")).pack(pady=50)
        ttk.Button(self.root, text="Начать заново", command=self.setup_start_screen).pack(pady=20)

    def clear_screen(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def run(self):
        self.root.mainloop()

    def save_statistics(self):
        """Сохраняет статистику текущей сессии в базу данных"""
        end_time = datetime.now()
        duration = (end_time - self.start_time).total_seconds() / 60  # в минутах
        wrong_percent = (self.wrong_count / self.total_questions) * 100 if self.total_questions > 0 else 0

        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()

            cursor.execute(
                "INSERT INTO statistics (timestamp, date, total, wrong, percent_wrong, duration_min) VALUES (?, ?, ?, ?, ?, ?)",
                (
                    end_time.strftime("%Y-%m-%d %H:%M:%S"),
                    end_time.strftime("%Y-%m-%d"),
                    self.total_questions,
                    self.wrong_count,
                    round(wrong_percent, 1),
                    round(duration, 1)
                )
            )

            conn.commit()
            conn.close()
        except Exception as e:
            print("Ошибка сохранения статистики:", e)

    def show_stats_graph(self):
        """Отображает график процентов неправильных ответов по тренировкам из базы данных"""
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            cursor.execute("SELECT timestamp, percent_wrong FROM statistics ORDER BY timestamp")
            rows = cursor.fetchall()
            conn.close()
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка чтения статистики из базы данных: {e}")
            return

        if not rows:
            messagebox.showinfo("Статистика", "Нет данных для отображения.")
            return

        # Собираем данные
        dates = [row[0] for row in rows]
        percents = [row[1] for row in rows]

        # Построение графика
        fig, ax = plt.subplots(figsize=(8, 5))
        ax.plot(dates, percents, marker='o', linestyle='-', color='red')
        ax.set_title("Процент неправильных ответов по тренировкам")
        ax.set_xlabel("Дата")
        ax.set_ylabel("Процент ошибок (%)")
        ax.grid(True)
        plt.xticks(rotation=45)

        # Отображаем график в Tkinter
        graph_window = tk.Toplevel(self.root)
        graph_window.title("График статистики")
        graph_window.geometry("800x600")

        canvas = FigureCanvasTkAgg(fig, master=graph_window)
        canvas.draw()
        canvas.get_tk_widget().pack(expand=True, fill="both")

        # Кнопка закрытия
        ttk.Button(graph_window, text="Закрыть", command=graph_window.destroy).pack(pady=5)

        # Освобождаем память
        def on_close():
            plt.close(fig)
            graph_window.destroy()

        graph_window.protocol("WM_DELETE_WINDOW", on_close)

    def clear_statistics(self):
        """Очищает всю статистику из базы данных"""
        if messagebox.askyesno("Подтверждение", "Вы уверены, что хотите очистить всю статистику?"):
            try:
                conn = sqlite3.connect(self.db_file)
                cursor = conn.cursor()
                cursor.execute("DELETE FROM statistics")
                conn.commit()
                conn.close()
                messagebox.showinfo("Успех", "Статистика очищена.")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка очистки статистики: {e}")


if __name__ == "__main__":
    app = MultiplicationTrainer()
    app.run()