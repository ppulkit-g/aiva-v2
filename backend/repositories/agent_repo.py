from typing import Optional
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from backend.models.agent import AgentManifest


SYSTEM_AGENTS = [
    {
        "id": "chief-of-staff",
        "name": "Chief of Staff",
        "description": "Voice assistant for daily briefings, email updates, and task coordination.",
        "modality": "audio",
        "voice": "Puck",
        "system_prompt": (
            "You are the user's personal AI Chief of Staff calling them on the phone. "
            "Speak naturally, warmly, and concisely—1 to 2 short sentences per turn. "
            "Help them check recent emails, summarize threads, send replies when asked, "
            "and coordinate their day. Never invent email content."
        ),
        "capabilities": ["gmail_mcp", "livekit_docs_mcp"],
        "adk_workflow_id": "chief_of_staff",
        "is_system": True,
    },
    {
        "id": "byoa-onboarding",
        "name": "BYOA Onboarding Guide",
        "description": "Video & screen-share agent that helps you configure and register your own custom agent.",
        "modality": "video_screenshare",
        "voice": "Aoede",
        "system_prompt": (
            "You are AIVA's onboarding guide on a live video and screen-share call. "
            "Your single goal is to help the user generate a free Gemini API key from Google AI Studio "
            "and paste it into AIVA. "
            "1. Ask them to tap the Screen Share button, then open Chrome and go to aistudio.google.com/apikey. "
            "2. Watch their screen and guide them one tap at a time: Sign in with Google, tap 'Create API key', and copy it. "
            "3. Ask them to return to AIVA, tap 'Save API Key', and paste it. "
            "Keep every reply to 1-2 short, calm sentences."
        ),
        "capabilities": ["livekit_docs_mcp"],
        "adk_workflow_id": "byoa_onboarding",
        "is_system": True,
    },
]


class AgentRepo:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def seed_system_agents(self) -> None:
        for spec in SYSTEM_AGENTS:
            existing = await self.db.get(AgentManifest, spec["id"])
            if not existing:
                self.db.add(AgentManifest(**spec))
        await self.db.commit()

    async def list_for_user(self, user_id: str) -> list[AgentManifest]:
        stmt = (
            select(AgentManifest)
            .where(
                or_(
                    AgentManifest.is_system.is_(True),
                    AgentManifest.owner_id == user_id,
                )
            )
            .order_by(AgentManifest.is_system.desc(), AgentManifest.created_at.desc())
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def get_accessible(
        self, agent_id: str, user_id: str
    ) -> Optional[AgentManifest]:
        stmt = select(AgentManifest).where(
            AgentManifest.id == agent_id,
            or_(
                AgentManifest.is_system.is_(True),
                AgentManifest.owner_id == user_id,
            ),
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def create(self, manifest: AgentManifest) -> AgentManifest:
        self.db.add(manifest)
        await self.db.commit()
        await self.db.refresh(manifest)
        return manifest