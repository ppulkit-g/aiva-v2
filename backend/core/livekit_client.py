import json
import uuid
from typing import Optional
from livekit import api
from backend.config import get_settings

WORKER_AGENT_NAME = "aiva-worker"


async def create_call_room(
    user_id: str,
    agent_id: str,
    modality: str,
    pre_call_context: Optional[str] = None,
) -> dict:
    settings = get_settings()
    room_name = f"aiva-{uuid.uuid4().hex[:12]}"
    api_secret = settings.livekit_api_secret.get_secret_value()

    metadata = json.dumps(
        {
            "session_id": room_name,
            "user_id": user_id,
            "agent_id": agent_id,
            "modality": modality,
            "pre_call_context": pre_call_context or "",
        }
    )

    lk_api = api.LiveKitAPI(
        settings.livekit_internal_url,
        settings.livekit_api_key,
        api_secret,
    )
    try:
        await lk_api.room.create_room(
            api.CreateRoomRequest(
                name=room_name,
                empty_timeout=600,
                max_participants=3,
                metadata=metadata,
            )
        )
        await lk_api.agent_dispatch.create_dispatch(
            api.CreateAgentDispatchRequest(
                agent_name=WORKER_AGENT_NAME,
                room=room_name,
            )
        )
    finally:
        await lk_api.aclose()

    token = (
        api.AccessToken(settings.livekit_api_key, api_secret)
        .with_identity(user_id)
        .with_name("User")
        .with_grants(
            api.VideoGrants(
                room_join=True,
                room=room_name,
                can_publish=True,
                can_subscribe=True,
                can_publish_data=True,
            )
        )
        .to_jwt()
    )

    return {
        "session_id": room_name,
        "room_name": room_name,
        "server_url": settings.livekit_public_url,
        "token": token,
        "modality": modality,
    }