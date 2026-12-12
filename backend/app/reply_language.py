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

_MIN_ENGLISH_FUNCTION_WORDS = 1
# Only true function words count: pronouns, articles, auxiliaries, prepositions, conjunctions and
# the reporting verbs of an English retelling. Nouns and verbs that Tanglish sentences borrow whole
# ("call", "now", "account", "money", "sent", "bank", "OTP", "police") are left out, so short
# messages such as "OTP sollu illana account block" keep the Tamil reply.

_ENGLISH_FUNCTION_WORDS = frozenset(
    {
        "a", "an", "the", "i", "me", "my", "we", "our", "us", "you", "your", "he", "his", "she",
        "her", "him", "they", "them", "it", "this", "that", "there", "here", "someone",
        "somebody", "is", "are", "was", "were", "be", "been", "am", "do", "did", "does", "have",
        "has", "had", "will", "would", "can", "could", "and", "or", "but", "to", "of", "in", "on",
        "at", "for", "with", "from", "by", "about", "said", "asked", "told", "already",
        "called", "calling", "not", "no", "yes", "if", "so",
        "then", "what", "who", "how", "when", "please",
    }
)  # fmt: skip

# Romanised Tamil words that never appear in plain English messages.
_TANGLISH_MARKERS = frozenset(
    {
        "la", "nu", "naan", "naa", "nan", "enna", "ennoda", "enakku", "ennaku", "ungal", "unga",
        "ungalukku", "illa", "illai", "aana", "irukku", "iruku", "irukkeengala", "irunthu",
        "pannanga", "pannunga", "pannu", "panna", "kettanga", "ketanga", "kettaanga", "sonnanga",
        "sonnen", "sollunga", "anuppiten", "anupiten", "anuppunga", "kattiten", "pottuten",
        "kudunga", "vanthanga", "vandhanga", "vanthuchu", "vandhuchu", "vanga", "avanga",
        "romba", "seri", "amma", "appa", "paiyan", "ponnu", "thambi", "akka", "ayya", "udane",
        "nalla", "venum", "theriyala",
    }
)  # fmt: skip

# A longer Latin word ending in one of these is Tanglish ("sollunga", "vandhuchu", "pannaten").
_TANGLISH_SUFFIXES = ("nga", "ngo", "chu", "ten", "tten", "num")
_MIN_SUFFIX_WORD_LEN = 4
# Tanglish verb endings ("account block aagum", "OTP sollu", "pesuraaru", "pannalainaa") and the
# stems "pesu" and "pesi" ("speak") that no English word starts with.
_TANGLISH_ENDINGS = (
    "aagum", "agum", "sollu", "ruru", "naru", "naaru", "aaru", "lainaa", "laina", "illana",
    "illaina", "aaiduvan", "aiduvan",
)  # fmt: skip
_TANGLISH_PREFIXES = ("pesu", "pesi")
# English words that happen to end in one of those suffixes.
_ENGLISH_SUFFIX_WORDS = frozenset(
    {
        "often", "listen", "written", "forgotten", "gotten", "rotten", "eaten", "beaten", "bitten",
        "kitten", "mitten", "smitten", "fasten", "soften", "hasten", "glisten", "christen",
        "threaten", "tighten", "frighten", "brighten", "lighten", "straighten", "enlighten",
        "heighten", "whiten", "shorten", "lengthen", "strengthen", "sweeten", "fatten", "flatten",
        "minimum", "maximum", "platinum", "aluminum", "mango", "bingo", "tango", "lingo", "bongo",
        "dingo", "flamingo", "fandango", "congo", "conga", "tonga", "manga",
    }
)  # fmt: skip

_LATIN_WORD = re.compile(r"[a-z]+")


def _usable_probability(probability: object) -> float | None:
    if isinstance(probability, bool) or not isinstance(probability, (int, float)):
        return None
    value = float(probability)
    return value if math.isfinite(value) and 0.0 <= value <= 1.0 else None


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


def _is_tanglish_marker(word: str) -> bool:
    if word in _TANGLISH_MARKERS:
        return True
    if word.endswith(_TANGLISH_ENDINGS) or word.startswith(_TANGLISH_PREFIXES):
        return True
    return (
        len(word) >= _MIN_SUFFIX_WORD_LEN
        and word.endswith(_TANGLISH_SUFFIXES)
        and word not in _ENGLISH_SUFFIX_WORDS
    )


def from_text(text: str) -> ReplyLang:
    """Pick the reply language for typed text from its script and a few common words.

    Tamil script gives Tamil. Another Indic script gives "unsupported". Latin text with at least
    one English function word and no romanised-Tamil marker gives English. All else gives Tamil.
    """
    scripts = {_script_of(char) for char in text}
    if "tamil" in scripts:
        return "ta"
    if "other_indic" in scripts:
        return "unsupported"
    words = _LATIN_WORD.findall(text.casefold())
    if any(_is_tanglish_marker(word) for word in words):
        return "ta"
    function_words = sum(1 for word in words if word in _ENGLISH_FUNCTION_WORDS)
    return "en" if function_words >= _MIN_ENGLISH_FUNCTION_WORDS else "ta"
