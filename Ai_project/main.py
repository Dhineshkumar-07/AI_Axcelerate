import os
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Task:
    def __init__(self, tid, title, priority, date, status="Pending"):
        self.tid = tid
        self.title = title
        self.priority = priority
        self.date = date
        self.status = status


class TodoManager:
    def __init__(self):
        password = os.getenv("MYSQL_PASSWORD")
        if not password:
            raise ValueError("MYSQL_PASSWORD is missing. Add it to your .env file.")

        self.db = mysql.connector.connect(
            host=os.getenv("MYSQL_HOST", "localhost"),
            port=int(os.getenv("MYSQL_PORT", "3306")),
            user=os.getenv("MYSQL_USER", "root"),
            password=password,
            database=os.getenv("MYSQL_DATABASE", "tododb")
        )
        self.cursor = self.db.cursor()
        self.create_table()
        self.import_tasks_txt()
        self.count = self.get_next_count()

    def create_table(self):
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                tid VARCHAR(10) PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                priority VARCHAR(20),
                due_date VARCHAR(20),
                status VARCHAR(20) DEFAULT 'Pending'
            )
        """)
        self.db.commit()

    def import_tasks_txt(self):
        tasks_file = BASE_DIR / "tasks.txt"
        try:
            with tasks_file.open("r", encoding="utf-8") as file:
                for line in file:
                    data = line.strip().split("|")
                    if len(data) == 5:
                        self.cursor.execute("""
                            INSERT IGNORE INTO tasks
                            (tid, title, priority, due_date, status)
                            VALUES (%s, %s, %s, %s, %s)
                        """, tuple(data))
            self.db.commit()
        except FileNotFoundError:
            print("tasks.txt not found; MySQL will be used for new tasks.")

    def get_next_count(self):
        self.cursor.execute("SELECT tid FROM tasks")
        ids = self.cursor.fetchall()
        highest = 0
        for (tid,) in ids:
            try:
                highest = max(highest, int(tid[1:]))
            except (ValueError, TypeError):
                pass
        return highest + 1

    def add_task(self):
        title = input("Enter task: ")
        priority = input("Enter priority (High/Medium/Low): ")
        date = input("Enter due date (DD-MM-YYYY): ")
        tid = "T" + str(self.count).zfill(3)
        self.cursor.execute("""
            INSERT INTO tasks (tid, title, priority, due_date, status)
            VALUES (%s, %s, %s, %s, %s)
        """, (tid, title, priority, date, "Pending"))
        self.db.commit()
        self.count += 1
        print("Task added successfully!")

    def display_tasks(self):
        self.cursor.execute(
            "SELECT tid, title, priority, due_date, status FROM tasks ORDER BY tid"
        )
        rows = self.cursor.fetchall()
        if not rows:
            print("No tasks available!")
            return
        for row in rows:
            print(" | ".join(str(value) for value in row))

    def complete_task(self):
        tid = input("Enter task ID: ")
        self.cursor.execute("UPDATE tasks SET status='Completed' WHERE tid=%s", (tid,))
        self.db.commit()
        print("Task completed!" if self.cursor.rowcount else "Task not found!")

    def delete_task(self):
        tid = input("Enter task ID: ")
        self.cursor.execute("DELETE FROM tasks WHERE tid=%s", (tid,))
        self.db.commit()
        print("Task deleted!" if self.cursor.rowcount else "Task not found!")

    def summary(self):
        self.cursor.execute("""
            SELECT COUNT(*), SUM(status='Completed'), SUM(status='Pending')
            FROM tasks
        """)
        total, completed, pending = self.cursor.fetchone()
        print("Total tasks:", total or 0)
        print("Completed:", completed or 0)
        print("Pending:", pending or 0)

    def edit_task(self):
        tid = input("Enter task ID: ")
        field = input("Enter edit name (date/priority): ").lower()
        if field == "date":
            value = input("Enter new due date (DD-MM-YYYY): ")
            column = "due_date"
        elif field == "priority":
            value = input("Enter new priority (High/Medium/Low): ")
            column = "priority"
        else:
            print("Invalid edit field!")
            return

        self.cursor.execute(
            f"UPDATE tasks SET {column}=%s WHERE tid=%s", (value, tid)
        )
        self.db.commit()
        print("Task updated!" if self.cursor.rowcount else "Task not found!")

    def menu(self):
        while True:
            print("\n--- TO-DO LIST MANAGER ---")
            print("1. Add Task")
            print("2. Display Tasks")
            print("3. Complete Task")
            print("4. Delete Task")
            print("5. Summary")
            print("6. Edit Task")
            print("0. Exit")
            choice = input("Enter choice: ")
            if choice == "1":
                self.add_task()
            elif choice == "2":
                self.display_tasks()
            elif choice == "3":
                self.complete_task()
            elif choice == "4":
                self.delete_task()
            elif choice == "5":
                self.summary()
            elif choice == "6":
                self.edit_task()
            elif choice == "0":
                print("Thank you!")
                break
            else:
                print("Invalid choice!")

    def close(self):
        self.cursor.close()
        self.db.close()


if __name__ == "__main__":
    obj = TodoManager()
    try:
        obj.menu()
    finally:
        obj.close()
