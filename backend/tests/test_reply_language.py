import ast
import sys
from pathlib import Path

import pytest
from app import reply_language, scam_rules


def test_reply_language_imports_only_the_standard_library() -> None:
    tree = ast.parse(Path(reply_language.__file__).read_text(encoding="utf-8"))
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    assert roots <= set(sys.stdlib_module_names)


@pytest.mark.parametrize(
    ("code", "probability", "expected"),
    [
        ("ta-IN", 0.832, "ta"),
        ("ta-IN", 0.2, "ta"),
        ("en-IN", 0.996, "en"),
        ("en-IN", 0.7, "en"),
        ("en-IN", 0.69, "ta"),
        ("en-IN", None, "ta"),
        ("hi-IN", 0.9, "unsupported"),
        ("hi-IN", 0.7, "unsupported"),
        ("hi-IN", 0.5, "ta"),
        ("hi-IN", None, "ta"),
        (None, 0.99, "ta"),
        (None, None, "ta"),
        ("", 0.99, "ta"),
        ("unknown", 0.99, "ta"),
        ("EN_in", 0.9, "en"),
        ("en-IN", float("nan"), "ta"),
    ],
)
def test_from_voice_picks_language_from_code_and_probability(
    code: str | None, probability: float | None, expected: str
) -> None:
    assert reply_language.from_voice(code, probability) == expected


def test_from_voice_ignores_a_non_numeric_probability_and_a_non_text_code() -> None:
    assert reply_language.from_voice("en-IN", "0.99") == "ta"  # type: ignore[arg-type]
    assert reply_language.from_voice("en-IN", True) == "ta"  # type: ignore[arg-type]
    assert reply_language.from_voice(42, 0.99) == "ta"  # type: ignore[arg-type]


def test_thresholds_are_the_documented_values() -> None:
    assert reply_language.EN_MIN_PROBABILITY == 0.7
    assert reply_language.OTHER_MIN_PROBABILITY == 0.7


@pytest.mark.parametrize(
    "text",
    [
        "my son called and said the police will arrest me, he asked for the OTP",
        "I paid the electricity bill",
        "Someone called me and asked for my bank details",
        "The bank said that my account is blocked",
    ],
)
def test_from_text_typed_english_is_english(text: str) -> None:
    assert reply_language.from_text(text) == "en"


@pytest.mark.parametrize(
    "text",
    [
        "bank la irunthu call pannanga OTP kettanga",
        "OTP sonnen, 20000 anuppiten",
        "police nu call pannanga, the case irukku and I am scared",
        "அம்மா, வங்கியிலிருந்து போன் வந்தது",
        "my son called, அவன் OTP கேட்டான்",
        "Digital arrest CBI call",
        "OTP",
        "",
        "   ",
        "12345 !!!",
    ],
)
def test_from_text_tamil_tanglish_short_or_unsure_text_is_tamil(text: str) -> None:
    assert reply_language.from_text(text) == "ta"


@pytest.mark.parametrize(
    "text",
    [
        "मुझे पुलिस का फोन आया",
        "আমাকে পুলিশ ফোন করেছে",
        "నాకు పోలీసు ఫోన్ వచ్చింది",
        "എനിക്ക് ഫോൺ വന്നു",
        "ನನಗೆ ಫೋನ್ ಬಂದಿತು",
        "hello मुझे फोन आया the call",
    ],
)
def test_from_text_other_indic_scripts_are_unsupported(text: str) -> None:
    assert reply_language.from_text(text) == "unsupported"


def test_english_verdict_level_matches_what_check_gives() -> None:
    text = "my son called and said the police will arrest me, he asked for the OTP"
    assert reply_language.from_text(text) == "en"
    assert scam_rules.check(text).level in ("danger", "suspicious")
