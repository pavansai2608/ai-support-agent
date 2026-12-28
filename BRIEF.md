# BRIEF — Multilingual AI Customer Support Agent (Indian small businesses)

Goal: a business uploads its documents/website and gets an AI agent that answers customers in Telugu, Hindi or English on a website widget, WhatsApp and voice, takes actions, and hands over to a human when unsure.

## Stack
FastAPI backend, LangGraph agents, LlamaIndex RAG, Qdrant vector DB, Postgres, Next.js (TypeScript) frontend, Docker Compose. LLM: Gemini or Groq free tier (configurable). Tracing: LangSmith.

## Folder layout
backend/ (api, agents, rag, guardrails, tenants), frontend/ (Next.js admin dashboard + embeddable chat widget), evals/, infra/docker-compose.yml, docs/.

## Features
1. RAG: ingest PDFs and website URLs per business; answers cite the source chunk/page.
2. Multi-agent (LangGraph): supervisor routes to FAQ agent, booking agent (Google Calendar API) and handoff agent (creates a ticket).
3. Multilingual: detect language, reply in the same language.
4. Channels: chat widget, WhatsApp via the official WhatsApp Business Cloud API (Meta test number; webhook in FastAPI), voice via Vapi.
5. Guardrails: prompt-injection blocking, personal-data masking, "I don't know" + handoff when confidence is low.
6. Multi-tenant: each business has its own data and API key; tests prove isolation.
7. LangSmith tracing of every agent step.
8. Evaluation: evals/ test set, at least 50 questions across 3 languages; scores answer accuracy, citation correctness, hallucination rate; `uv run python evals/run.py` prints a report.
9. Admin dashboard (Next.js): conversations, unanswered questions, cost per conversation, response time.
10. Payments: the booking agent can send a Razorpay payment link (test mode) for a booking or order, and a payment webhook marks it paid.
11. Deploy-ready: Dockerfiles, compose, AWS deployment notes in docs/.

## Suggested phases (refine in PLAN.md)
0 setup → 1 RAG + tenants → 2 agents → 3 guardrails → 4 channels (widget, WhatsApp, voice) → 5 tracing + evals → 6 dashboard → 7 deploy docs.
