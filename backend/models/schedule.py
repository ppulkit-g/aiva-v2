from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from backend.core.database import Base


class ScheduledCall(Base):
    __tablename__ = "scheduled_calls"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    agent_id: Mapped[str] = mapped_column(ForeignKey("agent_manifests.id", ondelete="CASCADE"))
    device_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    repeat: Mapped[str] = mapped_column(String(16), default="once")  # "once" | "daily"
    run_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    time_of_day: Mapped[Optional[str]] = mapped_column(String(5), nullable=True)  # "HH:MM"
    reason: Mapped[str] = mapped_column(String(255), default="Scheduled check-in")
    last_run_date: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)  # "YYYY-MM-DD"
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )