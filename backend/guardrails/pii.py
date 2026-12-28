"""Replaces personal data with placeholders, and keeps the real values aside.

Customer text is masked before it reaches a model, a log, a trace or the message table.
`\\d` also matches Hindi and Telugu digits.
"""

import re
from dataclasses import dataclass, field

# The boundaries only forbid more digits, so "mob-9876543210" and "9876543210hai" are caught.
PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
    ("CARD", re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")),
    # Aadhaar-like: 12 digits, usually written in groups of four.
    # Except +91 and a mobile number: +919876543210 is a phone number with its country code.
    (
        "ID",
        re.compile(r"(?<!\d)(?!(?<=\+)91[6-9६-९౬-౯])\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)"),
    ),
    ("PAN", re.compile(r"(?<![A-Za-z0-9])[A-Z]{5}\d{4}[A-Z](?![A-Za-z0-9])", re.IGNORECASE)),
    # Indian mobiles (5+5 or 3+3+4 digits), with or without +91 or 0.
    (
        "PHONE",
        re.compile(
            r"(?<!\d)(?:\+?91[ -]?|0)?[6-9६-९౬-౯](?:\d{4}[ -]?\d{5}|\d{2}[ -]\d{3}[ -]\d{4})(?!\d)"
        ),
    ),
    # Landlines with an STD code, such as 040-23456789.
    ("PHONE", re.compile(r"(?<!\d)0\d{2,4}[ -]\d{3,4}[ -]?\d{3,4}(?!\d)")),
    # Any longer number starting with +.
    ("PHONE", re.compile(r"(?<![\w-])\+\d[\d ()-]{7,16}\d(?!\d)")),
]


# Dates are set aside after emails are masked (an address may hold a birth date), because
# "29-12-2026 9876543210" would otherwise read as a card number.
DATE = re.compile(
    r"(?<!\d)(?:\d{1,2}[-/]\d{1,2}[-/](?:19|20)\d{2}|(?:19|20)\d{2}-\d{2}-\d{2})(?!\d)"
)
HELD = "\x00"


@dataclass
class Masked:
    text: str
    values: dict[str, str] = field(default_factory=dict)  # placeholder -> real value

    def restore(self, text: str) -> str:
        for placeholder, value in self.values.items():
            text = text.replace(placeholder, value)
        return text


def mask(text: str) -> Masked:
    values: dict[str, str] = {}
    counts: dict[str, int] = {}
    text = text.replace(HELD, "")
    dates: list[str] = []
    for kind, pattern in PATTERNS:

        def replace(match: re.Match[str], kind: str = kind) -> str:
            counts[kind] = counts.get(kind, 0) + 1
            placeholder = f"[{kind}_{counts[kind]}]"
            values[placeholder] = match.group()
            return placeholder

        text = pattern.sub(replace, text)
        if kind == "EMAIL":
            dates = DATE.findall(text)
            text = DATE.sub(HELD, text)
    for date in dates:
        text = text.replace(HELD, date, 1)
    return Masked(text, values)


def contact_details(masked: Masked) -> str:
    """Only what staff need to reach the customer: phone numbers and email addresses.

    Identity and card numbers are never kept.
    """
    return ", ".join(
        value for key, value in masked.values.items() if key.startswith(("[PHONE_", "[EMAIL_"))
    )[:500]


def find_personal_data(text: str) -> set[str]:
    return set(mask(text).values.values())
