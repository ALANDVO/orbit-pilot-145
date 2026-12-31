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





def test_check_bot_status_with_registered_vm():
    """Test GET /bot/status/{task_id} returns status with config for registered VM."""
    from api.bot import router, _vm_registry
    from vm.engine import VMEngine
    
    client = TestClient(app)
    
    # First, register a VM by running a task
    vm = VMEngine(config={'name': 'test-vm-for-status', 'memory_mb': 256, 'cpu_count': 1})
    vm.start()
    _vm_registry['registered-task'] = vm
    
    response = client.get('/bot/status/registered-task')
    assert response.status_code == 200
    data = response.json()
    assert data['task_id'] == 'registered-task'
    assert data['status'] == 'running'
    assert data['config'] == {'name': 'test-vm-for-status', 'memory_mb': 256, 'cpu_count': 1}
    assert data['progress'] == 0
    assert data['message'] == 'Task status check via VM engine'


def test_check_bot_status_with_registered_vm_stopped():
    """Test GET /bot/status/{task_id} returns status after VM is stopped."""
    from api.bot import router, _vm_registry
    from vm.engine import VMEngine
    
    client = TestClient(app)
    
    # First, register a VM by running a task, then stop it
    vm = VMEngine(config={'name': 'test-vm-stopped', 'memory_mb': 512, 'cpu_count': 2})
    vm.start()
    vm.stop()
    _vm_registry['registered-task-stopped'] = vm
    
    response = client.get('/bot/status/registered-task-stopped')
    assert response.status_code == 200
    data = response.json()
    assert data['task_id'] == 'registered-task-stopped'
    assert data['status'] == 'stopped'
    assert data['config'] == {'name': 'test-vm-stopped', 'memory_mb': 512, 'cpu_count': 2}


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
