"""Masks personal data in every log line, including tracebacks."""

import logging
import re

from backend.guardrails.pii import mask

FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"


class MaskingFormatter(logging.Formatter):
    def __init__(self, inner: logging.Formatter) -> None:
        super().__init__()
        self.inner = inner

    def format(self, record: logging.LogRecord) -> str:
        return mask_log_line(self.inner.format(record))


# Meta puts the webhook verify token in the address, which the access log records.
TOKEN_IN_URL = re.compile(r"(verify_token=)[^&\s\"]+")


def mask_log_line(line: str) -> str:
    line = TOKEN_IN_URL.sub(r"\1[SECRET]", line)
    # The timestamp is kept as it is; masking starts after it.
    head, separator, rest = line.partition(" ")
    time_part, separator2, message = rest.partition(" ")
    if separator and separator2 and head[:4].isdigit():
        return f"{head} {time_part} {mask(message).text}"
    return mask(line).text


def setup_logging(level: str) -> None:
    logging.basicConfig(level=level.upper(), format=FORMAT)
    for name in ("", "uvicorn", "uvicorn.access", "uvicorn.error"):
        for handler in logging.getLogger(name).handlers:
            current = handler.formatter or logging.Formatter(FORMAT)
            if not isinstance(current, MaskingFormatter):
                handler.setFormatter(MaskingFormatter(current))
