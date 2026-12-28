"""Routing, retries, step limit and time limit of the agent graph, without models or databases."""

import asyncio
import uuid
from types import SimpleNamespace

import pytest
from qdrant_client.http.exceptions import ResponseHandlingException

from backend.agents import graph, router
from backend.agents.language import Language, detect
from backend.llm.client import LLMUnavailable


def make_services(steps: int = 5, seconds: float = 5.0):
    settings = SimpleNamespace(agent_step_limit=steps, agent_timeout_seconds=seconds)
    return SimpleNamespace(settings=settings)


STATE = {"tenant_id": uuid.uuid4(), "conversation_id": uuid.uuid4(), "message": "hello"}


@pytest.fixture
def agents(monkeypatch):
    """Replaces every agent with a stub that records that it ran."""
    ran: list[str] = []
    behaviour: dict[str, list] = {}

    def stub(name, result):
        async def node(services, state, *args):
            ran.append(name)
            planned = behaviour.get(name)
            if planned:
                step = planned.pop(0) if len(planned) > 1 else planned[0]
                if isinstance(step, Exception):
                    raise step
                if isinstance(step, float):
                    await asyncio.sleep(step)
                if isinstance(step, dict):
                    return step
            return result

        return node

    english = Language("en", latin=True)
    answer = {"reply": "ok", "answered": True, "citations": []}
    monkeypatch.setattr(
        graph, "route_message", stub("route", {"route": "faq", "language": english})
    )
    monkeypatch.setattr(graph, "answer_from_documents", stub("faq", answer))
    monkeypatch.setattr(graph, "greet", stub("greeting", answer))
    monkeypatch.setattr(graph, "hand_over", stub("handoff", answer | {"reply": "ticket"}))
    return SimpleNamespace(ran=ran, behaviour=behaviour)


@pytest.mark.anyio
@pytest.mark.parametrize("route", ["faq", "handoff", "greeting"])
async def test_the_supervisor_runs_exactly_the_chosen_agent(agents, route):
    agents.behaviour["route"] = [{"route": route, "language": Language("en", latin=True)}]
    await graph.run_agents(make_services(), STATE)
    assert agents.ran == ["route", route]


@pytest.mark.anyio
async def test_search_database_error_is_retried_once(agents):
    ok = {"reply": "second try", "answered": True, "citations": []}
    agents.behaviour["faq"] = [ResponseHandlingException(OSError()), ok]
    result = await graph.run_agents(make_services(), STATE)
    assert result["reply"] == "second try"
    assert agents.ran == ["route", "faq", "faq"]


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("node", "problem", "expected"),
    [
        ("faq", ResponseHandlingException(OSError()), ["route", "faq", "faq", "handoff"]),
        ("faq", LLMUnavailable(), ["route", "faq", "handoff"]),
        ("route", LLMUnavailable(), ["route", "handoff"]),
    ],
)
async def test_failures_end_with_a_person(agents, node, problem, expected):
    agents.behaviour[node] = [problem]
    result = await graph.run_agents(make_services(), STATE)
    assert result["reply"] == "ticket" and result["route"] == "handoff"
    assert agents.ran == expected


@pytest.mark.anyio
async def test_step_limit_stops_the_graph(agents):
    result = await graph.run_agents(make_services(steps=1), STATE)
    assert result["reply"] == "ticket"
    assert agents.ran == ["route", "handoff"]


@pytest.mark.anyio
async def test_time_limit_stops_the_graph(agents):
    agents.behaviour["faq"] = [1.0]
    result = await graph.run_agents(make_services(seconds=0.05), STATE)
    assert result["reply"] == "ticket"


@pytest.mark.parametrize(
    ("text", "guess", "key"),
    [
        ("క్లినిక్ ఎప్పుడు తెరుస్తారు?", "en", "te"),
        ("क्लिनिक कब खुलता है?", "te", "hi"),
        ("doctor fees entha?", "te", "te-latin"),
        ("fees kitni hai", "hi", "hi-latin"),
        ("What are your timings?", "en", "en"),
        ("bonjour", "fr", "en"),
    ],
)
def test_language_detection(text, guess, key):
    assert detect(text, guess).key == key


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("reply", "route"),
    [
        ({"route": "handoff", "language": "en"}, "handoff"),
        ({"route": "delete_everything"}, "faq"),
        ({"nonsense": 1}, "faq"),
    ],
)
async def test_router_accepts_only_known_routes(reply, route):
    class Model:
        async def complete_json(self, *args):
            return reply

    services = SimpleNamespace(router_llm=Model())
    state = STATE | {"business": "Clinic", "history": []}
    assert (await router.route_message(services, state))["route"] == route
