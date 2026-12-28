"""Stand-ins for the model and the database session used by unit and integration tests."""

from langchain_core.messages import AIMessage

from backend.llm.providers import Provider


class FakeChat:
    """Returns the given replies in order; an Exception in the list is raised."""

    def __init__(self, *replies) -> None:
        self.replies = list(replies)
        self.calls: list[list] = []

    async def ainvoke(self, messages):
        self.calls.append(messages)
        reply = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        if isinstance(reply, Exception):
            raise reply
        usage = {"input_tokens": 1000, "output_tokens": 100, "total_tokens": 1100}
        return AIMessage(content=reply, usage_metadata=usage)


def provider(name: str, chat: FakeChat, model: str = "openai/gpt-oss-120b") -> Provider:
    return Provider(name, model, chat)


class MemorySessions:
    """Just enough of a session factory for the LLM client: get, add, commit."""

    def __init__(self) -> None:
        self.added: list = []

    def __call__(self):
        return self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args) -> None:
        return None

    async def get(self, model, key):
        return next((row for row in self.added if isinstance(row, model) and row.key == key), None)

    def add(self, row) -> None:
        self.added.append(row)

    async def commit(self) -> None:
        return None
