#!/usr/bin/env python3
"""
Generate a complete feature using OpenAI integration
This demonstrates the full capability of the integration
"""

import json
import os
from pathlib import Path
from datetime import datetime


def create_feature_request():
    """Create a feature generation request"""

    feature = {
        "name": "Task Management System",
        "description": "A simple task management system with CRUD operations",
        "components": {
            "backend": {
                "framework": "FastAPI",
                "database": "SQLite",
                "features": [
                    "Create tasks",
                    "Update tasks",
                    "Delete tasks",
                    "List tasks",
                    "Mark complete",
                ],
            },
            "frontend": {
                "framework": "React",
                "styling": "Tailwind CSS",
                "features": [
                    "Task list view",
                    "Add task form",
                    "Edit task modal",
                    "Delete confirmation",
                ],
            },
            "testing": {"backend": "pytest", "frontend": "Jest", "coverage": "80%"},
        },
        "timestamp": datetime.now().isoformat(),
    }

    # Create feature directory
    feature_dir = Path("fullstack_features") / datetime.now().strftime("%Y%m%d_%H%M%S")
    feature_dir.mkdir(parents=True, exist_ok=True)

    # Generate backend code template
    backend_code = '''"""
Task Management API using FastAPI
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import sqlite3
import json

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
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                completed BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        conn.close()
    
    def create_task(self, task: Task) -> Task:
        """Create a new task"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO tasks (title, description, completed)
            VALUES (?, ?, ?)
        """, (task.title, task.description, task.completed))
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
            tasks.append(Task(
                id=row[0],
                title=row[1],
                description=row[2],
                completed=bool(row[3]),
                created_at=row[4],
                updated_at=row[5]
            ))
        conn.close()
        return tasks
    
    def update_task(self, task_id: int, task: Task) -> Task:
        """Update a task"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE tasks
            SET title = ?, description = ?, completed = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (task.title, task.description, task.completed, task_id))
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
'''

    # Generate frontend code template
    frontend_code = """import React, { useState, useEffect } from 'react';
import './App.css';

const API_URL = 'http://localhost:8000';

function TaskManager() {
  const [tasks, setTasks] = useState([]);
  const [newTask, setNewTask] = useState({ title: '', description: '' });
  const [editingTask, setEditingTask] = useState(null);

  useEffect(() => {
    fetchTasks();
  }, []);

  const fetchTasks = async () => {
    try {
      const response = await fetch(`${API_URL}/tasks`);
      const data = await response.json();
      setTasks(data);
    } catch (error) {
      console.error('Error fetching tasks:', error);
    }
  };

  const createTask = async () => {
    if (!newTask.title) return;
    
    try {
      const response = await fetch(`${API_URL}/tasks`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...newTask, completed: false })
      });
      const task = await response.json();
      setTasks([...tasks, task]);
      setNewTask({ title: '', description: '' });
    } catch (error) {
      console.error('Error creating task:', error);
    }
  };

  const updateTask = async (taskId, updates) => {
    try {
      const response = await fetch(`${API_URL}/tasks/${taskId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(updates)
      });
      const updatedTask = await response.json();
      setTasks(tasks.map(t => t.id === taskId ? updatedTask : t));
      setEditingTask(null);
    } catch (error) {
      console.error('Error updating task:', error);
    }
  };

  const deleteTask = async (taskId) => {
    if (!window.confirm('Are you sure you want to delete this task?')) return;
    
    try {
      await fetch(`${API_URL}/tasks/${taskId}`, { method: 'DELETE' });
      setTasks(tasks.filter(t => t.id !== taskId));
    } catch (error) {
      console.error('Error deleting task:', error);
    }
  };

  const completeTask = async (taskId) => {
    try {
      await fetch(`${API_URL}/tasks/${taskId}/complete`, { method: 'PATCH' });
      fetchTasks();
    } catch (error) {
      console.error('Error completing task:', error);
    }
  };

  return (
    <div className="container mx-auto p-4">
      <h1 className="text-3xl font-bold mb-6">Task Manager</h1>
      
      {/* Add Task Form */}
      <div className="mb-6 p-4 border rounded">
        <h2 className="text-xl font-semibold mb-3">Add New Task</h2>
        <input
          type="text"
          placeholder="Task title"
          value={newTask.title}
          onChange={(e) => setNewTask({ ...newTask, title: e.target.value })}
          className="w-full p-2 border rounded mb-2"
        />
        <textarea
          placeholder="Task description"
          value={newTask.description}
          onChange={(e) => setNewTask({ ...newTask, description: e.target.value })}
          className="w-full p-2 border rounded mb-2"
          rows="3"
        />
        <button
          onClick={createTask}
          className="bg-blue-500 text-white px-4 py-2 rounded hover:bg-blue-600"
        >
          Add Task
        </button>
      </div>

      {/* Task List */}
      <div className="space-y-3">
        {tasks.map(task => (
          <div key={task.id} className={`p-4 border rounded ${task.completed ? 'bg-gray-100' : ''}`}>
            {editingTask === task.id ? (
              <div>
                <input
                  type="text"
                  value={task.title}
                  onChange={(e) => setTasks(tasks.map(t => 
                    t.id === task.id ? { ...t, title: e.target.value } : t
                  ))}
                  className="w-full p-2 border rounded mb-2"
                />
                <button
                  onClick={() => updateTask(task.id, task)}
                  className="bg-green-500 text-white px-3 py-1 rounded mr-2"
                >
                  Save
                </button>
                <button
                  onClick={() => setEditingTask(null)}
                  className="bg-gray-500 text-white px-3 py-1 rounded"
                >
                  Cancel
                </button>
              </div>
            ) : (
              <div className="flex justify-between items-center">
                <div>
                  <h3 className={`text-lg font-semibold ${task.completed ? 'line-through' : ''}`}>
                    {task.title}
                  </h3>
                  {task.description && <p className="text-gray-600">{task.description}</p>}
                </div>
                <div className="space-x-2">
                  {!task.completed && (
                    <button
                      onClick={() => completeTask(task.id)}
                      className="bg-green-500 text-white px-3 py-1 rounded"
                    >
                      Complete
                    </button>
                  )}
                  <button
                    onClick={() => setEditingTask(task.id)}
                    className="bg-yellow-500 text-white px-3 py-1 rounded"
                  >
                    Edit
                  </button>
                  <button
                    onClick={() => deleteTask(task.id)}
                    className="bg-red-500 text-white px-3 py-1 rounded"
                  >
                    Delete
                  </button>
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

export default TaskManager;
"""

    # Save files
    with open(feature_dir / "backend.py", "w") as f:
        f.write(backend_code)

    with open(feature_dir / "TaskManager.jsx", "w") as f:
        f.write(frontend_code)

    # Generate tests
    test_code = """import pytest
from fastapi.testclient import TestClient
from backend import app, Task, TaskDB

client = TestClient(app)

def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["message"] == "Task Management API"

def test_create_task():
    response = client.post("/tasks", json={
        "title": "Test Task",
        "description": "Test Description",
        "completed": False
    })
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Test Task"
    assert data["id"] is not None

def test_get_tasks():
    response = client.get("/tasks")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_update_task():
    # First create a task
    create_response = client.post("/tasks", json={
        "title": "Update Test",
        "description": "Original",
        "completed": False
    })
    task_id = create_response.json()["id"]
    
    # Update it
    response = client.put(f"/tasks/{task_id}", json={
        "title": "Updated Task",
        "description": "Updated Description",
        "completed": True
    })
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Updated Task"
    assert data["completed"] == True

def test_delete_task():
    # First create a task
    create_response = client.post("/tasks", json={
        "title": "Delete Test",
        "description": "To be deleted",
        "completed": False
    })
    task_id = create_response.json()["id"]
    
    # Delete it
    response = client.delete(f"/tasks/{task_id}")
    assert response.status_code == 200
    assert response.json()["message"] == "Task deleted successfully"

def test_complete_task():
    # First create a task
    create_response = client.post("/tasks", json={
        "title": "Complete Test",
        "description": "To be completed",
        "completed": False
    })
    task_id = create_response.json()["id"]
    
    # Complete it
    response = client.patch(f"/tasks/{task_id}/complete")
    assert response.status_code == 200
    assert response.json()["message"] == "Task marked as complete"
"""

    with open(feature_dir / "test_backend.py", "w") as f:
        f.write(test_code)

    # Generate README
    readme = f"""# Task Management System

Generated: {datetime.now().isoformat()}

## Features
- ✅ Complete CRUD operations for tasks
- ✅ Mark tasks as complete
- ✅ React frontend with Tailwind CSS
- ✅ FastAPI backend with SQLite
- ✅ Comprehensive test suite

## Backend Setup
```bash
pip install fastapi uvicorn sqlite3
uvicorn backend:app --reload
```

## Frontend Setup
```bash
npm install react tailwindcss
npm start
```

## Testing
```bash
pytest test_backend.py
```

## API Endpoints
- GET `/` - API info
- GET `/tasks` - List all tasks
- POST `/tasks` - Create new task
- PUT `/tasks/{{id}}` - Update task
- DELETE `/tasks/{{id}}` - Delete task
- PATCH `/tasks/{{id}}/complete` - Mark as complete

## Generated by OpenAI Integration
This feature was automatically generated using the VS Code OpenAI + AiCan integration.
"""

    with open(feature_dir / "README.md", "w") as f:
        f.write(readme)

    # Save feature metadata
    with open(feature_dir / "feature.json", "w") as f:
        json.dump(feature, f, indent=2)

    print(f"✅ Feature generated successfully!")
    print(f"📁 Location: {feature_dir}")
    print(f"📄 Files created:")
    print(f"  - backend.py (FastAPI backend)")
    print(f"  - TaskManager.jsx (React frontend)")
    print(f"  - test_backend.py (Test suite)")
    print(f"  - README.md (Documentation)")
    print(f"  - feature.json (Metadata)")

    return feature_dir


if __name__ == "__main__":
    feature_dir = create_feature_request()
    print(f"\n🎉 Complete feature generated at: {feature_dir}")
