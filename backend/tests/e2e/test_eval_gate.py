"""The eval gate over the real services and embeddings, with a scripted model in place of the
real one. It shows that the runner works and that the gate can pass and fail; it says nothing about
how good the real model is."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest
from langchain_core.messages import AIMessage

from backend.llm.providers import Provider
from evals import run
from evals.make_question_set import questions

pytestmark = pytest.mark.e2e

BY_WORDING = {row["question"]: row for row in questions()}


class Scripted:
    def __init__(self, good: bool) -> None:
        self.good = good

    async def ainvoke(self, messages):
        system, human = messages[0][1], messages[1][1]
        if system.startswith("You route"):
            latest = json.loads(human)["latest"]
            row = BY_WORDING[latest]
            reply = {"route": "faq", "language": row["language"], "english_query": latest}
        elif system.startswith("You grade"):
            reply = {"correct": self.good, "unsupported": not self.good}
        else:
            row = BY_WORDING[human.rsplit("Question: ", 1)[1]]
            every_source = list(range(1, human.count("<source number=") + 1))
            if self.good and not row["answerable"]:
                reply = {"answerable": False, "answer": "", "citations": []}
            else:
                text = row["fact"] if self.good else "Please ask at the counter."
                reply = {"answerable": True, "answer": text, "citations": every_source}
        return AIMessage(content=json.dumps(reply, ensure_ascii=False))


@pytest.mark.parametrize("good, code, word", [(True, 0, "PASS"), (False, 1, "FAIL")])
def test_the_gate_passes_good_answers_and_fails_bad_ones(
    monkeypatch, tmp_path, capsys, good, code, word
):
    monkeypatch.setattr(run, "RECORDING", tmp_path / "replies.json")
    monkeypatch.setattr(run, "RESULTS", tmp_path / "results.md")
    monkeypatch.setattr(
        run,
        "build_providers",
        lambda settings, model=None: [Provider("scripted", "scripted", Scripted(good))],
    )
    monkeypatch.setattr(sys, "argv", ["run.py", "--subset", "ci", "--pause", "0"])

    # The browser tests leave an event loop running in this thread, and the runner starts its own.
    with ThreadPoolExecutor(max_workers=1) as thread:
        exit_code = thread.submit(run.main).result()

    output = capsys.readouterr().out
    assert exit_code == code, output
    assert f"ci set: {word}" in (tmp_path / "results.md").read_text(encoding="utf-8")
