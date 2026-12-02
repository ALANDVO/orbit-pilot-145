import sys
sys.path.insert(0, ".")

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.bot import router, BotTaskRequest


app = FastAPI()
app.include_router(router)


def test_run_bot_task():
    """Test POST /bot/run accepts valid request and returns status."""
    client = TestClient(app)
    response = client.post("/bot/run", json={"task_id": "test-task-001", "priority": 5, "timeout": 60})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "queued"
    assert data["task_id"] == "test-task-001"
    assert data["priority"] == 5
    assert data["timeout"] == 60


def test_run_bot_task_empty_task_id():
    """Test POST /bot/run rejects empty task_id with 400."""
    client = TestClient(app)
    response = client.post("/bot/run", json={"task_id": "", "priority": 5, "timeout": 60})
    assert response.status_code == 400


def test_run_bot_task_priority_too_high():
    """Test POST /bot/run rejects priority > 10 with 422 (Pydantic validation)."""
    client = TestClient(app)
    response = client.post("/bot/run", json={"task_id": "test-task", "priority": 15, "timeout": 60})
    assert response.status_code == 422


def test_run_bot_task_timeout_zero():
    """Test POST /bot/run rejects timeout=0 with 422 (Pydantic validation)."""
    client = TestClient(app)
    response = client.post("/bot/run", json={"task_id": "test-task", "priority": 5, "timeout": 0})
    assert response.status_code == 422


def test_check_bot_status():
    """Test GET /bot/status/{task_id} returns status."""
    client = TestClient(app)
    response = client.get("/bot/status/test-task-002")
    assert response.status_code == 200
    data = response.json()
    assert data["task_id"] == "test-task-002"
    assert data["status"] == "pending"




def test_check_bot_status_empty_task_id():
    """Test GET /bot/status/{task_id} rejects empty task_id with 400."""
    client = TestClient(app)
    response = client.get("/bot/status/%20")
    assert response.status_code == 400


def test_run_bot_task_submitted_at():
    """Test that POST /bot/run includes submitted_at timestamp."""
    client = TestClient(app)
    response = client.post("/bot/run", json={"task_id": "test-task-003", "priority": 5, "timeout": 60})
    assert response.status_code == 200
    data = response.json()
    assert "submitted_at" in data
    # Verify it's a valid ISO format timestamp
    from datetime import datetime
    datetime.fromisoformat(data["submitted_at"])
