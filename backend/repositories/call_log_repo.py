from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from backend.models.call_log import CallSession, TranscriptTurn


class CallLogRepo:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_session(
        self, session_id: str, user_id: str, agent_id: str, modality: str
    ) -> CallSession:
        session = CallSession(
            id=session_id,
            user_id=user_id,
            agent_id=agent_id,
            modality=modality,
            status="created",
        )
        self.db.add(session)
        await self.db.commit()
        await self.db.refresh(session)
        return session

    async def update_status(
        self,
        session_id: str,
        status: str,
        ended: bool = False,
        summary: Optional[str] = None,
    ) -> None:
        session = await self.db.get(CallSession, session_id)
        if not session:
            return
        session.status = status
        if ended:
            session.ended_at = datetime.now(timezone.utc)
        if summary is not None:
            session.summary = summary
        await self.db.commit()

    async def add_turn(
        self,
        session_id: str,
        role: str,
        content: str,
        metadata: Optional[dict] = None,
    ) -> TranscriptTurn:
        turn = TranscriptTurn(
            session_id=session_id,
            role=role,
            content=content,
            metadata_json=metadata,
        )
        self.db.add(turn)
        await self.db.commit()
        await self.db.refresh(turn)
        return turn

    async def list_user_sessions(
        self, user_id: str, limit: int = 30
    ) -> list[CallSession]:
        stmt = (
            select(CallSession)
            .where(CallSession.user_id == user_id)
            .order_by(CallSession.started_at.desc())
            .limit(limit)
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def get_session_with_turns(
        self, session_id: str, user_id: str
    ) -> Optional[CallSession]:
        stmt = (
            select(CallSession)
            .options(selectinload(CallSession.turns))
            .where(CallSession.id == session_id, CallSession.user_id == user_id)
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()