# Known limitations

- Only the setup is built: there is no document search, agent, channel or dashboard yet.
- There are no guardrail red-team tests or eval gate yet; CI does not check answer quality.
- Migrations run at backend startup, so only one backend instance is supported.
- The local database password in `.env.example` is a placeholder for development only.
- Qdrant has no API key. Its port is bound to 127.0.0.1 only.
