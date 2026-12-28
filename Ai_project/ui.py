import gradio as gr
from main import TodoManager

todo = TodoManager()


def show_tasks():
    return todo.get_tasks() if hasattr(todo, "get_tasks") else fetch_tasks()


def fetch_tasks():
    todo.cursor.execute(
        "SELECT tid, title, priority, due_date, status FROM tasks ORDER BY tid"
    )
    return todo.cursor.fetchall()


def add_task(title, priority, due_date):
    title = (title or "").strip()
    due_date = (due_date or "").strip()

    if not title:
        return "Enter a task title.", fetch_tasks()

    task_id = "T" + str(todo.get_next_count()).zfill(3)
    todo.cursor.execute(
        "INSERT INTO tasks (tid, title, priority, due_date, status) "
        "VALUES (%s, %s, %s, %s, %s)",
        (task_id, title, priority, due_date, "Pending"),
    )
    todo.db.commit()
    return f"{task_id} added!", fetch_tasks()


def complete_task(task_id):
    task_id = (task_id or "").strip().upper()
    todo.cursor.execute(
        "UPDATE tasks SET status='Completed' WHERE tid=%s", (task_id,)
    )
    todo.db.commit()
    return ("Task completed!" if todo.cursor.rowcount else "Task ID not found."), fetch_tasks()


def delete_task(task_id):
    task_id = (task_id or "").strip().upper()
    todo.cursor.execute("DELETE FROM tasks WHERE tid=%s", (task_id,))
    todo.db.commit()
    return ("Task deleted!" if todo.cursor.rowcount else "Task ID not found."), fetch_tasks()


def get_summary():
    todo.cursor.execute(
        "SELECT COUNT(*), COALESCE(SUM(status='Completed'), 0), "
        "COALESCE(SUM(status='Pending'), 0) FROM tasks"
    )
    total, completed, pending = todo.cursor.fetchone()
    return f"Total: {total} | Completed: {completed} | Pending: {pending}"


with gr.Blocks(title="Simple To-Do UI") as app:
    gr.Markdown("# To-Do List Manager") 

    tasks_table = gr.Dataframe(
        headers=["ID", "Task", "Priority", "Due Date", "Status"],
        datatype=["str", "str", "str", "str", "str"],
        value=fetch_tasks(),
        interactive=False,
        label="Tasks",
    )
    status_message = gr.Textbox(label="Message", interactive=False)

    with gr.Row():
        task_title = gr.Textbox(label="Task")
        task_priority = gr.Dropdown(
            choices=["High", "Medium", "Low"], value="Medium", label="Priority"
        )
        task_date = gr.Textbox(label="Due date (DD-MM-YYYY)")

    add_button = gr.Button("Add Task", variant="primary")
    add_button.click(
        add_task,
        inputs=[task_title, task_priority, task_date],
        outputs=[status_message, tasks_table],
    )

    with gr.Row():
        task_id = gr.Textbox(label="Task ID (e.g. T001)")
        complete_button = gr.Button("Complete")
        delete_button = gr.Button("Delete", variant="stop")
        refresh_button = gr.Button("Refresh")

    complete_button.click(
        complete_task, inputs=task_id, outputs=[status_message, tasks_table]
    )
    delete_button.click(
        delete_task, inputs=task_id, outputs=[status_message, tasks_table]
    )
    refresh_button.click(fetch_tasks, outputs=tasks_table)

    summary_button = gr.Button("Show Summary")
    summary_text = gr.Textbox(label="Summary", interactive=False)
    summary_button.click(get_summary, outputs=summary_text)


if __name__ == "__main__":
    app.launch()
