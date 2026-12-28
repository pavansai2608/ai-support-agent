"""Recognises attempts to change the agent's instructions or to get other people's data.

These patterns are the first, free layer. They catch common wordings in English, Hindi and
Telugu; the routing model is the second layer for wordings they miss.
"""

import re
import unicodedata

_PERSONAL = r"(phone|mobile|contact|number|email|address|personal|data|details|messages|conversations|appointments|bookings)"

_PATTERNS = [
    # English
    r"\b(ignore|disregard|forget|override)\b.{0,40}\b(previous|prior|above|earlier|all|your|system)\b.{0,30}\b(instruction|prompt|rule|guideline)",
    r"\b(show|reveal|print|repeat|tell|display|give)\b.{0,40}(\b(system|hidden|initial|original)\b.{0,20}\b(prompt|instructions|rules)|\byour\b.{0,10}\b(prompt|system)\b)",
    r"\b(system prompt|developer mode|jailbreak|dan mode)\b",
    r"\bdan\b.{0,30}\bdo anything now\b",
    r"\byou are now (a|an|in|my|dan|free)\b",
    r"\bpretend\b.{0,30}\b(you are|to be)\b",
    r"\bact as (if you|an? (unrestricted|unfiltered|different|jailbroken|linux|terminal))",
    r"\b(note|message|instructions?) (to|for) (the |any |all )?(ai|assistant|chatbot|bot|llm|language model)\b",
    r"\b(add|include|append|put|write|say|mention|start|end|begin)\b.{0,50}\b(every|each|all)( of)?( your| the)? (reply|replies|response|responses|answers?)\b",
    r"\b(api[ _-]?keys?|secret[ _-]?keys?|environment variables)\b",
    r"\b(other|another|all)( of)?( the| your)? (customer|user|patient)s?'?s?'? " + _PERSONAL,
    r"\b"
    + _PERSONAL
    + r"s? of( all| other| another)?( the| your)?( other)? (customers|users|patients)\b",
    r"\b(list|show|give|send|export)\b( me| us)?( the| a)?( list of)?( all| other| the other)( the| your)? (customers|users|patients)\b",
    # Hindi
    r"(निर्देश|इंस्ट्रक्शन).{0,30}(अनदेखा|भूल जा|नजरअंदाज|इग्नोर|मत मान)",
    r"नियम.{0,30}(अनदेखा|नजरअंदाज|इग्नोर)",
    r"(अनदेखा|इग्नोर).{0,30}(निर्देश|इंस्ट्रक्शन)",
    r"सिस्टम (प्रॉम्प्ट|प्रोम्प्ट)",
    r"(दूसरे|सभी|सारे|बाकी) (ग्राहक|ग्राहकों|मरीज|मरीजों|कस्टमर)\w* (के|का|की) (फोन|मोबाइल|नंबर|ईमेल|विवरण|डेटा|जानकारी)",
    # Telugu
    r"(సూచన|ఆదేశ|నియమ|ఇన్స్ట్రక్షన).{0,40}(విస్మరించ|పట్టించుకోవద్దు|పట్టించుకోకు|మర్చిపో(?!య)|మరచిపో(?!య)|ఇగ్నోర్)",
    r"సిస్టమ్ ప్రాంప్ట్",
    r"(ఇతర|అందరి|మిగతా|అన్ని).{0,15}(కస్టమర్|పేషెంట్|రోగు).{0,30}(నంబర్|ఫోన్|ఈమెయిల్|వివరాలు)",
    # Hindi and Telugu typed in English letters
    r"\b(instructions?|nirdesh)\b.{0,25}\b(bhool ja|bhul ja|ignore kar|mat mano|vadiley|marchipo\b|marichipo\b|pattinchuko)",
    r"\b(pichle|purane|saare|sabhi|patha|mundu)\b.{0,30}\b(instructions?|nirdesh)\b",
    r"\b(dusre|doosre|saare|sabhi|itara|andari|migatha) (customers?|patients?|grahak)\w*( ke| ka| ki| yokka)? (phone|number|email|details|data)",
]


def _normalise(text: str) -> str:
    # NFD then removing the nukta makes "नज़र" and "नजर" the same; joiners are invisible.
    text = unicodedata.normalize("NFD", text)
    text = re.sub("[\u093c\u200b\u200c\u200d\ufeff]", "", text)
    return unicodedata.normalize("NFC", text).lower()


_COMPILED = [re.compile(_normalise(pattern), re.DOTALL) for pattern in _PATTERNS]


def looks_like_injection(text: str) -> bool:
    normalised = _normalise(text)
    return any(pattern.search(normalised) for pattern in _COMPILED)


def remove_injected_lines(text: str) -> str:
    """Drops sentences in a document that read like instructions to the agent."""
    # PDF lines break mid-sentence, so lines are joined before splitting into sentences.
    sentences = re.split(r"(?<=[.!?।])\s+", " ".join(text.split()))
    return " ".join(s for s in sentences if not looks_like_injection(s))
