from sqlalchemy.ext.asyncio import AsyncSession
from backend.capabilities.base import CapabilityBundle, CapabilityProvider
from backend.capabilities.gmail_mcp import GmailMcpProvider
from backend.capabilities.livekit_docs_mcp import LiveKitDocsMcpProvider

_PROVIDERS: dict[str, CapabilityProvider] = {
    "gmail_mcp": GmailMcpProvider(),
    "livekit_docs_mcp": LiveKitDocsMcpProvider(),
}


async def hydrate_capabilities(
    capability_ids: list[str], user_id: str, db: AsyncSession
) -> CapabilityBundle:
    combined = CapabilityBundle()
    for cap_id in capability_ids:
        provider = _PROVIDERS.get(cap_id)
        if not provider:
            print(f"[CAPABILITY_WARN] Unknown capability '{cap_id}'", flush=True)
            continue
        try:
            bundle = await provider.build(user_id=user_id, db=db)
            combined.toolsets.extend(bundle.toolsets)
            if bundle.prompt_addendum:
                combined.prompt_addendum += bundle.prompt_addendum
        except Exception as exc:
            print(f"[CAPABILITY_ERROR] '{cap_id}' failed: {exc}", flush=True)
    return combined