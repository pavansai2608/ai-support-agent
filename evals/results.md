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
