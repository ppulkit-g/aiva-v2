import uuid
from google.adk.agents import LlmAgent

from backend.core.database import async_session_maker
from backend.models.agent import AgentManifest
from backend.repositories.agent_repo import AgentRepo


def build_byoa_onboarding_agent(user_id: str) -> LlmAgent:
    async def save_custom_agent(
        name: str,
        description: str,
        system_prompt: str,
        modality: str = "audio",
        voice: str = "Puck",
        capabilities: list[str] | None = None,
    ) -> dict:
        """Validate and save a new Bring-Your-Own-Agent (BYOA) manifest for the user."""
        clean_modality = "video_screenshare" if modality == "video_screenshare" else "audio"
        allowed_caps = {"gmail_mcp", "livekit_docs_mcp"}
        valid_caps = [c for c in (capabilities or []) if c in allowed_caps]

        manifest = AgentManifest(
            id=f"byoa-{uuid.uuid4().hex[:8]}",
            owner_id=user_id,
            name=name.strip(),
            description=description.strip(),
            modality=clean_modality,
            voice=voice.strip() or "Puck",
            system_prompt=system_prompt.strip(),
            capabilities=valid_caps,
            adk_workflow_id=None,
            is_system=False,
        )
        async with async_session_maker() as db:
            created = await AgentRepo(db).create(manifest)

        return {
            "status": "created",
            "agent_id": created.id,
            "name": created.name,
            "modality": created.modality,
            "capabilities": created.capabilities,
        }

    return LlmAgent(
        name="byoa_onboarding_architect",
        model="gemini-2.5-flash",
        instruction=(
            "You are AIVA's BYOA configuration architect. "
            "Given the user's requirements from the onboarding call, craft a clean, "
            "effective system_prompt and call save_custom_agent to register their new agent. "
            "Return a short confirmation with the created agent name and ID."
        ),
        tools=[save_custom_agent],
    )