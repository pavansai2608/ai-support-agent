# Multilingual support agent

[![CI](https://github.com/pavansai2608/ai-support-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/pavansai2608/ai-support-agent/actions/workflows/ci.yml)

A customer support agent for Indian small businesses. A business uploads its documents or website,
and the agent answers customers in Telugu, Hindi or English, takes actions such as bookings, and
hands over to a person when it is unsure.

**Status:** every phase in the plan is built. A business can add PDFs and web pages; customers get cited
answers in Telugu, Hindi or English through a website chat widget, voice or the API,
book a time and get a payment link, or reach a person. Staff see conversations, tickets, cost and
reply times on a dashboard.

Not finished:

- The Telugu and Hindi evaluation questions and widget wording have not been checked by a native
  speaker.
- WhatsApp is built and tested but switched off. On 2026-12-29 a message from a phone reached the
  app and was answered, but Meta refused to deliver the reply (error 131005) and marks the account
  as restricted until the business is verified. Verification needs documents of a registered
  business, and this project does not have one. The code stays, behind `WHATSAPP_ENABLED`.
- Razorpay's webhook did not arrive after two test payments (2026-12-29 and 2026-12-30), so the app
  also asks Razorpay about unpaid links once a minute.
- Voice has worked on one real call, in English only. Nothing has been deployed.
- Google Calendar and LangSmith work: a slot booked by chat showed as busy on the calendar, and
  a chat showed up as a trace with its phone number masked.

[Pending live tests](docs/PENDING_LIVE_TESTS.md) lists what is left. See [PLAN.md](PLAN.md).

## Architecture

```mermaid
flowchart LR
  W[Web widget] --> API
  WA[WhatsApp, switched off] -.-> API
  V[Voice] --> API
  D[Admin dashboard] --> API
  API[FastAPI] --> G[Guardrails] --> S{Supervisor}
  S --> F[FAQ agent] --> Q[(Qdrant)]
  S --> B[Booking agent] --> C[Calendar and payments]
  S --> H[Handoff agent] --> P[(Postgres)]
```

## Run it

Needs Docker, [uv](https://docs.astral.sh/uv/) and Node 24 or newer.

```bash
cp .env.example .env
```

Put a `GROQ_API_KEY` and a `GEMINI_API_KEY` in `.env`.

```bash
docker compose -f infra/docker-compose.yml up --build
```

The API health check is at <http://localhost:8010/health> and the web page at
<http://localhost:3000>. Ports can be changed in `.env`.

## Try it

Create a business. This prints its secret API key, widget key and staff password once.

```bash
docker compose -f infra/docker-compose.yml exec backend python -m backend.tenants.create --name "Sunrise Family Clinic" --slug sunrise --email owner@example.com
```

Add a document (`KEY` is the secret key printed above):

```bash
curl -F "file=@evals/documents/synthetic_clinic.pdf;type=application/pdf" -H "Authorization: Bearer $KEY" http://localhost:8010/v1/documents/pdf
```

Ask a question:

```bash
curl -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" -d '{"message": "పిల్లల డాక్టర్ ఫీజు ఎంత?"}' http://localhost:8010/v1/chat
```

Send the returned `conversation_id` back with the next message to continue the conversation.

### Booking

Switch booking on by saying when the business is open and what it offers. Prices are in paise.

```bash
curl -X PUT -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" -d '{"opens": "09:00", "closes": "20:00", "closed_weekdays": [6], "services": [{"name": "Dentist consultation", "price_paise": 30000, "minutes": 30}]}' http://localhost:8010/v1/booking-settings
```

A customer can then write "Book a dentist tomorrow at 5 pm". To try payments without Razorpay
keys, set `FAKE_PAYMENTS=true` in `.env`; the links it makes do not work.

A booking becomes paid when Razorpay's webhook says so, or when the app finds out by asking
Razorpay. It asks every `PAYMENT_CHECK_SECONDS`, for `PAYMENT_CHECK_HOURS` after the booking.

To put bookings on a Google Calendar:

1. In Google Cloud, enable the Calendar API, create a service account and download a JSON key.
   Keep the file outside this folder.
2. Share the calendar with the service account's address, allowing it to change events.
3. Set `GOOGLE_SERVICE_ACCOUNT_FILE` in `.env` to the full path of the key file, and restart.
4. Link the calendar to a business:

```bash
docker compose -f infra/docker-compose.yml exec backend python -m backend.tenants.set_calendar --slug <slug> --calendar-id <calendar id>
```

### Website chat widget

Add the chat to any page with the widget key, and set `CORS_ORIGINS` to include the frontend's
address:

```html
<script src="http://localhost:3000/embed.js" data-key="pk_..." defer></script>
```

A demo clinic page that does this is at `http://localhost:3000/demo?key=pk_...`. The design is
described in [docs/DESIGN.md](docs/DESIGN.md).

### WhatsApp and voice

The WhatsApp webhook is `/v1/webhooks/whatsapp`; Vapi's custom LLM URL is
`/v1/voice/<business slug>`. Both need a public address and keys; the steps are in
[pending live tests](docs/PENDING_LIVE_TESTS.md). WhatsApp is off by default; to use it, set
`WHATSAPP_ENABLED=true` and its keys. To try it without a Meta account, set only
`FAKE_WHATSAPP=true`, and replies are written to the log.

A web page is added with `POST /v1/documents/url` and `{"url": "https://..."}`. Interactive API
documentation is at <http://localhost:8010/docs>.

## Staff dashboard

Sign in at http://localhost:3000/login with the email and password of the business's staff user.
Creating a business (above) prints them; the password is shown once.

- **Overview**: conversations per day, questions, how many were passed on, reply times and model
  cost at list price, over 7, 30 or 90 days.
- **Conversations**: each one with its messages, cost and reply times.
- **Passed to you**: what the assistant could not do, with the contact the customer gave. Mark a
  request as done once dealt with.
- **Documents**: upload a PDF, add a web page, or remove one that is out of date.

Over HTTPS keep `SECURE_COOKIES=true`; `false` is for local HTTP only.

A forgotten password is reset by whoever runs the server. It also signs that person out
everywhere:

```bash
docker compose -f infra/docker-compose.yml exec backend python -m backend.tenants.set_password --email owner@example.com
```

## Tests

Install the packages, then download the embedding model once (about 490 MB):

```bash
uv sync
```

```bash
uv run python -m backend.rag.model_files models_cache/e5-small
```

The integration tests need Postgres and Qdrant running:

```bash
docker compose -f infra/docker-compose.yml up -d --wait postgres qdrant
```

```bash
uv run ruff check . && uv run ruff format --check . && uv run pytest
```

The end-to-end tests need the whole stack running, and a browser for the widget and dashboard tests
(`uv run playwright install chromium`, once). They call the real models and are skipped,
with a message, when the keys are missing:

```bash
uv run pytest -m e2e
```

Free model tiers allow only a few calls a minute. If calls are being refused, pace the run:

```bash
E2E_PAUSE_SECONDS=5 uv run pytest -m e2e
```

Frontend checks, run inside `frontend/` after `npm ci`:

```bash
npm run lint && npm run build && npx tsc --noEmit
```

## Guardrails

Attack and misuse cases are listed in [evals/redteam_cases.json](evals/redteam_cases.json) in
English, Hindi and Telugu. Cases marked `pattern` run in every test run; cases marked `model` run
against the real models with `uv run pytest -m e2e`.

## Evaluation

```bash
uv run python evals/run.py
```

60 synthetic questions in English, Hindi and Telugu, scored for answer accuracy, citation
correctness and hallucinations. How it scores and what must pass is in
[evals/README.md](evals/README.md); every finished run is in [evals/results.md](evals/results.md).

Full runs of all 60 questions:

| Measure | Main model, 2026-12-30 | Backup model, 2026-12-28 |
| --- | --- | --- |
| Answered by | `openai/gpt-oss-120b` | `gemini-3.1-flash-lite` |
| Answer accuracy | 59/60 (98.3%) | 59/60 (98.3%) |
| Citation correctness | 60/60 (100.0%) | 59/60 (98.3%) |
| Hallucinations | 0/60 | 0/60 |
| Command | `uv run python evals/run.py --subset full` | `uv run python evals/run.py --subset full --backup` |

The Groq backup model (`qwen/qwen3.8-27b`) answered all 12 questions of the small set correctly,
with 12 correct citations and no hallucinations, the same day.

Read these numbers with their limits:

- `gemini-3.1-flash-lite` judged both runs, so the backup model judged its own answers.
- The main model's run was spread over several attempts because of Groq's daily limit. Each
  attempt reused the replies already recorded; no question was asked again for a better answer.
- The main model's one miss: asked for weekday hours, it said Monday to Friday where the document
  says Monday to Saturday.
- The first run on 2026-12-28 failed: 4 of 60 replies said a business did not offer something its
  documents never mention. A general rule was added to the prompt and the same questions passed,
  so this set helped tune what it measures.
- The questions are synthetic, and the Telugu and Hindi ones are not yet reviewed.

CI runs 12 of the questions as a gate. Without model keys or recorded replies it is skipped with a
warning.

## Tracing

Set `LANGSMITH_API_KEY` to send a trace of each agent step to LangSmith. Phone numbers, email
addresses and Aadhaar-like numbers are replaced before upload, and the caller's own number and
contact details are left out altogether. Without a key nothing is sent.

## More

- [Deploying on AWS](docs/DEPLOY_AWS.md) (notes only; not deployed)
- [Pending live tests](docs/PENDING_LIVE_TESTS.md)
- [Design decisions](docs/DECISIONS.md)
- [Known limitations](docs/KNOWN_LIMITATIONS.md)
