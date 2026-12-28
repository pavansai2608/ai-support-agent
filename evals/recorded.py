"""Replays model replies recorded earlier, when the model, prompt and input are identical."""

import hashlib
import json
from pathlib import Path

from langchain_core.messages import AIMessage


class NoRecording(Exception):
    """There is no recorded reply and no key to ask for a new one."""


class Recording:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.replies: dict[str, dict] = {}
        if path.exists():
            self.replies = json.loads(path.read_text(encoding="utf-8"))
        self.replayed = 0
        self.asked = 0
        self.problems: list[str] = []

    def chat(self, provider: str, model: str, live) -> "RecordedChat":
        return RecordedChat(self, provider, model, live)

    def save(self) -> None:
        text = json.dumps(self.replies, ensure_ascii=False, indent=1, sort_keys=True)
        self.path.write_text(text + "\n", encoding="utf-8")


class RecordedChat:
    def __init__(self, recording: Recording, provider: str, model: str, live) -> None:
        self.recording, self.provider, self.model, self.live = recording, provider, model, live

    async def ainvoke(self, messages):
        key = hashlib.sha256(json.dumps([self.provider, self.model, messages]).encode()).hexdigest()
        if found := self.recording.replies.get(key):
            self.recording.replayed += 1
            return AIMessage(content=found["content"], usage_metadata=found["usage"])
        if self.live is None:
            self.recording.problems.append("no key")
            raise NoRecording(self.provider)
        try:
            reply = await self.live.ainvoke(messages)
        except BaseException as error:  # a time limit cancels the call: that counts as well
            self.recording.problems.append(f"{self.provider}: {type(error).__name__}")
            raise
        self.recording.asked += 1
        self.recording.replies[key] = {
            "content": reply.content,
            "usage": reply.usage_metadata,
        }
        return reply
