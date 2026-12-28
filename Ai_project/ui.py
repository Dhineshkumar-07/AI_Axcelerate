
import gradio as gr
from main import TodoManager

todo = TodoManager()


def fetch_tasks():
    todo.cursor.execute(
        "SELECT tid, title, priority, due_date, status "
        "FROM tasks ORDER BY tid"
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

    return f"Task {task_id} added successfully!", fetch_tasks()


def complete_task(task_id):
    task_id = (task_id or "").strip().upper()

    if not task_id:
        return "Enter a Task ID.", fetch_tasks()

    todo.cursor.execute(
        "UPDATE tasks SET status='Completed' WHERE tid=%s",
        (task_id,),
    )

    changed = todo.cursor.rowcount
    todo.db.commit()

    if changed:
        message = "Task completed successfully!"
    else:
        message = "Task ID not found."

    return message, fetch_tasks()


def delete_task(task_id):
    task_id = (task_id or "").strip().upper()

    if not task_id:
        return "Enter a Task ID.", fetch_tasks()

    todo.cursor.execute(
        "DELETE FROM tasks WHERE tid=%s",
        (task_id,),
    )

    changed = todo.cursor.rowcount
    todo.db.commit()

    if changed:
        message = "Task deleted successfully!"
    else:
        message = "Task ID not found."

    return message, fetch_tasks()


def edit_task(task_id, field, new_value):
    task_id = (task_id or "").strip().upper()
    new_value = (new_value or "").strip()

    if not task_id or not new_value:
        return "Enter Task ID and new value.", fetch_tasks()

    if field == "Priority":
        if new_value not in ["High", "Medium", "Low"]:
            return "Choose High, Medium, or Low priority.", fetch_tasks()

        column = "priority"

    elif field == "Due Date":
        column = "due_date"

    else:
        return "Invalid field selected.", fetch_tasks()

    todo.cursor.execute(
        f"UPDATE tasks SET {column}=%s WHERE tid=%s",
        (new_value, task_id),
    )

    changed = todo.cursor.rowcount
    todo.db.commit()

    if changed:
        message = "Task updated successfully!"
    else:
        message = "Task ID not found."

    return message, fetch_tasks()


def get_pending_tasks():
    todo.cursor.execute(
        "SELECT tid, title, due_date FROM tasks "
        "WHERE status='Pending' ORDER BY tid"
    )

    tasks = list(todo.cursor.fetchall())

    return gr.update(value=tasks, visible=True)


def get_completed_tasks():
    todo.cursor.execute(
        "SELECT tid, title, due_date FROM tasks "
        "WHERE status='Completed' ORDER BY tid"
    )

    tasks = list(todo.cursor.fetchall())

    return gr.update(value=tasks, visible=True)


with gr.Blocks(
    title="To-Do List Manager",
    css="footer { display: none !important; }"
) as app:

    gr.Markdown("# To-Do List Manager")
    gr.Markdown("Python + MySQL + Gradio")

    tasks_table = gr.Dataframe(
        headers=["Task ID", "Task", "Priority", "Due Date", "Status"],
        datatype=["str", "str", "str", "str", "str"],
        value=fetch_tasks(),
        interactive=False,
        label="Tasks",
    )

    status_message = gr.Textbox(
        label="Message",
        interactive=False,
    )

    refresh_button = gr.Button("Refresh Tasks")

    refresh_button.click(
        fetch_tasks,
        outputs=tasks_table,
    )

    gr.Markdown("## Add Task")

    with gr.Row():
        task_title = gr.Textbox(
            label="Task Title",
            placeholder="Enter task",
        )

        task_priority = gr.Dropdown(
            choices=["High", "Medium", "Low"],
            value="Medium",
            label="Priority",
        )

        task_date = gr.Textbox(
            label="Due Date (DD-MM-YYYY)",
            placeholder="29-12-2026",
        )

    add_button = gr.Button("Add Task", variant="primary")

    add_button.click(
        add_task,
        inputs=[task_title, task_priority, task_date],
        outputs=[status_message, tasks_table],
    )

    gr.Markdown("## Manage Task")

    with gr.Row():
        manage_task_id = gr.Textbox(
            label="Task ID",
            placeholder="T001",
        )

        complete_button = gr.Button("Complete Task")

        delete_button = gr.Button(
            "Delete Task",
            variant="stop",
        )

    complete_button.click(
        complete_task,
        inputs=manage_task_id,
        outputs=[status_message, tasks_table],
    )

    delete_button.click(
        delete_task,
        inputs=manage_task_id,
        outputs=[status_message, tasks_table],
    )

    gr.Markdown("## Edit Task")

    with gr.Row():
        edit_task_id = gr.Textbox(
            label="Task ID",
            placeholder="T001",
        )

        edit_field = gr.Dropdown(
            choices=["Priority", "Due Date"],
            value="Priority",
            label="Field to Edit",
        )

        edit_value = gr.Textbox(
            label="New Value",
            placeholder="High / Medium / Low or new date",
        )

    edit_button = gr.Button("Update Task")

    edit_button.click(
        edit_task,
        inputs=[edit_task_id, edit_field, edit_value],
        outputs=[status_message, tasks_table],
    )

    gr.Markdown("## Task Summary")

    with gr.Row():
        pending_button = gr.Button("Pending Tasks")
        completed_button = gr.Button("Completed Tasks")

    summary_table = gr.Dataframe(
        headers=["Task ID", "Task", "Due Date"],
        datatype=["str", "str", "str"],
        interactive=False,
        label="Summary",
        visible=False,
    )

    pending_button.click(
        get_pending_tasks,
        outputs=summary_table,
    )

    completed_button.click(
        get_completed_tasks,
        outputs=summary_table,
    )


app.launch()