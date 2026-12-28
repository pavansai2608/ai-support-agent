# Design

## Who it is for
A customer of a neighbourhood clinic or shop, on a phone, typing in Telugu, Hindi or English and
wanting a straight answer. Later, the owner of that business checking what was asked.

## Direction: the front counter
The product behaves like a good counter in an Indian shop: you ask in your own language, get a
plain answer, and leave with a token slip. So it looks like signage and a printed slip, not like a
software brochure: flat colour, clear lettering, ruled lines, one strong green.

The one memorable element is the **token slip**: a booking appears as a slip with a marigold edge
and a torn lower edge, showing the service, day, time, amount and reference. Everything else stays
quiet.

## Colour
| Token | Hex | Use |
| --- | --- | --- |
| Shutter green | `#0E5A47` | Header, primary buttons, the customer's messages, links |
| Marigold | `#F2A900` | Fill only: the slip edge and focus on green. Never text on white |
| Ink | `#16211D` | Text |
| Slate | `#51605A` | Secondary text |
| Paper | `#F4F6F3` | Page background |
| Counter | `#FFFFFF` | Surfaces |
| Rule | `#D7DED8` | Borders and table lines |
| Chilli | `#A8271C` | Errors |

Text pairs meet 4.5:1: ink, slate, green and chilli on white and paper; white on green; ink on
marigold.

## Type
**Anek** (Ek Type) for everything, in its Latin, Telugu and Devanagari versions, which were drawn
as one family, so a mixed-language conversation looks like one voice. The fonts are bundled with
the app, not fetched from Google.

Sizes: 14, 16, 18, 22, 28, 40 px. Weights: 400 text, 500 labels, 650 headings. Body text is 16 px
with 1.55 line height, which Telugu vowel marks need.

## Space and shape
Spacing steps: 4, 8, 12, 16, 24, 32, 48, 64 px.
Corners differ by role: buttons and fields 6 px, message bubbles 14 px with one square corner on
the speaker's side, the slip square at the top.

## Layout
Left-aligned, never a centred hero. The widget is a header, the conversation and a composer fixed
at the bottom. Full screen on phones, 380 x 600 px panel on larger screens.

## Behaviour
- Empty: a greeting and three real questions, one per language, as buttons.
- Waiting: three dots, announced to screen readers as "Replying".
- Failed: what happened, and a button to send the same message again.
- Not set up (unknown key): says so, with no input box.
- Motion only answers an action (opening the panel) and stops when reduced motion is asked for.
- Every control is reachable by keyboard, has a visible focus ring and is at least 44 px to tap.

## Avoided
Gradients, glass effects, emoji as icons, centred marketing hero, grids of identical cards.

## Words
Plain and specific. Buttons say what they do: "Send", "Yes, book it", "Pay Rs. 300".
Telugu and Hindi interface words have not been checked by a native speaker.

## Dashboard
For the owner, checking between customers. A day book rather than a wall of cards: a heavy rule,
then figures and rows divided by hairlines. Green header, tabs underlined in marigold, a marigold
left edge on anything passed to a person.

One chart, conversations per day: green bars from zero, three gridlines, the value shown for the
day under the pointer or picked with the arrow keys, and the same numbers as a table. One series,
so no legend. Costs and times are plain figures.

Every page has a loading line, an empty state that says what will appear there, and an error state
with "Try again".
