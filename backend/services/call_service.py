from typing import Optional
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.fcm import send_incoming_call_push
from backend.core.livekit_client import create_call_room
from backend.repositories.agent_repo import AgentRepo
from backend.repositories.call_log_repo import CallLogRepo
from backend.repositories.user_repo import UserRepo


class CallService:
    def __init__(self, db: AsyncSession) -> None:
        self.agent_repo = AgentRepo(db)
        self.user_repo = UserRepo(db)
        self.call_log_repo = CallLogRepo(db)

    async def start_call(
        self,
        user_id: str,
        agent_id: str = "chief-of-staff",
        pre_call_context: Optional[str] = None,
    ) -> dict:
        agent = await self.agent_repo.get_accessible(agent_id, user_id)
        if not agent:
            raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")

        session_info = await create_call_room(
            user_id=user_id,
            agent_id=agent.id,
            modality=agent.modality,
            pre_call_context=pre_call_context,
        )

        await self.call_log_repo.create_session(
            session_id=session_info["session_id"],
            user_id=user_id,
            agent_id=agent.id,
            modality=agent.modality,
        )

        session_info["agent_name"] = agent.name
        return session_info

    async def ring_user(
        self,
        user_id: str,
        agent_id: str = "chief-of-staff",
        device_id: Optional[str] = None,
        reason: str = "Scheduled check-in",
        pre_call_context: Optional[str] = None,
    ) -> dict:
        device = await self.user_repo.get_target_device(user_id, device_id)
        if not device:
            raise HTTPException(status_code=404, detail="No registered device found")

        session_info = await self.start_call(
            user_id=user_id,
            agent_id=agent_id,
            pre_call_context=pre_call_context,
        )

        fcm_id = send_incoming_call_push(
            fcm_token=device.fcm_token,
            server_url=session_info["server_url"],
            token=session_info["token"],
            room_name=session_info["room_name"],
            caller_name=session_info["agent_name"],
            modality=session_info["modality"],
            reason=reason,
        )

        return {
            "status": "ringing",
            "device_id": device.device_id,
            "fcm_id": fcm_id,
            **session_info,
        }