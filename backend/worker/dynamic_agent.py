import asyncio
import json
from typing import Optional
from livekit import agents, rtc
from livekit.agents import Agent

from backend.adk_workflows.runner import run_adk_workflow


async def push_ui_event(room: rtc.Room, event_type: str, payload: dict) -> None:
    try:
        data = json.dumps({"type": event_type, "payload": payload}).encode("utf-8")
        await room.local_participant.publish_data(
            data, reliable=True, topic="ui_events"
        )
    except Exception as exc:
        print(f"[UI_EVENT_ERROR]: {exc}", flush=True)


class DynamicAivaAgent(Agent):
    def __init__(
        self,
        room: rtc.Room,
        user_id: str,
        session_id: str,
        instructions: str,
        adk_workflow_id: Optional[str] = None,
        allow_delegation: bool = False,
    ) -> None:
        self.room = room
        self.user_id = user_id
        self.session_id = session_id
        self.adk_workflow_id = adk_workflow_id
        self.allow_delegation = allow_delegation
        super().__init__(instructions=instructions)

    @agents.function_tool
    async def run_workflow(self, task_details: str) -> str:
        """
        Delegate a structured task (such as saving a newly configured BYOA agent)
        to the backend Google ADK multi-agent workflow.
        """
        if not self.adk_workflow_id:
            return "No ADK workflow is attached to this agent."

        await push_ui_event(
            self.room,
            "WORKFLOW_STATUS",
            {"workflow": self.adk_workflow_id, "state": "running"},
        )
        result = await run_adk_workflow(
            workflow_id=self.adk_workflow_id,
            user_id=self.user_id,
            session_id=self.session_id,
            task_prompt=task_details,
        )
        await push_ui_event(
            self.room,
            "WORKFLOW_STATUS",
            {"workflow": self.adk_workflow_id, "state": "completed", "result": result},
        )
        return result

    @agents.function_tool
    async def end_call(self, reason: str = "completed") -> str:
        """End the call when the user says goodbye or confirms they are done."""
        await push_ui_event(self.room, "CALL_ENDED", {"reason": reason})
        await asyncio.sleep(1.5)
        await self.room.disconnect()
        return "Ending call now."
     
    @agents.function_tool
    async def delegate_to_agent(self, agent_id: str, task_details: str) -> str:
        """
        Delegate a specialized task (such as RAG search, social media management,
        or accounting/CA queries) to another available agent by its agent_id.
        """
        await push_ui_event(
            self.room,
            "DELEGATION_STATUS",
            {"target_agent_id": agent_id, "state": "running"},
        )
        result = await run_adk_workflow(
            workflow_id="dynamic_manifest",
            user_id=self.user_id,
            session_id=self.session_id,
            task_prompt=task_details,
            target_agent_id=agent_id,
        )
        await push_ui_event(
            self.room,
            "DELEGATION_STATUS",
            {"target_agent_id": agent_id, "state": "completed", "result": result},
        )
        return result
