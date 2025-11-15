from uuid import uuid4

from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.apps import A2AStarletteApplication
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentSkill, DataPart, Message, Part, Role

from .agents import resolve
from .db import setup
from .models import Assignment
from .settings import SPECIALIST_URL


class ResolutionExecutor(AgentExecutor):
    async def execute(self, context: RequestContext, event_queue: EventQueue):
        data = context.message.parts[0].root.data
        report = await resolve(Assignment.model_validate(data))
        reply = Message(role=Role.agent, message_id=str(uuid4()),
                        parts=[Part(root=DataPart(data=report.model_dump()))])
        await event_queue.enqueue_event(reply)

    async def cancel(self, context: RequestContext, event_queue: EventQueue):
        raise ValueError("This specialist returns a synchronous response.")


setup()
card = AgentCard(
    name="Resolution desk", description="Investigates policy, transfer costs and claim windows.",
    url=SPECIALIST_URL, version="1.0", capabilities=AgentCapabilities(),
    default_input_modes=["application/json"], default_output_modes=["application/json"],
    skills=[AgentSkill(id="resolve", name="Resolution planning", description="Prepare a cited resolution.",
                       tags=["logistics", "policy"])],
)
handler = DefaultRequestHandler(agent_executor=ResolutionExecutor(), task_store=InMemoryTaskStore())
app = A2AStarletteApplication(agent_card=card, http_handler=handler).build()

