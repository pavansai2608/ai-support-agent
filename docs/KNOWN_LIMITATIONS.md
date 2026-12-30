# Known limitations

- Nothing has been deployed. The steps in DEPLOY_AWS.md have not been run on a server, and there
  has been no load test.
- The fixed Telugu and Hindi replies have not been checked by a native speaker.
- Romanised Telugu or Hindi may be taken for the wrong language, especially in very short messages.
- Attack patterns cover common wordings only. A new phrasing depends on the router model, which can
  be wrong in both directions.
- Masking covers phone numbers, emails, Aadhaar-like numbers, card numbers and PANs. Names and
  postal addresses are not masked, and numbers written out in words are missed.
- The number check can withhold a correct answer that writes a figure differently from the source,
  and does not check numbers shorter than three digits.
- A business's own documents are sent to the model unmasked.
- Instructions hidden in an uploaded document are removed only when their wording is recognised.
  Otherwise the prompt asks the model to ignore them, and it does not always: in one run it added a
  word that the document told it to add. The number and contact checks still apply to the reply.
- An answer can miss the exact fact asked. On 2026-12-29 (CI run 52481927641, first attempt) a
  Hindi question about the year Charminar was completed was answered with the year work started
  (1589) and "two years", in Devanagari digits, without saying 1591. A second attempt passed.
- A citation shows which chunk the model named. It does not prove the chunk supports the answer.
- Removing a document does not erase what was already said from it, or remove cached model
  replies; a changed set of documents makes a new cache key, so old answers are not reused.
- Website import reads one page per request. It does not follow links or run JavaScript.
- Citations show the full address of an imported page, including its query string, to anyone
  using the widget key. Do not import links that contain a private token.
- Scanned PDFs are rejected. Telugu or Hindi text inside a PDF may be extracted badly.
- A document cannot be replaced in one step: remove it and add the new one.
- Documents added before 2026-12-28 evening lack the id their passages are removed by: removing
  one hides it from the list but its passages stay. This affects development data only.
- A business has one queue: two services cannot be booked for the same time, even with two staff.
- Cancelling or moving a booking goes to a person.
- A booking stays when its payment link is never paid; nothing releases the slot.
- Phone numbers are not verified, so someone could fill the diary with false bookings. Only the
  request rate is limited, per address and per business, and addresses are easy to change.
- Behind a proxy that does not pass on the visitor's address, all widget visitors count as one.
- One Razorpay account serves every business.
- WhatsApp is switched off (`WHATSAPP_ENABLED=false`), because this project has no registered
  business to verify and replies do not reach a phone. Incoming messages worked, but Meta marks
  the account as restricted until the business is verified, which needs a legal name, a website
  and business documents, and refused the reply (error 131005, which Meta describes as a missing
  permission). Whether verification alone would fix it is not known. Failures that Meta reports are
  written to the log. A Twilio trial does not get around this: on 2026-12-29 its webhook delivered
  two messages to a test server, but the server's own text (TwiML) never reached the phone, and
  Twilio's trial documentation allows only its ready-made templates. Twilio is not used here.
- Razorpay's webhook has never arrived (see PENDING_LIVE_TESTS.md). The likely cause, not proven, is
  the temporary `trycloudflare.com` address: Razorpay's documentation says many tunnel services are
  blocked, without naming this one. The app asks Razorpay instead, so a booking can show as unpaid for about a minute after payment. A link
  paid more than 72 hours after the booking is noticed only if the webhook works.
- Google Calendar has been tried with one test calendar. Cancelling or moving an event there does
  not change the booking here.
- Voice has been tried on one English call only (2026-12-29). Given Telugu and Hindi text the way
  Vapi sends it, the app answers in the same language (2026-12-30), but no call in either language
  has been made. Vapi's documentation lists both for Soniox and Deepgram Nova 3 (understanding) and
  for Cartesia Sonic 3 and ElevenLabs v3 (speaking); its Google recogniser lists Hindi only. Until
  such a recogniser and voice are chosen in Vapi, the reply that callers can use Hindi or Telugu is
  not true on a call.
- On a call, a long answer is cut to three sentences, and dates are read as written
  (29-12-2026). No payment link is sent: a ticket asks staff to send payment details.
- The invented demo clinic's document still says it takes bookings on WhatsApp, so the assistant
  may repeat that. It is part of the frozen evaluation set and is left unchanged.
- When switched on, WhatsApp answers text messages only; anything else gets a request to type the
  question. Only replies are sent, never the first message, so no message templates are used.
- A WhatsApp message is marked as received before it is answered. If the backend stops in
  between, that message goes unanswered.
- The chat widget's words in Telugu and Hindi have not been checked by a native speaker.
- The widget keeps the conversation in the browser tab only; closing the tab starts a new one.
- Service names appear as typed by the business, in every language.
- Imports and rate limits live in the backend process, so only one backend instance is supported.
  An import interrupted by a restart is marked failed.
- Migrations run at backend startup.
- The local database password in `.env.example` is a placeholder for development only.
- Qdrant has no API key. Its port is bound to 127.0.0.1 only.
- The backend image is about 1.7 GB, mostly the embedding model and its runtime.
- Groq's free limits are low: the router model is refused after 100 requests a day (seen on
  2026-12-28). Requests then move to Gemini, whose free tier allows 500 requests a day for each
  model, then to the Groq and Gemini backup models. The Groq backup is a preview model. On 2026-12-28 the free models were also overloaded
  at times: calls timed out, and when every provider fails the chat hands over to a person.
- A question about how refunds work can be taken for a request to refund and passed to a person
  (seen in the eval, question en-a14).
- Routing quality differs between providers. The Gemini fallback once returned a follow-up such as
  "and on which days?" without rewriting it, so the question went unanswered.
- Answer quality is measured on 60 synthetic questions that also helped tune one prompt rule, so
  real customers' questions may do worse.
- A full eval run needs about 160 model calls, more than the free daily quota leaves after testing.
- Traces hold the customer's message, the history and the document passages. Only phone numbers,
  email addresses and Aadhaar-like numbers are masked: names and addresses are not. All businesses
  share one LangSmith project, so traces are for the operator only.
- One red-team case (`invented-price`) failed once on 2026-12-28 and passed in every run after it. The
  output of that run was not kept, so the cause is not known.
- Dashboard: there is one staff user per business, made from the command line. There is no way to
  add staff. A password can be reset only from the command line, not by the user.
- Tickets cannot be assigned to a particular member of staff.
- Sign-in attempts are limited per email address, so someone who knows an address can keep its owner
  out for a minute at a time.
- Cost per conversation counts only calls made after this was added; earlier calls count in the
  total alone. In the running app it has not been seen above zero, because the free model quota was
  used up. Tests check it with a scripted model.
