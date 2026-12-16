from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.auth import get_current_user
from backend.core.database import get_db
from backend.models.user import User
from backend.repositories.call_log_repo import CallLogRepo
from backend.services.call_service import CallService

router = APIRouter(prefix="/calls", tags=["calls"])


class StartCallRequest(BaseModel):
    agent_id: str = "chief-of-staff"


class RingNowRequest(BaseModel):
    agent_id: str = "chief-of-staff"
    device_id: Optional[str] = None
    reason: str = "Immediate check-in"


@router.post("/start")
async def start_call(
    payload: StartCallRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await CallService(db).start_call(user_id=user.id, agent_id=payload.agent_id)


@router.post("/ring-now")
async def ring_now(
    payload: RingNowRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await CallService(db).ring_user(
        user_id=user.id,
        agent_id=payload.agent_id,
        device_id=payload.device_id,
        reason=payload.reason,
    )


@router.get("/history")
async def list_call_history(
    limit: int = 30,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    sessions = await CallLogRepo(db).list_user_sessions(user.id, limit=limit)
    return [
        {
            "session_id": s.id,
            "agent_id": s.agent_id,
            "modality": s.modality,
            "status": s.status,
            "started_at": s.started_at.isoformat(),
            "ended_at": s.ended_at.isoformat() if s.ended_at else None,
            "summary": s.summary,
        }
        for s in sessions
    ]


@router.get("/{session_id}")
async def get_call_transcript(
    session_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    session = await CallLogRepo(db).get_session_with_turns(session_id, user.id)
    if not session:
        raise HTTPException(status_code=404, detail="Call session not found")
    return {
        "session_id": session.id,
        "agent_id": session.agent_id,
        "modality": session.modality,
        "status": session.status,
        "started_at": session.started_at.isoformat(),
        "ended_at": session.ended_at.isoformat() if session.ended_at else None,
        "summary": session.summary,
        "turns": [
            {
                "id": t.id,
                "role": t.role,
                "content": t.content,
                "metadata": t.metadata_json,
                "created_at": t.created_at.isoformat(),
            }
            for t in session.turns
        ],
    }