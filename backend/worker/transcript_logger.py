from typing import Optional
from backend.core.database import async_session_maker
from backend.repositories.call_log_repo import CallLogRepo


class TranscriptLogger:
    def __init__(self, session_id: str) -> None:
        self.session_id = session_id

    async def mark_status(
        self, status: str, ended: bool = False, summary: Optional[str] = None
    ) -> None:
        async with async_session_maker() as db:
            await CallLogRepo(db).update_status(
                self.session_id, status=status, ended=ended, summary=summary
            )

    async def log_turn(
        self, role: str, content: str, metadata: Optional[dict] = None
    ) -> None:
        if not content or not content.strip():
            return
        async with async_session_maker() as db:
            await CallLogRepo(db).add_turn(
                session_id=self.session_id,
                role=role,
                content=content.strip(),
                metadata=metadata,
            )