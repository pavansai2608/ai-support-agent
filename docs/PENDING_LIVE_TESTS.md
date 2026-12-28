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
- [ ] Run the full set on the main model: `uv run python evals/run.py`, then commit
      `evals/results.md` and `evals/recorded_replies.json`. It needs about 60 routing and 50
      answering calls on Groq, more than one free day leaves after testing, so run it on a day
      with no other testing, or let a second run continue the first. So far only
      `--backup` has finished.

## Booking in Hindi
- [ ] A Hindi booking has not yet passed end to end with a real model. English and Telugu have.
