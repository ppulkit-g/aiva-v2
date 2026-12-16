import os
from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from backend.adk_workflows.byoa_onboarding import build_byoa_onboarding_agent
from backend.capabilities.registry import hydrate_capabilities
from backend.config import get_settings
from backend.core.database import async_session_maker
from backend.repositories.agent_repo import AgentRepo


def _ensure_google_api_key() -> None:
    if not os.getenv("GOOGLE_API_KEY"):
        os.environ["GOOGLE_API_KEY"] = get_settings().google_api_key.get_secret_value()


async def _build_agent_from_manifest(agent_id: str, user_id: str) -> LlmAgent | None:
    async with async_session_maker() as db:
        manifest = await AgentRepo(db).get_accessible(agent_id, user_id)
        if not manifest:
            return None
        cap_bundle = await hydrate_capabilities(manifest.capabilities, user_id, db)

    spoken_instructions = (
        f"{manifest.system_prompt}{cap_bundle.prompt_addendum}\n\n"
        "You are executing a delegated task for the user's Chief of Staff voice agent. "
        "Return a clear, concise plain-text summary (2-4 sentences) with no markdown "
        "formatting, tables, or raw URLs so it can be read aloud naturally."
    )

    return LlmAgent(
        name=manifest.id.replace("-", "_"),
        model="gemini-2.5-flash",
        instruction=spoken_instructions,
        tools=cap_bundle.toolsets,
    )


async def run_adk_workflow(
    workflow_id: str,
    user_id: str,
    session_id: str,
    task_prompt: str,
    target_agent_id: str | None = None,
) -> str:
    _ensure_google_api_key()

    if workflow_id == "byoa_onboarding":
        root_agent = build_byoa_onboarding_agent(user_id=user_id)
    elif target_agent_id:
        root_agent = await _build_agent_from_manifest(target_agent_id, user_id)
        if not root_agent:
            return f"Agent '{target_agent_id}' was not found or is not accessible."
    else:
        return f"Unknown ADK workflow: {workflow_id}"

    session_service = InMemorySessionService()
    sub_session_id = f"{session_id}:{target_agent_id or workflow_id}"
    await session_service.create_session(
        app_name="aiva_v2",
        user_id=user_id,
        session_id=sub_session_id,
    )

    runner = Runner(
        agent=root_agent,
        app_name="aiva_v2",
        session_service=session_service,
    )

    content = types.Content(
        role="user",
        parts=[types.Part(text=task_prompt)],
    )

    final_text = ""
    async for event in runner.run_async(
        user_id=user_id,
        session_id=sub_session_id,
        new_message=content,
    ):
        if event.is_final_response() and event.content and event.content.parts:
            final_text = "".join(
                p.text for p in event.content.parts if getattr(p, "text", None)
            )

    return final_text or "Task completed."
