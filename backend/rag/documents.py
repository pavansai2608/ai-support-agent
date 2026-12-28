"""The text of a source, split the way it can later be cited."""

from dataclasses import dataclass


@dataclass
class Page:
    text: str
    number: int | None = None  # PDF page number, starting at 1
    url: str | None = None  # web page address
