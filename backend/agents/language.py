"""Which language a message is in, and which script the reply should use.

Telugu and Hindi written in their own scripts are recognised here. Text in English letters may be
English, or Telugu or Hindi typed that way, so the routing model decides.
"""

import re
from dataclasses import dataclass

DEVANAGARI = range(0x0900, 0x0980)
TELUGU = range(0x0C00, 0x0C80)

NAMES = {"en": "English", "hi": "Hindi", "te": "Telugu"}


@dataclass(frozen=True)
class Language:
    code: str  # "en", "hi" or "te"
    latin: bool  # written in English letters

    @property
    def key(self) -> str:
        return f"{self.code}-latin" if self.latin and self.code != "en" else self.code

    @property
    def instruction(self) -> str:
        if self.code == "en":
            return "English"
        if self.latin:
            return f"{NAMES[self.code]} written in English (Latin) letters"
        return f"{NAMES[self.code]} written in {NAMES[self.code]} script"


def script_language(text: str) -> str | None:
    """The language when the script alone settles it, otherwise None."""
    telugu = sum(ord(character) in TELUGU for character in text)
    hindi = sum(ord(character) in DEVANAGARI for character in text)
    if not telugu and not hindi:
        return None
    return "te" if telugu >= hindi else "hi"


def detect(text: str, model_guess: str | None = None) -> Language:
    from_script = script_language(text)
    if from_script:
        return Language(from_script, latin=False)
    return Language(model_guess if model_guess in NAMES else "en", latin=True)


# "Can I talk in Telugu?" in each language. The whole message must be this question, so "does the
# doctor speak Telugu?" and "tell me the fees in Hindi" still go to the agents.
_EN = r"(?:english|hindi|telugu)"
_HI = r"(?:हिंदी|हिन्दी|तेलुगु|तेलुगू|अंग्रेजी|अंग्रेज़ी|इंग्लिश)"
_TE = r"(?:తెలుగు|హిందీ|హింది|ఇంగ్లీష్|ఇంగ్లీషు|ఆంగ్లం)"
_ASKED = {
    "en": rf"(?:hi |hello )?(?:(?:can|could|may|shall) (?:i|we|you)|do you|will you)(?: please)? "
    rf"(?:speak|talk|chat|write|type|reply|answer|respond|understand|know|support)"
    rf"(?: to me| with me| with you| to you)?(?: in)? {_EN}(?:(?: or | and | ){_EN})*(?: please)?",
    "hi": rf"(?:क्या )?(?:(?:मैं|हम|आप) )?{_HI}(?: (?:या|और) {_HI})*(?: में)? "
    r"(?:बात|बोल|समझ|जवाब|लिख)\S*(?: (?:कर|दे))?(?: (?:सकता|सकती|सकते|हैं|हूँ|हूं|है|क्या))*",
    "hi-latin": rf"(?:kya )?(?:(?:main|mai|hum|aap) )?{_EN}(?: (?:ya|aur) {_EN})* (?:mein|me|mai) "
    r"(?:baat|bol|jawab|likh)\w*(?: (?:kar|de))?"
    r"(?: (?:sakta|sakti|sakte|hain|hai|hoon|hu|hun|kya))*",
    "te": rf"(?:(?:నేను|మీరు|మనం) )?{_TE}(?:లో)?(?: (?:లేదా|లో) {_TE}(?:లో)?)*(?: లో)? "
    r"(?:మాట్లాడ|సమాధాన|రాయ|అడగ|అర్థ)\S*(?: (?:ఇస్తారా|ఇవ్వగలరా|అవుతుందా))?",
    "te-latin": rf"(?:(?:nenu|meeru|manam) )?{_EN}(?: ?lo| leda {_EN} ?lo) (?:matlad|matlaad)\w*",
}


def asks_to_use_a_language(text: str) -> Language | None:
    """The language the question is typed in, when it only asks which language may be used."""
    plain = " ".join(re.sub(r"[.,?!।\u200c\u200d]", "", text).lower().split())
    for key, pattern in _ASKED.items():
        if re.fullmatch(pattern, plain):
            code, _, latin = key.partition("-")
            return Language(code, latin=bool(latin) or code == "en")
    return None
