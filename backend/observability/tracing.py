"""LangSmith tracing of each agent step. Personal data is masked before anything is uploaded."""

import requests
from langsmith import Client, configure
from langsmith.anonymizer import create_anonymizer

from backend.guardrails.pii import mask
from backend.settings import Settings

# Strings nested deeper than the anonymiser looks would be sent as they are, so it looks deep.
DEPTH = 40
# Graph state holds the customer's real number or address under these names. It is never uploaded,
# whatever its shape, so it does not depend on the patterns recognising it.
PRIVATE = {"contact", "sender"}

_mask_text = create_anonymizer(lambda text: mask(text).text, max_depth=DEPTH)


def _drop_private(data):
    if isinstance(data, dict):
        return {
            key: "[PRIVATE]" if key in PRIVATE and value else _drop_private(value)
            for key, value in data.items()
        }
    if isinstance(data, list):
        return [_drop_private(value) for value in data]
    return data


def anonymise(data):
    return _mask_text(_drop_private(data))


def build_tracer(
    settings: Settings, session: requests.Session | None = None, batch: bool = True
) -> Client | None:
    """None without a key: the app runs the same, only untraced."""
    # Off everywhere unless a block names our client. LangChain would otherwise trace with its own,
    # unmasked one whenever LANGSMITH_TRACING is set.
    configure(enabled=False)
    key = settings.langsmith_api_key.get_secret_value()
    if not key:
        return None
    # The anonymiser sees inputs, outputs, errors and metadata after they are turned into JSON.
    return Client(
        api_key=key,
        api_url=settings.langsmith_api_url or None,
        anonymizer=anonymise,
        session=session,
        auto_batch_tracing=batch,
    )
