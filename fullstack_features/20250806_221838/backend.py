"""
Task Management API using FastAPI
"""

import json
import sqlite3
from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Task Management API")


class Task(BaseModel):
    id: Optional[int] = None
    title: str
    description: Optional[str] = None
    completed: bool = False
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class TaskDB:
    def __init__(self, db_path="tasks.db"):
        self.db_path = db_path
        self.init_db()

    def init_db(self):
        """Initialize the database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                completed BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """
        )
        conn.commit()
        conn.close()

    def create_task(self, task: Task) -> Task:
        """Create a new task"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO tasks (title, description, completed)
            VALUES (?, ?, ?)
        """,
            (task.title, task.description, task.completed),
        )
        task.id = cursor.lastrowid
        conn.commit()
        conn.close()
        return task

    def get_tasks(self) -> List[Task]:
        """Get all tasks"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tasks")
        tasks = []
        for row in cursor.fetchall():
            tasks.append(
                Task(
                    id=row[0],
                    title=row[1],
                    description=row[2],
                    completed=bool(row[3]),
                    created_at=row[4],
                    updated_at=row[5],
                )
            )
        conn.close()
        return tasks

    def update_task(self, task_id: int, task: Task) -> Task:
        """Update a task"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE tasks
            SET title = ?, description = ?, completed = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """,
            (task.title, task.description, task.completed, task_id),
        )
        conn.commit()
        conn.close()
        task.id = task_id
        return task

    def delete_task(self, task_id: int) -> bool:
        """Delete a task"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return deleted


db = TaskDB()


@app.get("/")
def read_root():
    return {"message": "Task Management API", "version": "1.0.0"}


@app.post("/tasks", response_model=Task)
def create_task(task: Task):
    """Create a new task"""
    return db.create_task(task)


@app.get("/tasks", response_model=List[Task])
def get_tasks():
    """Get all tasks"""
    return db.get_tasks()


@app.put("/tasks/{task_id}", response_model=Task)
def update_task(task_id: int, task: Task):
    """Update a task"""
    return db.update_task(task_id, task)


@app.delete("/tasks/{task_id}")
def delete_task(task_id: int):
    """Delete a task"""
    if db.delete_task(task_id):
        return {"message": "Task deleted successfully"}
    raise HTTPException(status_code=404, detail="Task not found")


@app.patch("/tasks/{task_id}/complete")
def complete_task(task_id: int):
    """Mark a task as complete"""
    tasks = db.get_tasks()
    for task in tasks:
        if task.id == task_id:
            task.completed = True
            db.update_task(task_id, task)
            return {"message": "Task marked as complete"}
    raise HTTPException(status_code=404, detail="Task not found")
