from livekit.agents import mcp
from sqlalchemy.ext.asyncio import AsyncSession

from backend.capabilities.base import CapabilityBundle, CapabilityProvider
from backend.config import get_settings
from backend.services.oauth_service import OAuthService


class GmailMcpProvider(CapabilityProvider):
    capability_id = "gmail_mcp"

    async def build(self, user_id: str, db: AsyncSession) -> CapabilityBundle:
        settings = get_settings()
        token = await OAuthService(db).get_gmail_access_token(user_id)

        if not token:
            return CapabilityBundle(
                prompt_addendum=(
                    "\n[Gmail]: Gmail is NOT connected for this user. "
                    "Do not claim to read or send emails; ask them to enable Gmail in Integrations."
                )
            )

        gmail_server = mcp.MCPServerHTTP(
            url=settings.gmail_mcp_url,
            transport_type="streamable_http",
            headers={
                "Authorization": f"Bearer {token}",
                "X-Goog-User-Project": settings.google_cloud_project_id,
            },
            allowed_tools=[
                "search_threads",
                "get_thread",
                "get_message",
                "create_draft",
                "send_message",
                "list_drafts",
            ],
        )

        return CapabilityBundle(
            toolsets=[mcp.MCPToolset(id="gmail", mcp_server=gmail_server)],
            prompt_addendum=(
                "\n[Gmail]: The user has authorized Gmail access via MCP. "
                "Use search_threads and get_thread/get_message before answering email questions. "
                "Never invent email content."
            ),
        )