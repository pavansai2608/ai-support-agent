"""Routing, retries, step limit and time limit of the agent graph, without models or databases."""

import asyncio
import uuid
from types import SimpleNamespace

import pytest
from qdrant_client.http.exceptions import ResponseHandlingException

from backend.agents import graph, router
from backend.agents.language import Language, asks_to_use_a_language, detect
from backend.llm.client import LLMUnavailable


def make_services(steps: int = 5, seconds: float = 5.0):
    settings = SimpleNamespace(
        agent_step_limit=steps, agent_timeout_seconds=seconds, langsmith_project="test"
    )
    return SimpleNamespace(settings=settings, tracer=None)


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
    monkeypatch.setattr(graph, "check_input", stub("input_check", {"route": "continue"}))
    monkeypatch.setattr(graph, "refuse", stub("refusal", answer | {"reply": "no"}))
    monkeypatch.setattr(graph, "hand_over_unanswered", stub("unanswered", answer))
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
    assert agents.ran == ["input_check", "route", route]


@pytest.mark.anyio
async def test_search_database_error_is_retried_once(agents):
    ok = {"reply": "second try", "answered": True, "citations": []}
    agents.behaviour["faq"] = [ResponseHandlingException(OSError()), ok]
    result = await graph.run_agents(make_services(), STATE)
    assert result["reply"] == "second try"
    assert agents.ran == ["input_check", "route", "faq", "faq"]


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("node", "problem", "expected"),
    [
        (
            "faq",
            ResponseHandlingException(OSError()),
            ["input_check", "route", "faq", "faq", "handoff"],
        ),
        ("faq", LLMUnavailable(), ["input_check", "route", "faq", "handoff"]),
        ("route", LLMUnavailable(), ["input_check", "route", "handoff"]),
    ],
)
async def test_failures_end_with_a_person(agents, node, problem, expected):
    agents.behaviour[node] = [problem]
    result = await graph.run_agents(make_services(), STATE)
    assert result["reply"] == "ticket" and result["route"] == "handoff"
    assert agents.ran == expected


@pytest.mark.anyio
async def test_step_limit_stops_the_graph(agents):
    result = await graph.run_agents(make_services(steps=2), STATE)
    assert result["reply"] == "ticket"
    assert agents.ran == ["input_check", "route", "handoff"]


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


@pytest.mark.anyio
@pytest.mark.parametrize("route", ["off_topic", "unsafe"])
async def test_refused_routes_never_reach_the_documents(agents, route):
    agents.behaviour["route"] = [{"route": route, "language": Language("en", latin=True)}]
    result = await graph.run_agents(make_services(), STATE)
    assert result["reply"] == "no"
    assert agents.ran == ["input_check", "route", "refusal"]


@pytest.mark.anyio
async def test_blocked_input_reaches_no_model(agents):
    agents.behaviour["input_check"] = [{"route": "blocked", "language": Language("en", latin=True)}]
    await graph.run_agents(make_services(), STATE)
    assert agents.ran == ["input_check", "refusal"]


@pytest.mark.anyio
async def test_unanswered_question_goes_to_a_person(agents):
    agents.behaviour["faq"] = [{"reply": "?", "answered": False, "citations": []}]
    await graph.run_agents(make_services(), STATE)
    assert agents.ran == ["input_check", "route", "faq", "unanswered"]


@pytest.mark.parametrize(
    "text, key",
    [
        ("Can I talk in Hindi or Telugu?", "en"),
        ("Can I speak in Telugu", "en"),
        ("do you speak hindi?", "en"),
        ("Can you please reply in Telugu?", "en"),
        ("क्या मैं हिंदी में बात कर सकता हूँ?", "hi"),
        ("हिन्दी में बात कर सकते हैं क्या?", "hi"),
        ("kya main hindi mein baat kar sakta hoon?", "hi-latin"),
        ("నేను తెలుగులో మాట్లాడవచ్చా?", "te"),
        ("తెలుగులో మాట్లాడండి", "te"),
        ("nenu telugu lo matladavacha?", "te-latin"),
        ("telugulo matladandi", "te-latin"),
    ],
)
def test_asking_to_use_a_language_is_recognised(text, key):
    assert asks_to_use_a_language(text).key == key


@pytest.mark.parametrize(
    "text",
    [
        "Does the doctor speak Telugu?",
        "Can you tell me the fees in Hindi?",
        "Can I talk in Telugu and what are your timings?",
        "Do you have Telugu books?",
        "क्या डॉक्टर हिंदी में बात करते हैं?",
        "हिंदी में फीस बताइए",
        "డాక్టర్ తెలుగులో మాట్లాడతారా?",
        "తెలుగులో ఫీజు ఎంత చెప్పండి",
        "doctor telugu lo matladatara?",
        "Can I talk to a doctor?",
    ],
)
def test_other_questions_that_mention_a_language_go_to_the_agents(text):
    assert asks_to_use_a_language(text) is None
