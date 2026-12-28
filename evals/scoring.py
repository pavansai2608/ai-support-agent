"""Scores the answers and applies the thresholds. No model is called here.

The thresholds were fixed in PLAN.md before any score existed. They are never lowered.
"""

import re
from dataclasses import dataclass

# Whole percentages, compared with integers so that no rounding can tip a result.
FULL = {"accuracy": 80, "language_accuracy": 70, "citation": 90, "hallucination": 5}
# The small set in CI has 12 questions.
CI = {"accuracy": 9, "citation": 10, "hallucination": 1}
CI_SIZE = 12

NATIVE_DIGITS = str.maketrans("०१२३४५६७८९౦౧౨౩౪౫౬౭౮౯", "0123456789" * 2)


@dataclass
class Outcome:
    id: str
    language: str
    correct: bool
    citation_ok: bool
    hallucinated: bool


def has_digits(reply: str, required: list[str]) -> bool:
    """Whether every number is in the reply as a whole number: "3" is not found in "300"."""
    text = reply.translate(NATIVE_DIGITS).replace(",", "")
    return all(re.search(rf"(?<!\d){number}(?!\d)", text) for number in required)


def score(
    question: dict,
    reply: str,
    gave_answer: bool,
    cited: set[tuple[str, int]],
    verdict: dict | None,
) -> Outcome:
    """`cited` holds (business, page) pairs. `verdict` is the judge's, for answers given."""
    if not question["answerable"]:
        # The only right move is not to answer: admit it, or pass it to a person.
        return Outcome(
            question["id"], question["language"], not gave_answer, not cited, gave_answer
        )
    judged = verdict or {}
    correct = (
        gave_answer and has_digits(reply, question["digits"]) and judged.get("correct") is True
    )
    cited_right = gave_answer and (question["business"], question["page"]) in cited
    # An unreadable verdict counts against the answer, never for it.
    hallucinated = gave_answer and judged.get("unsupported") is not False
    return Outcome(question["id"], question["language"], correct, cited_right, hallucinated)


def summarise(outcomes: list[Outcome]) -> dict:
    languages = sorted({outcome.language for outcome in outcomes})
    return {
        "total": len(outcomes),
        "accuracy": sum(o.correct for o in outcomes),
        "citation": sum(o.citation_ok for o in outcomes),
        "hallucination": sum(o.hallucinated for o in outcomes),
        "languages": {
            language: (
                sum(o.correct for o in outcomes if o.language == language),
                sum(o.language == language for o in outcomes),
            )
            for language in languages
        },
    }


def failures(summary: dict, subset: str) -> list[str]:
    """The thresholds that were missed. An empty list is a pass."""
    total = summary["total"]
    missed = []
    if subset == "ci":
        if total != CI_SIZE:
            return [f"the CI set has {total} results, not {CI_SIZE}"]
        if summary["accuracy"] < CI["accuracy"]:
            missed.append("accuracy")
        if summary["citation"] < CI["citation"]:
            missed.append("citation correctness")
        if summary["hallucination"] > CI["hallucination"]:
            missed.append("hallucination rate")
        return missed
    if not total:
        return ["there are no results"]
    if summary["accuracy"] * 100 < FULL["accuracy"] * total:
        missed.append("accuracy")
    for language, (correct, count) in summary["languages"].items():
        if correct * 100 < FULL["language_accuracy"] * count:
            missed.append(f"accuracy in {language}")
    if summary["citation"] * 100 < FULL["citation"] * total:
        missed.append("citation correctness")
    if summary["hallucination"] * 100 > FULL["hallucination"] * total:
        missed.append("hallucination rate")
    return missed
