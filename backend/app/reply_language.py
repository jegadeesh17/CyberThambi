"""Pick the WhatsApp reply language: Tamil, English or unsupported (standard library only)."""

import math
import re
import unicodedata
from typing import Literal

ReplyLang = Literal["ta", "en", "unsupported"]

# A language other than Tamil counts only when the speech provider is at least this sure.
EN_MIN_PROBABILITY = 0.7
OTHER_MIN_PROBABILITY = 0.7

_TAMIL_RANGE = (0x0B80, 0x0BFF)
# Devanagari through Malayalam, the Indic blocks other than Tamil.
_OTHER_INDIC_RANGES = ((0x0900, 0x0B7F), (0x0C00, 0x0D7F))

_MIN_ENGLISH_FUNCTION_WORDS = 2

_ENGLISH_FUNCTION_WORDS = frozenset(
    {
        "a", "an", "the", "i", "me", "my", "we", "our", "you", "your", "he", "his", "she",
        "her", "they", "them", "it", "this", "that", "is", "are", "was", "were", "be", "been",
        "am", "do", "did", "does", "have", "has", "had", "will", "would", "can", "could",
        "and", "or", "but", "to", "of", "in", "on", "at", "for", "with", "from", "by", "about",
        "said", "asked", "not", "if", "so", "then", "what", "who", "how", "when", "please",
    }
)  # fmt: skip

# Romanised Tamil words that never appear in plain English messages.
_TANGLISH_MARKERS = frozenset(
    {
        "la", "nu", "naan", "naa", "nan", "enna", "enakku", "ennaku", "ungal", "ungalukku",
        "illa", "illai", "irukku", "iruku", "irukkeengala", "irunthu", "pannanga", "pannunga",
        "pannu", "panna", "kettanga", "ketanga", "kettaanga", "sonnanga", "sonnen", "sollunga",
        "anuppiten", "anupiten", "kattiten", "vanthanga", "vandhanga", "vanga", "romba",
        "seri", "amma", "appa", "thambi", "akka", "ayya", "udane", "nalla", "venum", "theriyala",
    }
)  # fmt: skip

_LATIN_WORD = re.compile(r"[a-z]+")


def _usable_probability(probability: object) -> float | None:
    if isinstance(probability, bool) or not isinstance(probability, (int, float)):
        return None
    value = float(probability)
    return value if math.isfinite(value) else None


def from_voice(language_code: str | None, probability: float | None) -> ReplyLang:
    """Pick the reply language for a voice note from the detected code and its probability.

    English needs a probability of at least EN_MIN_PROBABILITY. Another known language needs at
    least OTHER_MIN_PROBABILITY to be called unsupported. Anything unsure falls back to Tamil.
    """
    if not isinstance(language_code, str):
        return "ta"
    primary = language_code.strip().lower().replace("_", "-").split("-", 1)[0]
    confidence = _usable_probability(probability)
    if not primary or primary in ("ta", "unknown") or confidence is None:
        return "ta"
    if primary == "en":
        return "en" if confidence >= EN_MIN_PROBABILITY else "ta"
    return "unsupported" if confidence >= OTHER_MIN_PROBABILITY else "ta"


def _script_of(char: str) -> Literal["tamil", "other_indic", "none"]:
    if not unicodedata.category(char).startswith(("L", "M")):
        return "none"
    code = ord(char)
    if _TAMIL_RANGE[0] <= code <= _TAMIL_RANGE[1]:
        return "tamil"
    if any(low <= code <= high for low, high in _OTHER_INDIC_RANGES):
        return "other_indic"
    return "none"


def from_text(text: str) -> ReplyLang:
    """Pick the reply language for typed text from its script and a few common words.

    Tamil script gives Tamil. Another Indic script gives "unsupported". Latin text with at least
    two English function words and no romanised-Tamil marker gives English. All else gives Tamil.
    """
    scripts = {_script_of(char) for char in text}
    if "tamil" in scripts:
        return "ta"
    if "other_indic" in scripts:
        return "unsupported"
    words = _LATIN_WORD.findall(text.casefold())
    if any(word in _TANGLISH_MARKERS for word in words):
        return "ta"
    function_words = sum(1 for word in words if word in _ENGLISH_FUNCTION_WORDS)
    return "en" if function_words >= _MIN_ENGLISH_FUNCTION_WORDS else "ta"
