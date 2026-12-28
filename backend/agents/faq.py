"""Answers from the business's documents."""

from backend.agents.messages import GREETING, REFUSAL, UNANSWERED, fixed
from backend.agents.state import ChatState
from backend.rag.answer import answer_question
from backend.services import Services


async def answer_from_documents(services: Services, state: ChatState) -> ChatState:
    queries = [state["message"]]
    question = state["message"]
    meaning = state.get("english_query")
    if meaning and meaning != state["message"]:
        queries.append(meaning)
        # The standalone wording says what a follow-up like "and on which days?" refers to.
        question = f"{question}\n(Meaning, given the conversation: {meaning})"
    answer = await answer_question(
        services,
        state["tenant_id"],
        state["business"],
        question,
        queries=queries,
        reply_in=state["language"].instruction,
    )
    if not answer.answerable:
        return {
            "reply": fixed(UNANSWERED, state["language"]),
            "answered": False,
            "citations": [],
        }
    return {"reply": answer.answer, "answered": True, "citations": answer.citations}


async def greet(services: Services, state: ChatState) -> ChatState:
    return {"reply": fixed(GREETING, state["language"]), "answered": True, "citations": []}


async def refuse(services: Services, state: ChatState) -> ChatState:
    return {"reply": fixed(REFUSAL, state["language"]), "answered": False, "citations": []}
