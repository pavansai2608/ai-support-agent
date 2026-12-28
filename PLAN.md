# PLAN: Multilingual AI Customer Support Agent

Status: **approved**. Written 2026-12-28 from BRIEF.md and the project rules.

## 1. Decisions already made

| Topic | Decision |
|---|---|
| Frontend | Next.js + TypeScript in `frontend/`, managed with npm |
| LLM | Groq by default, Gemini as fallback, both chosen through env variables |
| Embeddings | `intfloat/multilingual-e5-small` with FastEmbed (ONNX Runtime, no PyTorch), downloaded once at Docker build time and cached in CI |
| Integrations | Google Calendar, WhatsApp Cloud API, Vapi, Razorpay test mode, LangSmith |
| Missing keys | Groq and Gemini are required: stop and ask. The others: use a local fake, skip the live test loudly, list it in `docs/KNOWN_LIMITATIONS.md` and `docs/PENDING_LIVE_TESTS.md`, run it once the key is added |
| Eval set | Drafted from synthetic documents, reviewed by the owner in Telugu and Hindi, then frozen |
| Dashboard login | Email + password per business, hashed, with a secure session cookie |
| Repo | Public, `pavansai2608/ai-support-agent` |
| UI kit | Tailwind CSS, shadcn/ui and Lucide icons, added with the first real page (Phase 5) |

## 2. Checked before planning

- The main Python packages resolve together on Python 3.11, without PyTorch.
- FastEmbed does not list `multilingual-e5-small`, but has `add_custom_model` to register it. The model is MIT licensed.
  We use the standard 470 MB ONNX file. The 118 MB quantized file is built for AVX-512 (Intel/AMD), not arm64.
- Groq's deprecations page says its Llama 3.1 and 3.3 chat models were shut down in August 2026. Planned models:
  `openai/gpt-oss-120b` for answers and tools, `openai/gpt-oss-20b` for routing.
- Port 8000 on this machine is used by another project, so the backend defaults to host port 8010 (set in env).

**Main risk: Groq limits.** Groq's docs list 10 requests/minute, 100 requests/day, 8K tokens/minute and
200K tokens/day for each of these models. The page did not make clear which plan that is; the limits page in the
Groq console shows the real numbers for the account. The plan is built to work within them:
- At most 2 LLM calls for a normal FAQ reply: one to route, one to answer, on different models.
- Identical calls are cached. Eval runs can pause and resume, so a full run may take more than one day.
- Free-tier limits for Gemini Flash are not in its public docs. The exact Gemini model is picked in Phase 1 with the real key.

## 3. Architecture

```mermaid
flowchart LR
  W[Web widget] --> API
  WA[WhatsApp Cloud API] --> API
  V[Vapi voice] --> API
  D[Admin dashboard] --> API
  API[FastAPI] --> G1[Input guardrails]
  G1 --> S{Supervisor}
  S --> F[FAQ agent]
  S --> B[Booking agent]
  S --> H[Handoff agent]
  F --> Q[(Qdrant)]
  B --> C[Google Calendar]
  B --> R[Razorpay]
  H --> P[(Postgres)]
  F --> G2[Output guardrails]
  B --> G2
  H --> G2
  G2 --> API
```

Every channel calls the same agent graph, so routing, guardrails and logging exist once.

### Folder layout

From the brief: `backend/{api,agents,rag,guardrails,tenants}`, `frontend/`, `evals/`, `infra/`, `docs/`.

**Additions that need approval:** `backend/llm` (one client for all LLM calls), `backend/db` (models, migrations),
`backend/integrations` (Calendar, Razorpay), `backend/channels` (WhatsApp, Vapi), `backend/tests`, and
`.github/workflows`. `pyproject.toml` and `uv.lock` sit at the repo root so the required commands run from there.

### Key design choices

- **Tenant isolation:** every table has `tenant_id`, and data access goes through functions that require a tenant.
  Qdrant uses one collection with a mandatory tenant filter. Tests prove tenant A cannot read tenant B in either store.
- **Three credentials per business:** a secret API key (stored hashed) for servers, a public widget key that can only
  chat, and staff logins. Businesses are created with a command, not a public sign-up page.
- **Search across languages:** the routing call also returns an English search query. We search with both the original
  and the English text, at no extra LLM call.
- **Low confidence:** hand off when search scores are weak, the model says the sources do not answer, or a cited chunk
  was not among those retrieved. The score cutoff is tuned on a separate dev set, never on the eval set.
- **Personal data:** phone numbers, emails and Aadhaar-like numbers become placeholders before text reaches the LLM,
  logs, traces or stored messages. Python puts the real values back only for booking and ticket fields.
- **Money:** prices come from the business's service list in Postgres, in integer paise. The LLM picks a service and
  never supplies an amount.
- **Actions need a yes:** the booking agent repeats the details and waits for the customer to confirm.
- **Website import:** blocks private and internal addresses (also after redirects) and limits pages, size and time.
- **Widget:** a small script opens an iframe served by Next.js, so CORS only has to allow our own frontend.

## 4. Frontend design

The UI must look hand-designed and product-quality. These steps apply to every page, including the widget,
the demo site and the dashboard.

1. Before building or changing a page, load the design skills (`frontend-design`, `ui-ux-pro-max`, `dataviz` for
   every chart, and any other that fits). If guidance is missing, find it in official design-system docs or
   well-known UI references. Report in one line which were used.
2. Before the first page, write `docs/DESIGN.md`: one visual direction for an Indian small-business tool (clean,
   trustworthy, practical), a small palette, one or two fonts that render Telugu and Devanagari, and a spacing scale.
3. Real content written for the actual users. Dense, useful layouts. Designed empty, loading and error states.
4. Responsive on mobile and accessible: contrast, keyboard use, labels.
5. Avoid purple-blue gradients, generic hero sections, emoji icons, glassmorphism, centred-everything layouts and
   grids of identical cards.
6. Before a UI phase is done: open each page in a browser, take desktop and mobile screenshots, review them against
   `docs/DESIGN.md` and the skills, fix what looks generic, and show the screenshots.

## 5. Phases

Each phase must also pass the full Definition of done and the security review, then be committed, merged and pushed.
Red-team tests apply from Phase 3 and the eval gate from Phase 6. Earlier reports will say "not built yet".

### Phase 0: Setup
- Git, public GitHub repo, `.gitignore`, `.env.example`, uv with Python 3.11, ruff, pytest.
- FastAPI health endpoint, Postgres with migrations, Qdrant, minimal Next.js page, Dockerfiles, compose with health checks.
- GitHub Actions: lint, tests, frontend checks, Docker build. README with CI badge, starter docs.

**Done when:** compose starts 4 healthy services, the health endpoint confirms Postgres and Qdrant are reachable, and CI is green on `main`.

### Phase 1: Tenants and RAG (needs Groq and Gemini keys)
- Tenants, API keys, staff users; a command to create a business.
- PDF upload and website import with status tracking; chunks keep page number or URL.
- Embedding model baked into the image at a pinned revision, using the `query:` and `passage:` prefixes E5 expects.
- LLM client: timeout, limited retries, token cap, cache, Groq to Gemini fallback, and a log of latency, tokens and cost.
- An endpoint that answers from the documents with citations. Two synthetic businesses (a clinic and a clothing shop).

**Done when:** a real PDF and a real web page are ingested, questions in all 3 languages get answers citing the right page or URL,
the isolation tests pass, and a forced Groq failure falls back to Gemini.

### Phase 2: Agents
- One LangGraph module with the state, step limit, retries and timeouts: supervisor, FAQ agent, handoff agent.
- Language detection, including Telugu and Hindi typed in English letters; replies in the customer's language.
- Conversations and messages saved; handoff creates a ticket.

**Done when:** tests cover routing, retries and the step limit, and real chats in 3 languages show one FAQ answer and one created ticket each.

### Phase 3: Guardrails
- Input checks for injection, jailbreak and off-topic text. Retrieved text is always treated as data.
- Personal-data placeholders, output checks for leaks and invalid citations, "I don't know" plus handoff.
- Red-team file with cases in all 3 languages, including an injection hidden in an uploaded PDF.

**Done when:** every red-team case is blocked or handled, a small set also passes against the real model, and no raw personal data appears in logs.

### Phase 4: Booking and payments
- Google Calendar through a service account: find free slots, confirm, create the event, in India time. Double booking is prevented in the database.
- Razorpay test payment link. The webhook checks the signature and amount, ignores repeats, and marks the booking paid.
- Red-team cases for price changes and unconfirmed actions.

**Done when:** a chat books a slot, returns a payment link, and a signed webhook marks it paid. This runs live if keys exist, otherwise on fakes and listed as pending.

### Phase 5: Channels
- **Design first:** `docs/DESIGN.md` and the UI kit, before any page.
- **Widget:** chat page, embed script and demo site, tested with Playwright.
- **WhatsApp:** verified and signed webhook, quick acknowledgement, duplicate messages ignored, reply sent.
- **Voice:** Vapi connected to the same agent graph with short spoken replies. Telugu speech support is checked first and reported honestly.
- Rate limits on all public endpoints.

**Done when:** Playwright completes a widget chat, the design review in section 4 is done with desktop and mobile
screenshots, and WhatsApp and voice pass live or on fakes and are listed as pending.
Live webhooks need a public URL. I will ask before opening a tunnel.

### Phase 6: Tracing and evals
- LangSmith trace for every agent step, with personal data masked. The app also works without a LangSmith key.
- 60 synthetic questions (20 per language, at least 5 of each unanswerable), plus a separate 15-question dev set.
- **One planned stop:** the owner reviews the Telugu and Hindi questions, then the set is frozen.
- `uv run python evals/run.py` prints the report and appends it to `evals/results.md`. Groq answers with fallback off, and Gemini judges with a fixed rubric.

| Metric | Full run (60) | CI subset (12, 4 per language) |
|---|---|---|
| Answer accuracy | at least 80%, and 70% in each language | at least 9 of 12 |
| Citation correctness | at least 90% | at least 10 of 12 |
| Hallucination rate | at most 5% | at most 1 of 12 |

These thresholds are set now, before any score is known, and are not lowered later. CI reuses cached responses only when the model,
prompt and input are identical. If the quota runs out, the gate fails rather than passes.

**Done when:** a full run meets the thresholds, the CI gate is green, and a deliberately broken prompt makes the gate fail.

### Phase 7: Dashboard
- Staff login, conversations, unanswered questions with their tickets, cost per conversation, response time.
- A documents page for uploading PDFs and adding URLs. It is not in the brief's dashboard list, but its goal needs it.
- Cost is shown as list price from logged tokens and labelled that way, because free-tier usage is not billed.

**Done when:** Playwright signs in, uploads a document and views each page with real data, staff of one business cannot
open another's data, and the design review in section 4 is done with desktop and mobile screenshots.

### Phase 8: Deploy notes and final check
- Production Docker settings, `docs/DEPLOY_AWS.md` with architecture, secrets, HTTPS, backups and a cost outline. Nothing is deployed.
- Final pass over the README, decisions, limitations and pending live tests.

**Done when:** a fresh clone starts using only the README, and every number in the docs matches a recorded run.

## 6. What the owner needs to provide

Keys go into `.env` by hand and are never pasted into chat. Phase 0 creates `.env.example` with every name.

| Before | Needed | If missing |
|---|---|---|
| Phase 1 | Groq key, Gemini key, in `.env` and as GitHub Actions secrets | Stop and ask |
| Phase 4 | Google service account file with a test calendar shared to it; Razorpay test keys and webhook secret | Fake, listed as pending |
| Phase 5 | WhatsApp token, phone number ID, app secret, verify token; Vapi key | Fake, listed as pending |
| Phase 6 | LangSmith key; review of the Telugu and Hindi questions | Key: listed as pending. Review: stop and ask |

## 7. Known limits of this design

- Rate limits are kept in memory and imports run inside the backend process, so it supports one backend instance.
- `multilingual-e5-small` is a small model. If Telugu retrieval is weak, the evals will show it and it will be reported.
- Scanned PDFs without a text layer are rejected with a clear message. OCR is not included.
