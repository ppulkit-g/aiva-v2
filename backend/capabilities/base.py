from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession


@dataclass
class CapabilityBundle:
    toolsets: list[Any] = field(default_factory=list)
    prompt_addendum: str = ""


class CapabilityProvider(ABC):
    capability_id: str

    @abstractmethod
    async def build(self, user_id: str, db: AsyncSession) -> CapabilityBundle:
        """Return MCP toolsets and prompt instructions for this user."""