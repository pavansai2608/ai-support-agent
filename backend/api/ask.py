"""Ask a question about a business's documents."""

import logging

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from qdrant_client.http.exceptions import ResponseHandlingException

from backend.api.deps import ChatCaller, ServicesDep
from backend.llm.client import LLMUnavailable
from backend.rag.answer import Answer, answer_question

logger = logging.getLogger(__name__)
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
    except (LLMUnavailable, ResponseHandlingException) as error:
        # ResponseHandlingException: the search database could not be reached.
        logger.warning("could not answer (%s)", type(error).__name__)
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "The answering service is busy, try again soon"
        ) from None
