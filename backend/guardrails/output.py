"""Checks a generated answer before a customer sees it."""

import logging
import re
import unicodedata

from backend.guardrails.injection import looks_like_injection
from backend.guardrails.pii import find_personal_data

logger = logging.getLogger(__name__)

LEAKS = re.compile(
    r"\b(sk|pk|gsk)_[A-Za-z0-9_-]{8,}|<source|</source|reply with json only|numbered sources",
    re.IGNORECASE,
)


def _digits(text: str) -> str:
    """Hindi and Telugu digits become 0-9, and thousands separators are removed."""
    text = "".join(str(unicodedata.digit(c)) if c.isdigit() else c for c in text)
    return re.sub(r"(?<=\d),(?=\d)", "", text)


def answer_problem(answer: str, sources: list[str]) -> str | None:
    """Why the answer must not be sent, or None when it passes."""
    source_text = _digits(" ".join(sources))
    plain = _digits(answer)
    if LEAKS.search(answer) or looks_like_injection(answer):
        return "leaks instructions or keys"
    if not find_personal_data(plain) <= find_personal_data(source_text):
        return "has personal data that is not in the sources"
    # Prices, years and other longer numbers must come from the documents, not from the model.
    known = set(re.findall(r"\d+", source_text))
    if any(number not in known for number in re.findall(r"\d{3,}", plain)):
        return "has a number that is not in the sources"
    return None
