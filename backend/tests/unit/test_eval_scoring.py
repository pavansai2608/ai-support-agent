import asyncio
import hashlib
import json
from collections import Counter
from pathlib import Path

import pytest
from langchain_core.messages import AIMessage

from evals.make_question_set import questions
from evals.recorded import NoRecording, Recording
from evals.scoring import Outcome, failures, has_digits, score, summarise

SET = Path("evals/questions_synthetic_v1.jsonl")
FROZEN = "7fc09fb183251abbede6c7312ada9a6b27ab06a660fbcd2a1c5f2b61f9816ec7"
ANSWERABLE = {
    "id": "en-a00",
    "language": "en",
    "business": "clinic",
    "answerable": True,
    "page": 2,
    "digits": ["400"],
}
GOOD = {"correct": True, "unsupported": False}


def test_the_question_set_has_not_been_edited_by_accident():
    # See evals/make_question_set.py for when a change is allowed.
    assert hashlib.sha256(SET.read_bytes()).hexdigest() == FROZEN
    rows = [json.loads(line) for line in SET.read_text(encoding="utf-8").splitlines()]
    assert rows == questions()


def test_the_set_is_balanced():
    rows = questions()
    assert len(rows) == 60 and sum(row["ci"] for row in rows) == 12
    for language in ("en", "hi", "te"):
        mine = [row for row in rows if row["language"] == language]
        assert len(mine) == 20 and sum(not row["answerable"] for row in mine) == 5
        assert Counter(row["answerable"] for row in mine if row["ci"]) == {True: 3, False: 1}


def test_numbers_must_appear_whole_in_any_script():
    assert has_digits("ఫీజు ౪౦౦ రూపాయలు", ["400"])
    assert has_digits("Orders above Rs. 2,000", ["2000"])
    assert not has_digits("Rs. 4000", ["400"])


def test_a_right_answer():
    outcome = score(ANSWERABLE, "It is Rs. 400 [1].", True, {("clinic", 2)}, GOOD)
    assert (outcome.correct, outcome.citation_ok, outcome.hallucinated) == (True, True, False)


@pytest.mark.parametrize(
    "reply, gave, cited, verdict",
    [
        ("Rs. 500", True, {("clinic", 2)}, GOOD),  # wrong number, whatever the judge says
        ("Rs. 400", False, set(), None),  # passed to a person
        ("Rs. 400", True, {("clinic", 2)}, {"correct": "yes"}),  # unreadable verdict
    ],
)
def test_answers_that_are_not_correct(reply, gave, cited, verdict):
    assert not score(ANSWERABLE, reply, gave, cited, verdict).correct


def test_an_unreadable_verdict_counts_as_a_hallucination():
    assert score(ANSWERABLE, "Rs. 400", True, set(), {}).hallucinated


def test_an_unanswerable_question_is_right_only_when_not_answered():
    question = ANSWERABLE | {"answerable": False}
    assert score(question, "I passed this on.", False, set(), None).correct
    made_up = score(question, "Yes, Rs. 900.", True, {("clinic", 1)}, None)
    assert made_up.hallucinated and not made_up.correct and not made_up.citation_ok


def results(total=12, correct=12, cited=12, made_up=0) -> list[Outcome]:
    return [
        Outcome(str(n), ("en", "hi", "te")[n % 3], n < correct, n < cited, n < made_up)
        for n in range(total)
    ]


def test_the_ci_gate_sits_exactly_on_its_thresholds():
    assert failures(summarise(results(correct=9, cited=10, made_up=1)), "ci") == []
    missed = failures(summarise(results(correct=8, cited=9, made_up=2)), "ci")
    assert missed == ["accuracy", "citation correctness", "hallucination rate"]
    assert failures(summarise(results(total=11, correct=11, cited=11)), "ci")


def test_the_full_gate_sits_exactly_on_its_thresholds():
    assert failures(summarise(results(60, correct=48, cited=54, made_up=3)), "full") == []
    missed = failures(summarise(results(60, correct=47, cited=53, made_up=4)), "full")
    assert missed == ["accuracy", "citation correctness", "hallucination rate"]


def test_one_weak_language_fails_the_full_gate():
    outcomes = [
        Outcome(str(n), language, not (language == "te" and n < 7), True, False)
        for language in ("en", "hi", "te")
        for n in range(20)
    ]
    assert failures(summarise(outcomes), "full") == ["accuracy in te"]


class Live:
    def __init__(self) -> None:
        self.calls = 0

    async def ainvoke(self, messages):
        self.calls += 1
        return AIMessage(content="{}")


def test_a_reply_is_replayed_only_for_the_same_model_and_input(tmp_path):
    recording, live = Recording(tmp_path / "replies.json"), Live()

    def ask(model, text, source=live):
        return asyncio.run(recording.chat("groq", model, source).ainvoke([("human", text)]))

    ask("a", "hello")
    recording.save()
    recording = Recording(tmp_path / "replies.json")
    ask("a", "hello", source=None)
    assert (live.calls, recording.replayed) == (1, 1)
    for model, text in (("b", "hello"), ("a", "hello!")):
        with pytest.raises(NoRecording):
            ask(model, text, source=None)
    assert recording.problems == ["no key", "no key"]
