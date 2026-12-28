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
