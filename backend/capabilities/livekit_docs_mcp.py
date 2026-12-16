from livekit.agents import mcp
from sqlalchemy.ext.asyncio import AsyncSession

from backend.capabilities.base import CapabilityBundle, CapabilityProvider
from backend.config import get_settings


class LiveKitDocsMcpProvider(CapabilityProvider):
    capability_id = "livekit_docs_mcp"

    async def build(self, user_id: str, db: AsyncSession) -> CapabilityBundle:
        settings = get_settings()
        server = mcp.MCPServerHTTP(url=settings.livekit_docs_mcp_url)
        return CapabilityBundle(
            toolsets=[mcp.MCPToolset(id="livekit-docs", mcp_server=server)],
            prompt_addendum="\n[LiveKit Docs]: Use livekit-docs MCP when answering LiveKit API questions.",
        )