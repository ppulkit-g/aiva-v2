import asyncio
import json
from dotenv import load_dotenv
from livekit import agents, rtc
from livekit.agents import AgentSession, RoomInputOptions
from livekit.plugins import google

from backend.capabilities.registry import hydrate_capabilities
from backend.config import get_settings
from backend.core.database import async_session_maker, init_db
from backend.core.livekit_client import WORKER_AGENT_NAME
from backend.repositories.agent_repo import AgentRepo
from backend.repositories.user_repo import UserRepo
from backend.worker.dynamic_agent import DynamicAivaAgent, push_ui_event
from backend.worker.transcript_logger import TranscriptLogger

load_dotenv()


async def entrypoint(ctx: agents.JobContext) -> None:
    await init_db()
    await ctx.connect()

    meta = json.loads(ctx.room.metadata or "{}")
    session_id = meta.get("session_id", ctx.room.name)
    user_id = meta.get("user_id", "")
    agent_id = meta.get("agent_id", "chief-of-staff")
    pre_call_context = meta.get("pre_call_context", "")

    logger = TranscriptLogger(session_id)

    specialists: list[str] = []
    async with async_session_maker() as db:
        manifest = await AgentRepo(db).get_accessible(agent_id, user_id)
        if not manifest:
            print(f"[WORKER] Agent '{agent_id}' not found for user '{user_id}'", flush=True)
            await ctx.room.disconnect()
            return

        cap_bundle = await hydrate_capabilities(manifest.capabilities, user_id, db)
        user_gemini_key = await UserRepo(db).get_gemini_api_key(user_id)

        if manifest.id == "chief-of-staff":
            all_agents = await AgentRepo(db).list_for_user(user_id)
            specialists = [
                f"- `{a.id}` ({a.name}): {a.description}"
                for a in all_agents
                if a.id not in ("chief-of-staff", "byoa-onboarding")
            ]

    # Select API key: use user's BYOK key if provided, otherwise fall back to default platform key
    settings = get_settings()
    if user_gemini_key and user_gemini_key.strip():
        active_api_key = user_gemini_key.strip()
        print(f"[WORKER] Using BYOK Gemini API key for user '{user_id}'", flush=True)
    else:
        active_api_key = settings.google_api_key.get_secret_value()
        print(f"[WORKER] Using default platform Gemini API key for user '{user_id}'", flush=True)

    # Assemble prompt in the right order
    is_video = manifest.modality == "video_screenshare"
    full_prompt = manifest.system_prompt + cap_bundle.prompt_addendum
    if specialists:
        full_prompt += (
            "\n\n[Available Specialist Agents]\n"
            "When a user's request matches one of these specialists, tell the user "
            "briefly that you are checking with that specialist, call `delegate_to_agent`, "
            "and read the returned result aloud clearly:\n"
            + "\n".join(specialists)
        )
    if pre_call_context:
        full_prompt += f"\n\n[Pre-Call Context]: {pre_call_context}"

    user_joined = asyncio.Event()
    grace_task: asyncio.Task | None = None

    def _is_human(p: rtc.Participant) -> bool:
        return p.kind != rtc.ParticipantKind.PARTICIPANT_KIND_AGENT

    for p in ctx.room.remote_participants.values():
        if _is_human(p):
            user_joined.set()
            break

    @ctx.room.on("participant_connected")
    def on_join(p: rtc.RemoteParticipant):
        nonlocal grace_task
        if _is_human(p):
            user_joined.set()
            if grace_task and not grace_task.done():
                grace_task.cancel()

    @ctx.room.on("participant_disconnected")
    def on_leave(p: rtc.RemoteParticipant):
        nonlocal grace_task
        if _is_human(p):
            async def _delayed_exit():
                await asyncio.sleep(20)
                await logger.mark_status("completed", ended=True)
                await ctx.room.disconnect()
            grace_task = asyncio.create_task(_delayed_exit())

    session = AgentSession(
        llm=google.realtime.RealtimeModel(
            model="gemini-3.8-live",
            voice=manifest.voice,
            api_key=active_api_key,
            api_version="v1alpha",
        ),
        tools=cap_bundle.toolsets,
        max_tool_steps=4,
    )

    @session.on("user_input_transcribed")
    def on_user_speech(event):
        if event.is_final and event.transcript.strip():
            text = event.transcript.strip()
            asyncio.create_task(logger.log_turn("user", text))
            asyncio.create_task(
                push_ui_event(ctx.room, "TRANSCRIPT", {"sender": "user", "text": text})
            )

    @session.on("conversation_item_added")
    def on_ai_reply(event):
        if getattr(event.item, "role", None) == "assistant":
            text = (event.item.text_content or "").strip()
            if text:
                asyncio.create_task(logger.log_turn("assistant", text))
                asyncio.create_task(
                    push_ui_event(ctx.room, "TRANSCRIPT", {"sender": "ai", "text": text})
                )

    @session.on("function_tools_executed")
    def on_tool_exec(event):
        asyncio.create_task(logger.log_turn("tool", str(event)))

    await session.start(
        room=ctx.room,
        agent=DynamicAivaAgent(
            room=ctx.room,
            user_id=user_id,
            session_id=session_id,
            instructions=full_prompt,
            adk_workflow_id=manifest.adk_workflow_id,
        ),
        room_input_options=RoomInputOptions(
            video_enabled=is_video,
            close_on_disconnect=True,
        ),
    )

    try:
        await asyncio.wait_for(user_joined.wait(), timeout=45.0)
        await logger.mark_status("active")
        await push_ui_event(
            ctx.room,
            "STATUS",
            {"state": "connected", "modality": manifest.modality},
        )
        greeting = (
            "Greet the user warmly on this video onboarding call and ask them to tap Screen Share so you can guide them through getting their free Gemini API key."
            if is_video
            else "Greet the user warmly like you just connected on a phone call and ask how you can help today."
        )
        await session.generate_reply(instructions=greeting)
    except asyncio.TimeoutError:
        await logger.mark_status("missed", ended=True)
        await ctx.room.disconnect()


if __name__ == "__main__":
    agents.cli.run_app(
        agents.WorkerOptions(
            entrypoint_fnc=entrypoint,
            agent_name=WORKER_AGENT_NAME,
        )
    )