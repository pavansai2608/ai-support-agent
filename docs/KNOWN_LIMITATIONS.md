# Known limitations

- No booking, widget, WhatsApp, voice or dashboard yet. Booking requests become tickets.
- The fixed Telugu and Hindi replies have not been checked by a native speaker.
- Romanised Telugu or Hindi may be taken for the wrong language, especially in very short messages.
- Tickets can be created but not yet viewed or closed outside the database.
- Two messages sent at once in one conversation could open two tickets.
- No guardrail red-team tests or eval gate yet, so answer quality is not measured. A handful of
  end-to-end questions pass; that is not an accuracy number.
- Personal data is not masked yet. Questions are sent to Groq or Gemini as typed.
- A citation shows which chunk the model named. It does not prove the chunk supports the answer.
- Website import reads one page per request. It does not follow links or run JavaScript.
- Citations show the full address of an imported page, including its query string, to anyone
  using the widget key. Do not import links that contain a private token.
- Scanned PDFs are rejected. Telugu or Hindi text inside a PDF may be extracted badly.
- Documents cannot be deleted or replaced yet.
- Imports and rate limits live in the backend process, so only one backend instance is supported.
  An import interrupted by a restart is marked failed.
- Migrations run at backend startup.
- The local database password in `.env.example` is a placeholder for development only.
- Qdrant has no API key. Its port is bound to 127.0.0.1 only.
- The backend image is about 1.7 GB, mostly the embedding model and its runtime.
- Groq's free limits are low. Under load, requests move to Gemini, and if both refuse the API
  returns 503.
