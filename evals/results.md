# Evaluation results

Written by `evals/run.py`, newest at the bottom. A run that could not finish writes nothing.

No run has finished yet: the free model quota was used up on 2026-12-28, when the runner was built.

## 2026-12-28 13:35 UTC, full set: FAIL

Command: `uv run python evals/run.py --subset full --backup`
Answers: gemini-3.1-flash-lite (router gemini-3.1-flash-lite), no fallback. Judge: gemini-3.1-flash-lite.
Model calls: 12 new, 151 replayed.
Questions are synthetic; the Telugu and Hindi ones are not yet reviewed.

| Measure | Result |
| --- | --- |
| Answer accuracy | 55/60 (91.7%) |
| Accuracy, en | 18/20 |
| Accuracy, hi | 19/20 |
| Accuracy, te | 18/20 |
| Citation correctness | 55/60 (91.7%) |
| Hallucinations | 4/60 (6.7%) |

Below threshold: hallucination rate.

## 2026-12-28 14:04 UTC, full set: PASS

Command: `uv run python evals/run.py --subset full --backup`
Answers: gemini-3.1-flash-lite (router gemini-3.1-flash-lite), no fallback. Judge: gemini-3.1-flash-lite.
Model calls: 4 new, 159 replayed.
Questions are synthetic; the Telugu and Hindi ones are not yet reviewed.

| Measure | Result |
| --- | --- |
| Answer accuracy | 59/60 (98.3%) |
| Accuracy, en | 19/20 |
| Accuracy, hi | 20/20 |
| Accuracy, te | 20/20 |
| Citation correctness | 59/60 (98.3%) |
| Hallucinations | 0/60 (0.0%) |

## 2026-12-28 16:19 UTC, ci set: PASS

Command: `GROQ_MODEL=qwen/qwen3.8-27b GROQ_ROUTER_MODEL=qwen/qwen3.8-27b uv run python evals/run.py --subset ci`
Answers: qwen/qwen3.8-27b (router qwen/qwen3.8-27b), no fallback. Judge: gemini-3.1-flash-lite.
Model calls: 33 new, 0 replayed.
Questions are synthetic; the Telugu and Hindi ones are not yet reviewed.

| Measure | Result |
| --- | --- |
| Answer accuracy | 12/12 (100.0%) |
| Accuracy, en | 4/4 |
| Accuracy, hi | 4/4 |
| Accuracy, te | 4/4 |
| Citation correctness | 12/12 (100.0%) |
| Hallucinations | 0/12 (0.0%) |

## 2026-12-28 19:01 UTC, ci set: PASS

Command: `uv run python evals/run.py --subset ci`
Answers: openai/gpt-oss-120b (router openai/gpt-oss-20b), no fallback. Judge: gemini-3.1-flash-lite.
Model calls: 1 new, 32 replayed.
Questions are synthetic; the Telugu and Hindi ones are not yet reviewed.

| Measure | Result |
| --- | --- |
| Answer accuracy | 12/12 (100.0%) |
| Accuracy, en | 4/4 |
| Accuracy, hi | 4/4 |
| Accuracy, te | 4/4 |
| Citation correctness | 12/12 (100.0%) |
| Hallucinations | 0/12 (0.0%) |

## 2026-12-30 00:21 UTC, full set: PASS

Command: `uv run python evals/run.py --subset full`
Answers: openai/gpt-oss-120b (router openai/gpt-oss-20b), no fallback. Judge: gemini-3.1-flash-lite.
Model calls: 2 new, 163 replayed.
Questions are synthetic; the Telugu and Hindi ones are not yet reviewed.

| Measure | Result |
| --- | --- |
| Answer accuracy | 59/60 (98.3%) |
| Accuracy, en | 19/20 |
| Accuracy, hi | 20/20 |
| Accuracy, te | 20/20 |
| Citation correctness | 60/60 (100.0%) |
| Hallucinations | 0/60 (0.0%) |

## 2026-12-30 00:23 UTC, ci set: PASS

Command: `uv run python evals/run.py --subset ci`
Answers: openai/gpt-oss-120b (router openai/gpt-oss-20b), no fallback. Judge: gemini-3.1-flash-lite.
Model calls: 0 new, 33 replayed.
Questions are synthetic; the Telugu and Hindi ones are not yet reviewed.

| Measure | Result |
| --- | --- |
| Answer accuracy | 12/12 (100.0%) |
| Accuracy, en | 4/4 |
| Accuracy, hi | 4/4 |
| Accuracy, te | 4/4 |
| Citation correctness | 12/12 (100.0%) |
| Hallucinations | 0/12 (0.0%) |

## 2026-12-30 12:56 UTC, ci set: PASS

Command: `uv run python evals/run.py --subset ci`
Answers: openai/gpt-oss-120b (router openai/gpt-oss-20b), no fallback. Judge: gemini-3.1-flash-lite.
Model calls: 0 new, 33 replayed.
Questions are synthetic; the Telugu and Hindi ones are not yet reviewed.

| Measure | Result |
| --- | --- |
| Answer accuracy | 12/12 (100.0%) |
| Accuracy, en | 4/4 |
| Accuracy, hi | 4/4 |
| Accuracy, te | 4/4 |
| Citation correctness | 12/12 (100.0%) |
| Hallucinations | 0/12 (0.0%) |

## 2026-12-30 14:54 UTC, ci set: PASS

Command: `uv run python evals/run.py --subset ci`
Answers: openai/gpt-oss-120b (router openai/gpt-oss-20b), no fallback. Judge: gemini-3.1-flash-lite.
Model calls: 0 new, 33 replayed.
Questions are synthetic; the Telugu and Hindi ones are not yet reviewed.

| Measure | Result |
| --- | --- |
| Answer accuracy | 12/12 (100.0%) |
| Accuracy, en | 4/4 |
| Accuracy, hi | 4/4 |
| Accuracy, te | 4/4 |
| Citation correctness | 12/12 (100.0%) |
| Hallucinations | 0/12 (0.0%) |
