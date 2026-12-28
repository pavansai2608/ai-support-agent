"""Which language a message is in, and which script the reply should use.

Telugu and Hindi written in their own scripts are recognised here. Text in English letters may be
English, or Telugu or Hindi typed that way, so the routing model decides.
"""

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
