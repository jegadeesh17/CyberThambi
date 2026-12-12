import ast
import json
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
        "Police officer called, digital arrest, I already sent money",
        "Someone called me",
        "I have written it often, please listen",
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
        "I already sent money, sollunga what to do",
        "unga account la call vandhuchu",
        "please help, avanga money kettanga",
        "bank officer called, naan sonnen",
        "paiyan call pannan",
        "அம்மா, வங்கியிலிருந்து போன் வந்தது",
        "my son called, அவன் OTP கேட்டான்",
        "Digital arrest CBI call",
        "Digital arrest CBI call, share OTP now",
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


EVAL_DIR = Path(__file__).resolve().parents[1] / "eval"


def test_from_text_routes_every_eval_message_by_its_labelled_language() -> None:
    mismatches = []
    total = 0
    for name in ("heldout.json", "dev_digital_arrest.json"):
        for item in json.loads((EVAL_DIR / name).read_text(encoding="utf-8")):
            total += 1
            expected = "en" if item["lang"] == "en" else "ta"
            if reply_language.from_text(item["text"]) != expected:
                mismatches.append((name, item["id"], item["lang"]))
    assert total > 0
    assert mismatches == []


@pytest.mark.parametrize(
    "text",
    [
        "Bank manager pesuraru, account block aagum, OTP sollu",
        "OTP sollu illana account block",
        "SBI KYC update pannalainaa account close aagum",
        "Customs officer pesinaaru, my son arrest aaiduvan",
    ],
)
def test_from_text_short_tanglish_with_english_nouns_is_tamil(text: str) -> None:
    assert reply_language.from_text(text) == "ta"


@pytest.mark.parametrize(
    "text",
    [
        "Police officer called, digital arrest, I already sent money",
        "my son called and said the police will arrest me, he asked for the OTP",
        "Someone called saying they are from CBI",
    ],
)
def test_from_text_english_retelling_with_function_words_stays_english(text: str) -> None:
    assert reply_language.from_text(text) == "en"


@pytest.mark.parametrize("probability", [1.5, -0.1])
def test_from_voice_ignores_a_probability_outside_zero_to_one(probability: float) -> None:
    assert reply_language.from_voice("en-IN", probability) == "ta"
    assert reply_language.from_voice("hi-IN", probability) == "ta"
