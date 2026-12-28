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
    """The main model of each listed provider in order, then their backup models in order."""
    main, backup = [], []
    for name in settings.llm_providers.split(","):
        if name == "groq":
            first, second = groq_model or settings.groq_model, settings.groq_backup_model
            build = _groq
        else:
            first, second = settings.gemini_model, settings.gemini_backup_model
            build = _gemini
        main.append(build(settings, first))
        if second and second != first:
            backup.append(build(settings, second))
    return [provider for provider in main + backup if provider is not None]
