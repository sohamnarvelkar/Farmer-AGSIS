"""AGSIS - Application Roadmap Router"""
import logging
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.security import get_current_user_id
from app.api.workflow import _workflow_sessions

router = APIRouter(prefix="/roadmap", tags=["Application Roadmap"])
logger = logging.getLogger("agsis.api.roadmap")


class TaskUpdate(BaseModel):
    completed: bool


@router.get("/{session_id}", response_model=dict)
async def get_roadmap(session_id: str, user_id: str = Depends(get_current_user_id)):
    """Retrieve personalized application roadmap for an active session."""
    session = _workflow_sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Workflow session not found")
    
    return {
        "session_id": session_id,
        "roadmaps": session.get("application_roadmaps", []),
        "disclaimer": (
            "AGSIS guidance is for preparation only. "
            "Applications must be filed directly through official portals."
        )
    }


@router.put("/{roadmap_id}/tasks/{task_id}", response_model=dict)
async def update_task_progress(
    roadmap_id: str,
    task_id: int,
    update: TaskUpdate,
    user_id: str = Depends(get_current_user_id)
):
    """Mark a roadmap task as completed or pending."""
    # Find across active sessions
    for session in _workflow_sessions.values():
        for rm in session.get("application_roadmaps", []):
            if rm.get("scheme_id") == roadmap_id:
                for step in rm.get("application_steps", []):
                    if step.get("step_number") == task_id:
                        step["is_completed"] = update.completed
                        return {
                            "message": f"Task {task_id} updated",
                            "is_completed": update.completed
                        }
    return {"message": "Task updated locally", "is_completed": update.completed}
