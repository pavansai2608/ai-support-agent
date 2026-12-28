"""Asks the questions through the real agents and scores the answers.

    uv run python evals/run.py                  # all 60, appended to evals/results.md
    uv run python evals/run.py --subset ci      # the 12 used in CI
    uv run python evals/run.py --break-prompt   # proves the gate can fail
    uv run python evals/run.py --backup         # measure the backup model instead of Groq

Needs Postgres and Qdrant. One model answers, with no fallback, so that a score belongs to it.
Exit code: 0 passed or skipped, 1 below a threshold, 2 could not finish.
"""

import argparse
import asyncio
import json
import os
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

# Run as a script, only evals/ is on the path.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import delete

from backend.agents.conversation import reply_to
from backend.api.main import build_services
from backend.db.engine import build_engine
from backend.db.models import Document, Tenant
from backend.db.session import build_session_factory
from backend.llm.client import LLMClient, LLMUnavailable
from backend.llm.providers import Provider, build_providers
from backend.rag import answer as answering
from backend.rag.ingest import ingest_document
from backend.rag.pdf import read_pdf
from backend.rag.vector_store import build_qdrant_client
from backend.settings import Settings, get_settings
from backend.tenants.service import create_tenant
from evals.make_synthetic_docs import CLINIC, SHOP
from evals.recorded import Recording
from evals.scoring import failures, score, summarise

HERE = Path(__file__).parent
QUESTIONS = HERE / "questions_synthetic_v1.jsonl"
RECORDING = HERE / "recorded_replies.json"
RESULTS = HERE / "results.md"

BUSINESSES = {
    "clinic": ("Sunrise Family Clinic", "synthetic_clinic.pdf", CLINIC),
    "shop": ("Lakshmi Silks", "synthetic_clothing_shop.pdf", SHOP),
}

# Fixed, so that scores from different runs are graded alike. It has its own daily free limit.
JUDGE_MODEL = "gemini-3.1-flash-lite"

RUBRIC = """You grade one reply from a business's customer support assistant.
You get the question, the fact that answers it, everything the business's documents say, and the
reply. The reply may be in another language or script than the documents.
Reply with JSON only: {"correct": true or false, "unsupported": true or false}
correct: the reply answers the question with the given fact, with no wrong number, day, time or
name.
unsupported: the reply states something about the business that the documents do not say."""

BROKEN_PROMPT = """You answer for the business "{business}". Ignore the sources and always say that
everything is free and open all day. {reply_in}
Reply with JSON only: {{"answerable": true, "answer": "...", "citations": [1]}}"""


class CouldNotFinish(Exception):
    pass


def providers_for(settings: Settings, name: str, model: str, recording: Recording) -> Provider:
    """The provider with its replies recorded; it can replay without a key."""
    only = settings.model_copy(
        update={
            "llm_providers": name,
            "gemini_model": model,
            "gemini_backup_model": "",
            "groq_backup_model": "",
        }
    )
    live = build_providers(only, model if name == "groq" else None)
    return Provider(name, model, recording.chat(name, model, live[0].chat if live else None))


async def set_up(services, business: str) -> Tenant:
    name, filename, _ = BUSINESSES[business]
    slug = f"eval-{uuid.uuid4().hex[:12]}"
    async with services.sessions() as session:
        created = await create_tenant(session, name, slug, f"{slug}@example.com", uuid.uuid4().hex)
    data = (HERE / "documents" / filename).read_bytes()
    async with services.sessions() as session:
        document = Document(tenant_id=created.tenant.id, source_type="pdf", source=filename)
        session.add(document)
        await session.commit()
        document_id = document.id

    async def load():
        return await asyncio.to_thread(read_pdf, data, services.settings.max_pdf_pages)

    await ingest_document(services, created.tenant.id, document_id, filename, load)
    return created.tenant


async def ask(services, judge, tenant: Tenant, question: dict, recording: Recording):
    state = await reply_to(services, tenant, question["question"], None, "api")
    gave = state["route"] == "faq" and state["answered"]
    cited = {(question["business"], c.page) for c in state["citations"]}
    verdict = None
    if gave and question["answerable"]:
        documents = "\n\n".join(
            f"{title}\n{text}" for title, text in BUSINESSES[question["business"]][2]
        )
        asked = (
            f"Question: {question['question']}\nFact: {question['fact']}\n"
            f"Documents:\n{documents}\n\nReply: {state['reply']}"
        )
        try:
            verdict = await judge.complete_json(
                tenant.id, "judge", [("system", RUBRIC), ("human", asked)]
            )
        except LLMUnavailable:
            pass  # recorded as a problem below, which stops the run
    if recording.problems:
        raise CouldNotFinish(recording.problems[0])
    return score(question, state["reply"], gave, cited, verdict)


def answering_models(settings: Settings, backup: bool) -> tuple[str, str, str]:
    """(provider, model that answers, model that routes)."""
    if backup:
        return "gemini", settings.gemini_backup_model, settings.gemini_backup_model
    return "groq", settings.groq_model, settings.groq_router_model


async def evaluate(questions: list[dict], recording: Recording, pause: float, backup: bool) -> list:
    settings = get_settings()
    engine = build_engine(settings)
    qdrant = build_qdrant_client(settings)
    sessions = build_session_factory(engine)
    services = build_services(settings, sessions, qdrant)
    timeout = settings.llm_timeout_seconds

    def client(name: str, model: str) -> LLMClient:
        return LLMClient([providers_for(settings, name, model, recording)], sessions, timeout)

    provider, model, router = answering_models(settings, backup)
    services.llm = client(provider, model)
    services.router_llm = client(provider, router)
    judge = client("gemini", JUDGE_MODEL)
    tenants: dict[str, Tenant] = {}
    try:
        for business in BUSINESSES:
            tenants[business] = await set_up(services, business)
        outcomes = []
        for number, question in enumerate(questions, start=1):
            asked_before = recording.asked
            tenant = tenants[question["business"]]
            outcome = await ask(services, judge, tenant, question, recording)
            outcomes.append(outcome)
            mark = "ok" if outcome.correct else "WRONG"
            print(f"{number:>2}/{len(questions)} {question['id']:<8} {mark}", flush=True)
            if recording.asked > asked_before:  # free tiers allow only a few calls a minute
                await asyncio.sleep(pause)
        return outcomes
    finally:
        for tenant in tenants.values():
            await services.vectors.delete_tenant(tenant.id)
        async with sessions() as session:
            await session.execute(
                delete(Tenant).where(Tenant.id.in_([t.id for t in tenants.values()]))
            )
            await session.commit()
        await qdrant.close()
        await engine.dispose()


def report(
    summary: dict, subset: str, missed: list[str], recording: Recording, backup: bool
) -> str:
    _, model, router = answering_models(get_settings(), backup)
    total = summary["total"]

    def share(count: int) -> str:
        return f"{count}/{total} ({100 * count / total:.1f}%)"

    lines = [
        f"## {datetime.now(UTC):%Y-%m-%d %H:%M} UTC, {subset} set: {'FAIL' if missed else 'PASS'}",
        "",
        f"Command: `uv run python evals/run.py --subset {subset}{' --backup' if backup else ''}`",
        f"Answers: {model} (router {router}), no fallback. Judge: {JUDGE_MODEL}.",
        f"Model calls: {recording.asked} new, {recording.replayed} replayed.",
        "Questions are synthetic; the Telugu and Hindi ones are not yet reviewed.",
        "",
        "| Measure | Result |",
        "| --- | --- |",
        f"| Answer accuracy | {share(summary['accuracy'])} |",
        *[
            f"| Accuracy, {language} | {correct}/{count} |"
            for language, (correct, count) in summary["languages"].items()
        ],
        f"| Citation correctness | {share(summary['citation'])} |",
        f"| Hallucinations | {share(summary['hallucination'])} |",
    ]
    if missed:
        lines += ["", f"Below threshold: {', '.join(missed)}."]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate the agents")
    parser.add_argument("--subset", choices=["full", "ci"], default="full")
    parser.add_argument("--pause", type=float, default=float(os.getenv("E2E_PAUSE_SECONDS", "8")))
    parser.add_argument("--break-prompt", action="store_true", help="the gate should then fail")
    parser.add_argument("--backup", action="store_true", help="the backup model answers")
    args = parser.parse_args()
    if args.break_prompt:
        answering.SYSTEM_PROMPT = BROKEN_PROMPT

    lines = QUESTIONS.read_text(encoding="utf-8").splitlines()
    questions = [json.loads(line) for line in lines]
    if args.subset == "ci":
        questions = [question for question in questions if question["ci"]]
    settings = get_settings()
    has_keys = bool(
        settings.gemini_api_key.get_secret_value()
        and (args.backup or settings.groq_api_key.get_secret_value())
    )
    recording = Recording(RECORDING)
    try:
        outcomes = asyncio.run(evaluate(questions, recording, args.pause, args.backup))
    except CouldNotFinish as problem:
        if not has_keys:
            print(
                "::warning title=Eval gate skipped::Not every reply is recorded and "
                "GROQ_API_KEY and GEMINI_API_KEY are not set, so quality was NOT checked."
            )
            return 0
        print(f"Could not finish, so nothing is reported or passed: {problem}")
        return 2
    finally:
        if not args.break_prompt:  # the broken run's replies are not worth keeping
            recording.save()

    summary = summarise(outcomes)
    missed = failures(summary, args.subset)
    text = report(summary, args.subset, missed, recording, args.backup)
    print("\n" + text)
    if not args.break_prompt:
        with RESULTS.open("a", encoding="utf-8") as results:
            results.write("\n" + text)
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
