"""Builds the chat model for each configured provider."""

from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq

from backend.settings import Settings


@dataclass
class Provider:
    name: str
    model: str
    chat: BaseChatModel


def _groq(settings: Settings, model: str) -> Provider | None:
    key = settings.groq_api_key.get_secret_value()
    if not key:
        return None
    chat = ChatGroq(
        model=model,
        api_key=key,
        temperature=0,
        max_tokens=settings.llm_max_tokens,
        timeout=settings.llm_timeout_seconds,
        max_retries=settings.llm_max_retries,
        reasoning_effort="low",
        model_kwargs={"response_format": {"type": "json_object"}},
    )
    return Provider("groq", model, chat)


def _gemini(settings: Settings, model: str) -> Provider | None:
    key = settings.gemini_api_key.get_secret_value()
    if not key:
        return None
    chat = ChatGoogleGenerativeAI(
        model=model,
        api_key=key,
        temperature=0,
        max_tokens=settings.llm_max_tokens,
        timeout=settings.llm_timeout_seconds,
        retries=settings.llm_max_retries,
        thinking_level="low",
        response_mime_type="application/json",
    )
    return Provider("gemini", model, chat)


def build_providers(settings: Settings, groq_model: str | None = None) -> list[Provider]:
    built = []
    for name in settings.llm_providers.split(","):
        if name == "groq":
            built.append(_groq(settings, groq_model or settings.groq_model))
        else:
            built.append(_gemini(settings, settings.gemini_model))
            backup = settings.gemini_backup_model
            if backup and backup != settings.gemini_model:
                built.append(_gemini(settings, backup))
    return [provider for provider in built if provider is not None]
