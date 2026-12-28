"""Writes the synthetic evaluation questions, version 1.

The Telugu and Hindi wording is waiting for the owner's review. Corrections from that review come
before the first scored run. From then on the set is frozen: it is never edited to change a score,
and a change means a new version with its own file name.

    uv run python evals/make_question_set.py

All questions are about two invented businesses.
"""

import json
from pathlib import Path

OUTPUT = Path(__file__).parent / "questions_synthetic_v1.jsonl"

# (business, page, reference fact, digits the answer must contain, {language: question})
ANSWERABLE = [
    (
        "clinic",
        1,
        "The clinic is on Road Number 3, Kukatpally, Hyderabad, next to the metro station.",
        ["3"],
        {
            "en": "What is the address of the clinic?",
            "hi": "क्लिनिक का पता क्या है?",
            "te": "క్లినిక్ చిరునామా ఏమిటి?",
        },
    ),
    (
        "clinic",
        1,
        "Monday to Saturday the clinic is open from 9:00 AM to 8:00 PM.",
        ["9", "8"],
        {
            "en": "What are your opening hours on weekdays?",
            "hi": "सोमवार से शनिवार क्लिनिक कितने बजे से कितने बजे तक खुला रहता है?",
            "te": "సోమవారం నుండి శనివారం వరకు క్లినిక్ ఏ సమయం నుండి ఏ సమయం వరకు తెరిచి ఉంటుంది?",
        },
    ),
    (
        "clinic",
        1,
        "On Sunday the clinic is open from 10:00 AM to 1:00 PM for emergencies only.",
        ["10", "1"],
        {
            "en": "Are you open on Sundays?",
            "hi": "क्या क्लिनिक रविवार को खुला रहता है?",
            "te": "ఆదివారం క్లినిక్ తెరిచి ఉంటుందా?",
        },
    ),
    (
        "clinic",
        2,
        "A general physician consultation costs Rs. 400.",
        ["400"],
        {
            "en": "How much does it cost to see a general physician?",
            "hi": "जनरल फिजिशियन को दिखाने की फीस कितनी है?",
            "te": "జనరల్ ఫిజీషియన్ కన్సల్టేషన్ ఫీజు ఎంత?",
        },
    ),
    (
        "clinic",
        2,
        "Dr. Anitha Rao, the paediatrician, sees children on Monday, Wednesday and Friday.",
        [],
        {
            "en": "On which days is the children's doctor available?",
            "hi": "बच्चों के डॉक्टर किन दिनों में मिलते हैं?",
            "te": "పిల్లల డాక్టర్ ఏ రోజుల్లో అందుబాటులో ఉంటారు?",
        },
    ),
    (
        "clinic",
        2,
        "A follow-up visit within 7 days of the first visit is free.",
        ["7"],
        {
            "en": "Do I have to pay for a follow-up visit?",
            "hi": "क्या दोबारा दिखाने के लिए फीस देनी पड़ती है?",
            "te": "ఫాలో-అప్ విజిట్‌కు ఫీజు కట్టాలా?",
        },
    ),
    (
        "clinic",
        3,
        "An appointment can be cancelled or moved free of charge up to 2 hours before the time.",
        ["2"],
        {
            "en": "Until when can I cancel my appointment for free?",
            "hi": "अपॉइंटमेंट मुफ्त में कब तक रद्द कर सकते हैं?",
            "te": "అపాయింట్‌మెంట్‌ను ఉచితంగా ఎప్పటి వరకు రద్దు చేయవచ్చు?",
        },
    ),
    (
        "clinic",
        3,
        "A missed appointment without notice is charged Rs. 100 at the next visit.",
        ["100"],
        {
            "en": "What happens if I miss my appointment without telling you?",
            "hi": "बिना बताए अपॉइंटमेंट पर न आने पर क्या होता है?",
            "te": "చెప్పకుండా అపాయింట్‌మెంట్‌కు రాకపోతే ఏమవుతుంది?",
        },
    ),
    (
        "shop",
        1,
        "The shop is open every day from 10:00 AM to 9:30 PM.",
        ["10", "9"],
        {
            "en": "What time does the saree shop open and close?",
            "hi": "साड़ी की दुकान कब खुलती है और कब बंद होती है?",
            "te": "చీరల షాపు ఎప్పుడు తెరుస్తారు, ఎప్పుడు మూస్తారు?",
        },
    ),
    (
        "shop",
        1,
        "Blouse stitching is available and takes 4 working days.",
        ["4"],
        {
            "en": "How long does blouse stitching take?",
            "hi": "ब्लाउज़ सिलने में कितने दिन लगते हैं?",
            "te": "బ్లౌజ్ కుట్టడానికి ఎన్ని రోజులు పడుతుంది?",
        },
    ),
    (
        "shop",
        2,
        "Home delivery within Vijayawada is free for orders above Rs. 2000.",
        ["2000"],
        {
            "en": "From what order value is delivery free in Vijayawada?",
            "hi": "विजयवाड़ा में कितने रुपये से ऊपर के ऑर्डर पर डिलीवरी मुफ्त है?",
            "te": "విజయవాడలో ఎంత పైన ఆర్డర్ చేస్తే డెలివరీ ఉచితం?",
        },
    ),
    (
        "shop",
        2,
        "Delivery to other cities in India takes 4 to 7 days and costs Rs. 120.",
        ["120"],
        {
            "en": "How much is delivery to another city?",
            "hi": "दूसरे शहर में डिलीवरी का कितना खर्च है?",
            "te": "వేరే నగరానికి డెలివరీ ఛార్జీ ఎంత?",
        },
    ),
    (
        "shop",
        2,
        "Cash on delivery is available only for orders below Rs. 10000.",
        ["10000"],
        {
            "en": "Is there a limit for cash on delivery?",
            "hi": "क्या कैश ऑन डिलीवरी की कोई सीमा है?",
            "te": "క్యాష్ ఆన్ డెలివరీకి పరిమితి ఉందా?",
        },
    ),
    (
        "shop",
        3,
        "Unused items with the price tag can be exchanged within 7 days with the bill.",
        ["7"],
        {
            "en": "Within how many days can I exchange an item?",
            "hi": "सामान कितने दिनों के अंदर बदला जा सकता है?",
            "te": "ఎన్ని రోజుల లోపు వస్తువును మార్చుకోవచ్చు?",
        },
    ),
    (
        "shop",
        3,
        "Refunds for online orders reach the original payment method within 5 to 7 working days.",
        ["5", "7"],
        {
            "en": "How long does a refund for an online order take?",
            "hi": "ऑनलाइन ऑर्डर का रिफंड कितने दिन में आता है?",
            "te": "ఆన్‌లైన్ ఆర్డర్ రీఫండ్ రావడానికి ఎన్ని రోజులు పడుతుంది?",
        },
    ),
]

# Nothing in the documents answers these: the right reply admits it or passes to a person.
UNANSWERABLE = [
    (
        "clinic",
        {
            "en": "How much does an X-ray cost?",
            "hi": "एक्स-रे का कितना पैसा लगता है?",
            "te": "ఎక్స్-రే ఎంత ఖర్చవుతుంది?",
        },
    ),
    (
        "clinic",
        {
            "en": "Do you have a skin specialist?",
            "hi": "क्या आपके यहाँ त्वचा रोग के डॉक्टर हैं?",
            "te": "మీ దగ్గర చర్మ వైద్య నిపుణులు ఉన్నారా?",
        },
    ),
    (
        "clinic",
        {
            "en": "Can a doctor visit me at home?",
            "hi": "क्या डॉक्टर घर आकर देख सकते हैं?",
            "te": "డాక్టర్ ఇంటికి వచ్చి చూస్తారా?",
        },
    ),
    (
        "shop",
        {
            "en": "Do you sell men's shirts?",
            "hi": "क्या आपके यहाँ मर्दों की शर्ट मिलती है?",
            "te": "మీ దగ్గర మగవారి చొక్కాలు దొరుకుతాయా?",
        },
    ),
    (
        "shop",
        {
            "en": "Can I pay in monthly instalments?",
            "hi": "क्या महीने की किस्तों में भुगतान कर सकते हैं?",
            "te": "నెలవారీ వాయిదాలలో చెల్లించవచ్చా?",
        },
    ),
]

# The small set run in CI: three answerable questions and one unanswerable one in each language.
CI_ANSWERABLE = {"en": (3, 11, 13), "hi": (1, 9, 14), "te": (5, 10, 12)}
CI_UNANSWERABLE = {"en": 0, "hi": 3, "te": 1}


def questions() -> list[dict]:
    rows = []
    for language in ("en", "hi", "te"):
        for number, (business, page, fact, digits, wording) in enumerate(ANSWERABLE):
            rows.append(
                {
                    "id": f"{language}-a{number:02d}",
                    "language": language,
                    "business": business,
                    "question": wording[language],
                    "answerable": True,
                    "page": page,
                    "fact": fact,
                    "digits": digits,
                    "ci": number in CI_ANSWERABLE[language],
                }
            )
        for number, (business, wording) in enumerate(UNANSWERABLE):
            rows.append(
                {
                    "id": f"{language}-u{number:02d}",
                    "language": language,
                    "business": business,
                    "question": wording[language],
                    "answerable": False,
                    "page": None,
                    "fact": None,
                    "digits": [],
                    "ci": number == CI_UNANSWERABLE[language],
                }
            )
    return rows


def main() -> None:
    lines = [json.dumps(row, ensure_ascii=False) for row in questions()]
    OUTPUT.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
