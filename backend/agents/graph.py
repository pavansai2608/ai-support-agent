"""The agent loop: the graph of agents, with its retries, step limit and time limit.

    supervisor (route) -> faq | handoff | greeting

If any of that fails or takes too long, the conversation is passed to a person instead.
"""

import asyncio
import logging
from functools import partial

from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy
from qdrant_client.http.exceptions import ResponseHandlingException

from backend.agents.faq import answer_from_documents, greet
from backend.agents.handoff import hand_over
from backend.agents.language import detect
from backend.agents.router import route_message
from backend.agents.state import ChatState
from backend.llm.client import LLMUnavailable
from backend.services import Services

logger = logging.getLogger(__name__)

# Model calls retry and fall back inside the LLM client. This covers the search database.
RETRY = RetryPolicy(max_attempts=2, initial_interval=0.5, retry_on=ResponseHandlingException)


def build_graph(services: Services):
    graph = StateGraph(ChatState)
    nodes = {
        "route": route_message,
        "faq": answer_from_documents,
        "handoff": hand_over,
        "greeting": greet,
    }
    for name, node in nodes.items():
        graph.add_node(name, partial(node, services), retry_policy=RETRY)
    graph.add_edge(START, "route")
    graph.add_conditional_edges(
        "route", lambda state: state["route"], ["faq", "handoff", "greeting"]
    )
    for name in ("faq", "handoff", "greeting"):
        graph.add_edge(name, END)
    return graph.compile()


async def run_agents(services: Services, state: ChatState) -> ChatState:
    settings = services.settings
    try:
        async with asyncio.timeout(settings.agent_timeout_seconds):
            return await build_graph(services).ainvoke(
                state, config={"recursion_limit": settings.agent_step_limit}
            )
    except (LLMUnavailable, ResponseHandlingException, GraphRecursionError, TimeoutError) as error:
        logger.warning("agents failed (%s), handing over to a person", type(error).__name__)
        fallback: ChatState = state | {"route": "handoff", "language": detect(state["message"])}
        return fallback | await hand_over(services, fallback, "could not answer automatically")
