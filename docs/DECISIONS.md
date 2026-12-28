# Design decisions

## Next.js for the frontend
The brief asks for an admin dashboard and an embeddable widget; one Next.js app serves both.

## Configuration only from the environment
`backend/settings.py` reads every value from environment variables. Docker Compose loads the root
`.env` through `include`, and only the variables a service needs are passed to Postgres.

## Database password is never part of a printable string
The connection URL is built with SQLAlchemy's `URL` type, which escapes special characters and hides
the password when printed. Health check failures log only the error type.

## Health reports each dependency
`/health` returns 503 with the name of the dependency that is down, so a container is not marked
healthy when it cannot reach Postgres or Qdrant.

## Migrations run when the backend starts
The backend container runs `alembic upgrade head` before serving. This assumes a single backend
instance.

## Qdrant runs as a non-root user
The `unprivileged` image variant is used.

## Embeddings run locally
`multilingual-e5-small` on ONNX Runtime through FastEmbed: no PyTorch, no per-request cost, and it
matches Telugu and Hindi questions to English documents. The revision is pinned and the files are
added to the image at build time.

## LlamaIndex for chunking and vector storage only
LlamaIndex splits text and writes to Qdrant. Retrieval goes through `TenantVectorStore`, which has
no way to search without a tenant.

## One LLM client
Every model call goes through `backend/llm/client.py`, which applies the timeout, retry limit, token
limit, cache, Groq-to-Gemini fallback and cost logging. Cache entries are separate per business.

## Cost is list price
The app records what the tokens would cost on a paid plan. Free-tier calls are not billed.

## Answers need a citation
A reply is accepted only if it cites at least one source that was actually sent to the model.

## Website import checks every address
The address and each redirect must resolve to a public IP, and the connection is made to that exact
IP, so a name cannot change between the check and the request.

## Two kinds of API key
The secret key manages documents and only its hash is stored. The widget key is public and can
only ask questions.
