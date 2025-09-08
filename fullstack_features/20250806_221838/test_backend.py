import pytest
from backend import Task, TaskDB, app
from fastapi.testclient import TestClient

client = TestClient(app)


def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["message"] == "Task Management API"


def test_create_task():
    response = client.post(
        "/tasks",
        json={
            "title": "Test Task",
            "description": "Test Description",
            "completed": False,
        },
    )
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
    create_response = client.post(
        "/tasks",
        json={"title": "Update Test", "description": "Original", "completed": False},
    )
    task_id = create_response.json()["id"]

    # Update it
    response = client.put(
        f"/tasks/{task_id}",
        json={
            "title": "Updated Task",
            "description": "Updated Description",
            "completed": True,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Updated Task"
    assert data["completed"] == True


def test_delete_task():
    # First create a task
    create_response = client.post(
        "/tasks",
        json={
            "title": "Delete Test",
            "description": "To be deleted",
            "completed": False,
        },
    )
    task_id = create_response.json()["id"]

    # Delete it
    response = client.delete(f"/tasks/{task_id}")
    assert response.status_code == 200
    assert response.json()["message"] == "Task deleted successfully"


def test_complete_task():
    # First create a task
    create_response = client.post(
        "/tasks",
        json={
            "title": "Complete Test",
            "description": "To be completed",
            "completed": False,
        },
    )
    task_id = create_response.json()["id"]

    # Complete it
    response = client.patch(f"/tasks/{task_id}/complete")
    assert response.status_code == 200
    assert response.json()["message"] == "Task marked as complete"
