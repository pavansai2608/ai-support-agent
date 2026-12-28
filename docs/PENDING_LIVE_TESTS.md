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

## Real-model checks waiting for daily quota
Groq (100 requests a day for each model) and Gemini (500 a day) were used up on 2026-12-28.
- [ ] `E2E_PAUSE_SECONDS=10 uv run pytest -m e2e -rs`: the whole suite, after the booking agent
      and the router change.
- [ ] Booking in Hindi has not yet passed end to end. English and Telugu have.

## CI
- [ ] Add the repository secrets `GROQ_API_KEY` and `GEMINI_API_KEY`; CI skips real-model tests
      without them.
