"""Echo logic. Deliberately trivial: this validates transport, not reasoning."""

from __future__ import annotations

import uuid

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.types import Message, Part, Role


class EchoExecutor(AgentExecutor):
    """Returns the caller's text, prefixed with the agent's own SLIM name.

    The prefix is what makes the cross-pair test meaningful: a reply proves
    which agent answered, not merely that something did.
    """

    def __init__(self, slim_name: str) -> None:
        self._slim_name = slim_name

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        text = context.get_user_input() or ""
        await event_queue.enqueue_event(
            Message(
                message_id=uuid.uuid4().hex,
                context_id=context.context_id or "",
                task_id=context.task_id or "",
                role=Role.ROLE_AGENT,
                parts=[Part(text=f"{self._slim_name}: {text}")],
            )
        )

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise NotImplementedError("the echo agent has nothing long-running to cancel")
