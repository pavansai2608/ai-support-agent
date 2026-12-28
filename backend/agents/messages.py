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
    "en": "I have passed this to our team. Your reference is {ticket}. Someone will contact you.",
    "hi": "मैंने यह हमारी टीम को भेज दिया है। आपका रेफ़रेंस {ticket} है। कोई आपसे संपर्क करेगा।",
    "hi-latin": "Maine yeh hamari team ko bhej diya hai. Aapka reference {ticket} hai. "
    "Koi aapse sampark karega.",
    "te": "దీన్ని మా బృందానికి పంపాను. మీ రిఫరెన్స్ {ticket}. మా వారు మిమ్మల్ని సంప్రదిస్తారు.",
    "te-latin": "Deenni maa team ki pampanu. Mee reference {ticket}. "
    "Maa vaaru mimmalni sampradistaru.",
}


def fixed(messages: dict[str, str], language: Language, **values: str) -> str:
    return messages[language.key].format(**values)
