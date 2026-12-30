"""The agent loop: the graph of agents, with its retries, step limit and time limit.

    input check -> supervisor (route) -> faq | booking | handoff | greeting | refusal
    faq without an answer -> "I do not know" and a ticket

If any of that fails or takes too long, the conversation is passed to a person instead.
"""

import asyncio
import logging
from functools import partial

from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy
from langsmith import tracing_context
from qdrant_client.http.exceptions import ResponseHandlingException

from backend.agents.booking import book
from backend.agents.faq import answer_from_documents, greet, refuse
from backend.agents.handoff import hand_over, hand_over_unanswered
from backend.agents.input_guard import check_input
from backend.agents.language import detect
from backend.agents.router import route_message
from backend.agents.state import ChatState
from backend.llm.client import LLMUnavailable
from backend.services import Services

logger = logging.getLogger(__name__)

# Model calls retry and fall back inside the LLM client. This covers the search database.
RETRY = RetryPolicy(max_attempts=2, initial_interval=0.5, retry_on=ResponseHandlingException)


ROUTED = ["faq", "booking", "handoff", "greeting", "off_topic", "unsafe"]


def after_input_check(state: ChatState) -> str:
    steps = {
        "continue": "route",
        "blocked": "unsafe",
        "contact": END,
        "language": END,
        "booking": "booking",
    }
    return steps[state["route"]]


def after_faq(state: ChatState) -> str:
    return END if state["answered"] else "unanswered"


def build_graph(services: Services):
    graph = StateGraph(ChatState)
    nodes = {
        "input_check": check_input,
        "route": route_message,
        "faq": answer_from_documents,
        "booking": book,
        "handoff": hand_over,
        "unanswered": hand_over_unanswered,
        "greeting": greet,
        "off_topic": refuse,
        "unsafe": refuse,
    }
    for name, node in nodes.items():
        graph.add_node(name, partial(node, services), retry_policy=RETRY)
    graph.add_edge(START, "input_check")
    graph.add_conditional_edges(
        "input_check", after_input_check, ["route", "booking", "unsafe", END]
    )
    graph.add_conditional_edges("route", lambda state: state["route"], ROUTED)
    graph.add_conditional_edges("faq", after_faq, ["unanswered", END])
    for name in ("booking", "handoff", "unanswered", "greeting", "off_topic", "unsafe"):
        graph.add_edge(name, END)
    return graph.compile()


async def run_agents(services: Services, state: ChatState) -> ChatState:
    settings = services.settings
    try:
        async with asyncio.timeout(settings.agent_timeout_seconds):
            # Tracing is switched off without our own client, so that LANGSMITH_* variables alone
            # can never upload anything unmasked.
            with tracing_context(
                enabled=services.tracer is not None,
                client=services.tracer,
                project_name=settings.langsmith_project,
            ):
                return await build_graph(services).ainvoke(
                    state, config={"recursion_limit": settings.agent_step_limit}
                )
    except (LLMUnavailable, ResponseHandlingException, GraphRecursionError, TimeoutError) as error:
        logger.warning("agents failed (%s), handing over to a person", type(error).__name__)
        fallback: ChatState = state | {"route": "handoff", "language": detect(state["message"])}
        return fallback | await hand_over(services, fallback, "could not answer automatically")
