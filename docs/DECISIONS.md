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

## One chat endpoint, one agent graph
`POST /v1/chat` replaces the phase 1 `/v1/ask`, so every channel goes through the same routing,
saving and (later) guardrails.

## The router is one small model call
It returns the route, the language and a standalone English version of the message. The English
version is used as a second search query and to resolve follow-ups.

## Script first, model second for language
Telugu and Hindi in their own scripts are recognised in Python. Only text in English letters relies
on the model's guess.

## Failures hand over to a person
If the models or the search database fail, or the step or time limit is hit, a ticket is opened and
the customer is told. A conversation has at most one open ticket.

## Fixed replies are not generated
Greetings, "I do not have that information" and the handoff notice are fixed text per language.

## Guardrails in layers
Patterns block common attack wordings in three languages without a model call. The router catches
other wordings. Whatever the model writes is then checked: it must cite a source it was given, and
may not contain keys, instructions, or phone numbers, emails or long numbers absent from the sources.

## Personal data becomes placeholders
Phone numbers, emails, Aadhaar-like numbers, card numbers and PANs are replaced before the models,
logs and message table see the text. The real values go only to the ticket's contact field.

## The score cutoff is deliberately low
On the dev set (`evals/dev_set.jsonl`), answerable questions scored 0.756 to 0.847 and unanswerable
ones 0.677 to 0.831. No cutoff separates them, so 0.72 only rejects clearly unrelated questions and
the model's "not in the sources" reply does the main work.

## Booking: the model reads, Python acts
The model only extracts the service, day and time the customer mentioned. Dates, clock times, free
slots and prices are computed in Python from the business's settings. A booking is written only
when the next message after the summary is a plain yes from a fixed list in three languages.

## The database prevents double booking
A Postgres exclusion constraint (`btree_gist`) refuses two live bookings of one business whose
times overlap, so two customers saying yes at once cannot both get the slot.

## Integrations call the REST APIs directly
Razorpay needs three calls and Google Calendar two, so no SDK was added; `google-auth` (already
installed as a dependency of the Gemini client) signs the Calendar requests. Only Razorpay test
keys are accepted.

## Payments are also checked by asking Razorpay
Two test payments were marked paid at Razorpay and neither produced a webhook call here. The app
therefore looks up recent unpaid links itself, by default every minute for 72 hours. The webhook
stays, because it is faster when it works. Both go through one function, so the amount and currency
are checked the same way and hearing of a payment twice does nothing. Links older than that are
not looked up, which keeps the number of calls small. `PAYMENT_CHECK_SECONDS=0` turns it off.

## "Can I talk in Telugu?" has a fixed answer
The question is about the assistant, not the business, so no document answers it and it used to
open a ticket. A pattern that must match the whole message answers it without a model call. A
question that only mentions a language, such as "does the doctor speak Telugu?", does not match.

## Calendar ids are set by the operator
The service account can see every calendar shared with it. If a business could type its own
calendar id through the API, it could point at another business's calendar.

## The widget is a page in a frame
`embed.js` adds only a button. The chat itself is a page served by the frontend inside an iframe,
so the host website cannot read the conversation and its styles cannot break the chat. It uses
the public widget key, which can do nothing but chat.

## WhatsApp replies are sent after the webhook answers
Meta delivers again when a webhook is slow or fails, so the message id is stored, the request is
answered at once and the reply is worked out afterwards. One sender's messages are answered one
at a time.

## WhatsApp is kept but switched off
Receiving, checking and answering messages works, but Meta refused to deliver the reply and
restricts the account until a registered business is verified, which this project does not have. A
channel that never replies is worse than no channel, so `WHATSAPP_ENABLED` is false by default and
a token alone does not turn it on. The code and its tests stay for a business that is verified.

## Voice is a custom LLM behind Vapi
Vapi handles the call, speech recognition and the voice. For each turn it asks the same agents for
text, so booking, guardrails and handoff behave as they do in chat. Only the caller's last words
are taken from the request; history comes from the database.

## Channel numbers are linked by the operator
Like calendar ids, a business cannot choose its own WhatsApp number id: all numbers deliver to one
webhook, so it could claim another business's customers.

## Tracing is off except where the app turns it on
The app turns LangChain's default tracing off and enables it only around the agent graph, with a
client that masks personal data. An environment variable alone cannot send unmasked text.

## The eval judges with a different model family
By default Groq answers and Gemini judges, so a model does not grade itself. Numbers are checked in code
first: a wrong fee is wrong whatever the judge says.

## The eval stops rather than guess
If any model call is refused, the run reports nothing and fails. A score from a run that was partly
answered by the fallback, or partly not answered, would mean nothing.

## Staff sign-in uses server-side sessions
A random token, stored only as a hash, with an expiry. Signing out deletes it, which a signed
token could not do. The web server keeps it in an HttpOnly cookie and calls the API itself, so
browser scripts never hold it and the API needs no cross-origin cookies.

## Signing in and out loads a fresh page
Next.js keeps pages already visited, hidden, in the document. A browser test found one business's
phone numbers still there after another signed in on the same tab. A full load drops them.

## Cost is tied to a conversation when the call is made
The conversation's id is held for the length of one reply and written on every model call in it.

## A second Gemini model as the last resort
Free daily limits are counted per model, and both first choices ran out on 2026-12-28. A third
provider, `gemini-3.1-flash-lite`, keeps the chat answering. It is not the main choice because
Google lists it for shutdown no earlier than 2027-05-07. `GEMINI_BACKUP_MODEL=` turns it off.

## A second Groq model before the second Gemini one
Groq counts its daily limit per model, so `qwen/qwen3.8-27b` still has requests when the two main
Groq models have none, and Groq refuses quickly where an overloaded Gemini can hang until the
timeout. Groq lists it as a preview model that may be withdrawn at short notice, so it is only a
backup. `GROQ_BACKUP_MODEL=` turns it off.

## The eval judge is one fixed model
The judge is `gemini-3.1-flash-lite`, set in `evals/run.py`, not in the app's settings, so that
runs are graded alike whatever model answers. `--backup` answers with that same model, which then
grades its own replies: the numbers and citations are still checked in code.

## Staff remove a document instead of editing it
Removing deletes its chunks from the vector store first, then the row, so an interrupted removal
can simply be tried again. A document still being read cannot be removed, because the import would
add its chunks afterwards.

## One open ticket per conversation, enforced by the database
A check before inserting lets two messages that arrive together both pass it. A partial unique
index does not; the slower one adds to the ticket the faster one opened.

## The widget is limited per visitor
All visitors of a website send the same widget key, so one busy visitor could use up the limit for
everyone. Each address is counted on its own, with a higher ceiling for the business as a whole.
