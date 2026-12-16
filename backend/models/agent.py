from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import Boolean, DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from backend.core.database import Base


class AgentManifest(Base):
    __tablename__ = "agent_manifests"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)  # e.g., "chief-of-staff", "byoa-onboarding"
    owner_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(128))
    description: Mapped[str] = mapped_column(Text, default="")
    modality: Mapped[str] = mapped_column(String(32), default="audio")  # "audio" | "video_screenshare"
    voice: Mapped[str] = mapped_column(String(32), default="Puck")
    system_prompt: Mapped[str] = mapped_column(Text)
    capabilities: Mapped[list[str]] = mapped_column(JSON, default=list)  # e.g., ["gmail_mcp", "livekit_docs_mcp"]
    adk_workflow_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )