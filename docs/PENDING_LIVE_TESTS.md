# Pending live tests

Checks that need something only the project owner can provide. Until then the feature runs against
a fake and has not been verified against the real service.

## Google Calendar
Done on 2026-12-28 with a test calendar:
- [x] `uv run pytest -m e2e backend/tests/e2e/test_live_integrations.py -k calendar -rs` passed.
- [x] A booking made by chat showed as busy on the calendar (booked with the Groq backup model).

## Razorpay (test mode)
- [x] Set `RAZORPAY_KEY_ID` (`rzp_test_...`), `RAZORPAY_KEY_SECRET`, and `FAKE_PAYMENTS=false`.
- [x] `uv run pytest -m e2e backend/tests/e2e/test_live_integrations.py -k razorpay -rs` passed
      on 2026-12-29: a test payment link was created.
- [x] Add a webhook for `payment_link.paid` to `https://<public address>/v1/webhooks/razorpay` and
      set the same secret in `RAZORPAY_WEBHOOK_SECRET`. This needs a public address.
- [ ] Pay a test link and check that Razorpay's notice changes the booking to `paid`. On
      2026-12-29 a test link was paid and Razorpay showed it as paid, but no notice from
      Razorpay reached the app. A stand-in notice built from the link's real state and signed with
      the webhook secret did mark the booking `paid`, a repeat changed nothing, and a wrong
      signature was refused.
      Tried again on 2026-12-30 with the webhook enabled and its address reachable: the link was
      paid, and 13 minutes later no notice had arrived. Razorpay says it blocks many tunnel
      services, so try this again on a real domain after deployment.
- [x] Without the webhook: on 2026-12-30 the app asked Razorpay about that paid link and changed
      the booking to `paid` by itself (`PAYMENT_CHECK_SECONDS`).

A booking made by chat returned a real test payment link on 2026-12-29.

## WhatsApp Cloud API
Switched off since 2026-12-30: Meta restricts the account until a registered business is verified,
and this project has none. The open items below wait for that and need `WHATSAPP_ENABLED=true`.

- [x] In a Meta app, add WhatsApp and set `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_APP_SECRET`,
      `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_TEST_RECIPIENT` and `FAKE_WHATSAPP=false`.
- [x] `uv run pytest -m e2e backend/tests/e2e/test_live_integrations.py -k whatsapp -rs` passed
      on 2026-12-29: Meta accepted the message.
- [x] Add the webhook `https://<public address>/v1/webhooks/whatsapp` with the value of
      `WHATSAPP_VERIFY_TOKEN` and subscribe to `messages`. This needs a public address.
- [x] On 2026-12-29 Meta's dashboard sample message was delivered and passed the signature check.
- [x] Connect your app to the WhatsApp Business Account:
      `POST https://graph.facebook.com/v27.0/<account id>/subscribed_apps` with the access token.
      Without this the account's messages went only to Meta's own preview app, and none sent from
      a phone reached this one.
- [x] Link the number: `python -m backend.tenants.set_whatsapp --slug <slug> --phone-number-id <id>`
- [x] On 2026-12-29, after connecting the app, a message sent from WhatsApp reached the app
      (still unpublished) and was answered.
- [ ] Receive a reply on a phone. Meta refused it with error 131005, and WhatsApp Manager shows
      "Account restricted" until the business is verified (Business settings, Security Centre).
      The phone number's `health_status` field also reports an incomplete business profile and a
      payment method error on the account. An earlier reply was accepted and never arrived.
- [ ] Send a question from a phone in each language and check the replies.

## Vapi (voice)
- [x] In a Vapi assistant choose the custom LLM provider, set the URL to
      `https://<public address>/v1/voice/<business slug>` and the API key to the value of
      `VAPI_WEBHOOK_SECRET`. This needs a public address.
- [x] A call in English on 2026-12-29 answered the opening hours from the clinic's document.
- [ ] Choose a speech recogniser and a voice for Hindi and Telugu, then make a call in each.

## LangSmith
Done on 2026-12-29. CI still skips the test, because the repository has no LangSmith secret.
- [x] `uv run pytest -m e2e backend/tests/e2e/test_live_integrations.py -k langsmith -rs` passed.
- [x] A chat through the running app holding a made-up phone number was traced step by step, and
      the number read `[PHONE_1]`.

## Evaluation
- [ ] Review the Telugu and Hindi questions in `evals/make_question_set.py`.
- [x] The full set passed on the main model on 2026-12-30 (`uv run python evals/run.py`), over
      several attempts because of Groq's daily limit. See `evals/results.md`.

## Done in CI
On 2026-12-28, run 52335539111: all 53 live tests passed, including booking in English, Hindi and
Telugu (with the payment fake). The 4 skipped are the integrations above that had no keys then.
The repository secrets `GROQ_API_KEY` and `GEMINI_API_KEY` are set; CI skips real-model tests
without them.
