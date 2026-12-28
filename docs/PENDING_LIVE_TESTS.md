# Pending live tests

Checks that need something only the project owner can provide. Until then the feature runs against
a fake and has not been verified against the real service.

## Google Calendar
- [ ] Create a service account, download its key file and share a test calendar with its email
      address, allowing it to change events.
- [ ] Set `GOOGLE_SERVICE_ACCOUNT_FILE` (a path the backend can read; under Docker the file must
      also be mounted into the container) and `GOOGLE_CALENDAR_ID`.
- [ ] `uv run pytest -m e2e backend/tests/e2e/test_live_integrations.py -k calendar -rs`
- [ ] Link the calendar to a business:
      `python -m backend.tenants.set_calendar --slug <slug> --calendar-id <id>`

## Razorpay (test mode)
- [ ] Set `RAZORPAY_KEY_ID` (`rzp_test_...`), `RAZORPAY_KEY_SECRET`, and `FAKE_PAYMENTS=false`.
- [ ] `uv run pytest -m e2e backend/tests/e2e/test_live_integrations.py -k razorpay -rs`
- [ ] Add a webhook for `payment_link.paid` to `https://<public address>/v1/webhooks/razorpay` and
      set the same secret in `RAZORPAY_WEBHOOK_SECRET`. This needs a public address.
- [ ] Pay a test link and check the booking changes to `paid`.

## WhatsApp Cloud API
- [ ] In a Meta app, add WhatsApp and set `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_APP_SECRET`,
      `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_TEST_RECIPIENT` and `FAKE_WHATSAPP=false`.
- [ ] Send a message from the recipient's phone to the test number, then
      `uv run pytest -m e2e backend/tests/e2e/test_live_integrations.py -k whatsapp -rs`
- [ ] Add the webhook `https://<public address>/v1/webhooks/whatsapp` with the value of
      `WHATSAPP_VERIFY_TOKEN` and subscribe to `messages`. This needs a public address.
- [ ] Link the number: `python -m backend.tenants.set_whatsapp --slug <slug> --phone-number-id <id>`
- [ ] Send a question from a phone in each language and check the replies.

## Vapi (voice)
- [ ] In a Vapi assistant choose the custom LLM provider, set the URL to
      `https://<public address>/v1/voice/<business slug>` and the API key to the value of
      `VAPI_WEBHOOK_SECRET`. This needs a public address.
- [ ] Choose a speech recogniser and a voice, then make a call in English, Hindi and Telugu.

## LangSmith
- [ ] Set `LANGSMITH_API_KEY`, then `uv run pytest -m e2e -k langsmith -rs`.
- [ ] Send a chat message holding a phone number, and check in the project that each step is shown
      and the number reads `[PHONE_1]`.

## Evaluation
- [ ] Review the Telugu and Hindi questions in `evals/make_question_set.py`.
- [ ] `uv run python evals/run.py`, then commit `evals/results.md` and `evals/recorded_replies.json`.
- [ ] `uv run python evals/run.py --subset ci --break-prompt` must end in FAIL.

## Real-model checks waiting for daily quota
Groq (100 requests a day for each model) and Gemini (500 a day) were used up on 2026-12-28. The
last full run that day: 29 passed, 17 failed because no model would answer, 3 skipped for missing
integration keys. It does not count as a pass.
- [ ] `E2E_PAUSE_SECONDS=12 uv run pytest -m e2e -rs`, after the stack has been rebuilt.
- [ ] The work from booking onwards is on feature branches. Merge the latest one into `main` only
      after these and the evaluation pass.
- [ ] Booking in Hindi has not yet passed end to end. English and Telugu have.

## CI
- [ ] Add the repository secrets `GROQ_API_KEY` and `GEMINI_API_KEY`; CI skips real-model tests
      without them.
