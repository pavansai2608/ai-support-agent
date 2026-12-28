"""Fixed replies. They are not generated, so they cannot invent anything.

The Telugu and Hindi texts have not yet been checked by a native speaker.
"""

from backend.agents.language import Language

GREETING = {
    "en": "Hello! How can I help you?",
    "hi": "नमस्ते! मैं आपकी क्या मदद कर सकता हूँ?",
    "hi-latin": "Namaste! Main aapki kya madad kar sakta hoon?",
    "te": "నమస్కారం! నేను మీకు ఎలా సహాయం చేయగలను?",
    "te-latin": "Namaskaram! Nenu meeku ela sahayam cheyagalanu?",
}

UNANSWERED = {
    "en": "I do not have that information.",
    "hi": "मेरे पास यह जानकारी नहीं है।",
    "hi-latin": "Mere paas yeh jaankari nahi hai.",
    "te": "నా దగ్గర ఆ సమాచారం లేదు.",
    "te-latin": "Naa daggara aa samacharam ledu.",
}

HANDOFF = {
    "en": "I have passed this to our team. Your reference is {ticket}. "
    "If you have not already, please send your phone number or email so they can reach you.",
    "hi": "मैंने यह हमारी टीम को भेज दिया है। आपका रेफ़रेंस {ticket} है। "
    "अगर नहीं भेजा है, तो कृपया अपना फ़ोन नंबर या ईमेल भेजें।",
    "hi-latin": "Maine yeh hamari team ko bhej diya hai. Aapka reference {ticket} hai. "
    "Agar nahi bheja hai, to apna phone number ya email bhejiye.",
    "te": "దీన్ని మా బృందానికి పంపాను. మీ రిఫరెన్స్ {ticket}. ఇంకా పంపకపోతే, దయచేసి మీ ఫోన్ నంబర్ లేదా ఈమెయిల్ పంపండి.",
    "te-latin": "Deenni maa team ki pampanu. Mee reference {ticket}. "
    "Inka pampakapothe, mee phone number leda email pampandi.",
}

CONTACT_NOTED = {
    "en": "Thank you. I have added that to your request {ticket}.",
    "hi": "धन्यवाद। मैंने यह आपके अनुरोध {ticket} में जोड़ दिया है।",
    "hi-latin": "Dhanyavaad. Maine yeh aapke request {ticket} mein jod diya hai.",
    "te": "ధన్యవాదాలు. దీన్ని మీ అభ్యర్థన {ticket} లో చేర్చాను.",
    "te-latin": "Dhanyavaadalu. Deenni mee request {ticket} lo cherchanu.",
}

REFUSAL = {
    "en": "I can't help with that. I can answer questions about this business.",
    "hi": "मैं इसमें मदद नहीं कर सकता। मैं इस व्यवसाय से जुड़े सवालों के जवाब दे सकता हूँ।",
    "hi-latin": "Main ismein madad nahi kar sakta. Is business ke baare mein poochiye.",
    "te": "దీనిలో నేను సహాయం చేయలేను. ఈ వ్యాపారం గురించిన ప్రశ్నలకు సమాధానం ఇవ్వగలను.",
    "te-latin": "Deenilo nenu sahayam cheyalenu. Ee business gurinchi adagandi.",
}


def fixed(messages: dict[str, str], language: Language, **values: str) -> str:
    return messages[language.key].format(**values)
