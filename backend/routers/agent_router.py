import uuid
from typing import Literal, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.auth import get_current_user
from backend.core.database import get_db
from backend.models.agent import AgentManifest
from backend.models.user import User
from backend.repositories.agent_repo import AgentRepo

router = APIRouter(prefix="/agents", tags=["agents"])


class CreateAgentRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=128)
    description: str = ""
    modality: Literal["audio", "video_screenshare"] = "audio"
    voice: str = "Puck"
    system_prompt: str = Field(..., min_length=10)
    capabilities: list[str] = Field(default_factory=list)
    adk_workflow_id: Optional[str] = None


@router.get("")
async def list_agents(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    agents = await AgentRepo(db).list_for_user(user.id)
    return [
        {
            "id": a.id,
            "name": a.name,
            "description": a.description,
            "modality": a.modality,
            "voice": a.voice,
            "capabilities": a.capabilities,
            "adk_workflow_id": a.adk_workflow_id,
            "is_system": a.is_system,
        }
        for a in agents
    ]


@router.post("")
async def create_agent(
    payload: CreateAgentRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    manifest = AgentManifest(
        id=f"byoa-{uuid.uuid4().hex[:8]}",
        owner_id=user.id,
        name=payload.name,
        description=payload.description,
        modality=payload.modality,
        voice=payload.voice,
        system_prompt=payload.system_prompt,
        capabilities=payload.capabilities,
        adk_workflow_id=payload.adk_workflow_id,
        is_system=False,
    )
    created = await AgentRepo(db).create(manifest)
    return {"id": created.id, "name": created.name, "modality": created.modality}


@router.get("/{agent_id}")
async def get_agent(
    agent_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    agent = await AgentRepo(db).get_accessible(agent_id, user.id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return {
        "id": agent.id,
        "name": agent.name,
        "description": agent.description,
        "modality": agent.modality,
        "voice": agent.voice,
        "system_prompt": agent.system_prompt,
        "capabilities": agent.capabilities,
        "adk_workflow_id": agent.adk_workflow_id,
        "is_system": agent.is_system,
    }