"""Bot API endpoints for orbit-pilot-145.

This module provides REST endpoints for bot task execution and control.
"""

from pydantic import BaseModel, Field
from datetime import datetime

from fastapi import APIRouter, HTTPException

from vm.engine import VMEngine


class BotTaskRequest(BaseModel):
    """Request model for running a bot task."""

    task_id: str = Field(..., description="Identifier for the task to execute")
    priority: int = Field(
        1, ge=1, le=10, description="Task priority (1-10, default 1)"
    )
    timeout: int = Field(
        30, gt=0, description="Maximum execution time in seconds (default 30)"
    )


class BotTaskResponse(BaseModel):
    """Response model for bot task execution."""

    status: str
    task_id: str
    priority: int
    timeout: int
    message: str
    submitted_at: str


router = APIRouter(prefix="/bot", tags=["bot"])

# Registry mapping task_id -> VMEngine instance for status tracking
_vm_registry: dict = {}


@router.post("/run", response_model=BotTaskResponse, summary="Run a bot task")
async def run_bot_task(request: BotTaskRequest) -> BotTaskResponse:
    """Execute a bot task.

    Args:
        request: BotTaskRequest containing task_id, priority, and timeout.

    Returns:
        BotTaskResponse with execution status.

    Raises:
        HTTPException: If task_id is empty or invalid.
    """
    if not request.task_id or not request.task_id.strip():
        raise HTTPException(
            status_code=400,
            detail="task_id must be a non-empty string",
        )

    # Integrate with VM engine: create and start a VM for this task
    vm = VMEngine(config={"name": request.task_id})
    vm.start()
    _vm_registry[request.task_id] = vm

    return BotTaskResponse(
        status="queued",
        task_id=request.task_id,
        priority=request.priority,
        timeout=request.timeout,
        message="Bot task queued for execution",
        submitted_at=datetime.now().isoformat(),
    )


@router.get("/status/{task_id}", response_model=dict, summary="Check bot task status")
async def check_bot_status(task_id: str) -> dict:
    """Check the status of a bot task.

    Args:
        task_id: Identifier for the task to check.

    Returns:
        dict with current task status.

    Raises:
        HTTPException: If task_id is empty or not found.
    """
    if not task_id or not task_id.strip():
        raise HTTPException(
            status_code=400,
            detail="task_id must be a non-empty string",
        )

    # Check VM status if this task has been registered
    if task_id in _vm_registry:
        vm = _vm_registry[task_id]
        status = vm.get_status()
        return {
            "task_id": task_id,
            "status": status["state"],
            "progress": 0,
            "message": "Task status check via VM engine",
            "config": status.get("config"),
        }

    # Default status for unknown tasks
    return {
        "task_id": task_id,
        "status": "pending",
        "progress": 0,
        "message": "Task status check pending",
    }
