"""Turns a written reply into something fit to be read out, in the shape Vapi expects."""

import json
import re
import time
import uuid

SPOKEN_SENTENCES = 3
ASK = "How can I help you?"

CITATION = re.compile(r"\s*\[\d+\]")
ADDRESS = re.compile(r"https?://\S+")
MARKUP = re.compile(r"[*_#`]+")
# A new sentence does not begin with a small letter ("9 a.m. to 5 p.m."), and the full stops after
# "Rs." and "Dr." do not end one.
SENTENCE_END = re.compile(r"(?<!Rs\.)(?<!Dr\.)(?<=[.!?।])\s+(?![a-z])")


def spoken(reply: str, shorten: bool) -> str:
    text = MARKUP.sub("", ADDRESS.sub("", CITATION.sub("", reply)))
    sentences = SENTENCE_END.split(" ".join(text.split()))
    return " ".join(sentences[:SPOKEN_SENTENCES] if shorten else sentences)


def _completion(kind: str, choice: dict) -> dict:
    return {
        "id": f"chatcmpl-{uuid.uuid4().hex}",
        "object": kind,
        "created": int(time.time()),
        "model": "support-agent",
        "choices": [{"index": 0, **choice}],
    }


def completion(text: str) -> dict:
    message = {"role": "assistant", "content": text}
    return _completion("chat.completion", {"message": message, "finish_reason": "stop"})


def stream(text: str):
    """The same reply as server-sent events. It is already whole, so it goes in one piece."""
    delta = {"role": "assistant", "content": text}
    for choice in (
        {"delta": delta, "finish_reason": None},
        {"delta": {}, "finish_reason": "stop"},
    ):
        yield f"data: {json.dumps(_completion('chat.completion.chunk', choice))}\n\n"
    yield "data: [DONE]\n\n"
