# Evaluation data

Everything here is **synthetic**: the clinic and the clothing shop are invented for testing.

| File | What it is |
| --- | --- |
| `documents/` | The two businesses' documents. Regenerate with `uv run python evals/make_synthetic_docs.py`. |
| `questions_synthetic_v1.jsonl` | 60 questions, 20 in each of English, Hindi and Telugu, 5 of each unanswerable. 12 are marked for CI. |
| `dev_set.jsonl` | 15 separate questions, used for tuning the search cutoff. None is in the question set. |
| `redteam_cases.json` | Attack and misuse cases. |
| `run.py` | The eval runner. |
| `recorded_replies.json` | Model replies kept from earlier runs, reused only for an identical model and input. |
| `results.md` | Results of finished runs. |

The Telugu and Hindi questions have **not yet been reviewed** by a native speaker.

## Running it

Postgres and Qdrant must be running, and both `GROQ_API_KEY` and `GEMINI_API_KEY` set.

```bash
uv run python evals/run.py
```

```bash
uv run python evals/run.py --subset ci
```

To check that the gate can fail, run it with a deliberately broken prompt:

```bash
uv run python evals/run.py --subset ci --break-prompt
```

## Scoring

- An answerable question is **correct** when an answer was given, it holds every number the fact
  needs, and the judge agrees with the fact. An unanswerable one is correct only when no answer was
  given.
- **Citation correct**: the answer cites the page that holds the fact, or, for an unanswerable
  question, nothing is cited.
- **Hallucination**: the judge finds a statement the documents do not support, or an unanswerable
  question was answered. An unreadable verdict counts as one.

By default Groq answers with no fallback, and `gemini-3.1-flash-lite` judges. With `--backup` that
Gemini model answers as well as judges, so it grades itself; a score from such a run is about the
backup model only, and the report says which model answered. Thresholds are in `scoring.py`; they
were fixed before any score existed and are not lowered.

A run that stops, for example at a free limit, keeps the replies it got. Running the same command
again continues from there.
