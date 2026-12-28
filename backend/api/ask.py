"""Ask a question about a business's documents."""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field, field_validator

from backend.api.deps import ChatCaller, ServicesDep
from backend.llm.client import LLMUnavailable
from backend.rag.answer import Answer, answer_question

router = APIRouter(prefix="/v1", tags=["chat"])


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=1000)

    @field_validator("question")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("The question is empty")
        return value.strip()


@router.post("/ask", response_model=Answer)
async def ask(body: Question, caller: ChatCaller, services: ServicesDep) -> Answer:
    try:
        return await answer_question(services, caller.tenant.id, caller.tenant.name, body.question)
    except LLMUnavailable:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "The answering service is busy, try again soon"
        ) from None
