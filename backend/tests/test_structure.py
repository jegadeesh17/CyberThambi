import ast
import sys
from pathlib import Path

from app import scam_rules, texts_en, texts_ta

FORBIDDEN_SAFE_WORDS = ("safe", "பாதுகாப்பானது", "paadhugaappu")


def test_scam_rules_imports_only_stdlib_and_texts_ta() -> None:
    source_path = Path(scam_rules.__file__)
    tree = ast.parse(source_path.read_text(encoding="utf-8"))

    imported_roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported_roots.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module is None:
                continue
            if node.module == "app":
                for alias in node.names:
                    assert alias.name == "texts_ta", f"Unexpected app import: {alias.name}"
            else:
                imported_roots.add(node.module.split(".")[0])

    disallowed = imported_roots - sys.stdlib_module_names
    assert not disallowed, f"Disallowed non-stdlib imports in scam_rules.py: {disallowed}"


def test_every_stem_is_pre_normalised() -> None:
    for cue in scam_rules.CUES:
        assert cue.stems, f"{cue.rule_id} has no stems"
        for stem in cue.stems:
            assert stem == scam_rules.normalise_stem(stem), (
                f"Stem {stem!r} in {cue.rule_id} is not equal to its normalised form"
            )


def test_every_rule_id_has_a_sign_and_cue_order_is_unique() -> None:
    rule_ids = [cue.rule_id for cue in scam_rules.CUES]
    assert len(rule_ids) == 20
    assert len(set(rule_ids)) == 20
    for rule_id in rule_ids:
        assert rule_id in texts_ta.SIGNS
        assert texts_ta.SIGNS[rule_id].strip()


def test_bank_notice_is_the_only_rule_id_with_a_sign_but_no_cue() -> None:
    cue_ids = {cue.rule_id for cue in scam_rules.CUES}
    assert set(texts_ta.SIGNS) - cue_ids == {scam_rules.BANK_NOTICE}
    assert set(texts_en.SIGNS) - cue_ids == {scam_rules.BANK_NOTICE}
    assert texts_ta.SIGNS[scam_rules.BANK_NOTICE].strip()
    assert texts_en.SIGNS[scam_rules.BANK_NOTICE].strip()


def _iter_strings(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        out: list[str] = []
        for val in value.values():
            out.extend(_iter_strings(val))
        return out
    if isinstance(value, (tuple, list)):
        out = []
        for item in value:
            out.extend(_iter_strings(item))
        return out
    return []


def test_texts_ta_contains_no_safe_words() -> None:
    for name, value in vars(texts_ta).items():
        if name.startswith("_"):
            continue
        for text in _iter_strings(value):
            folded = text.casefold()
            for word in FORBIDDEN_SAFE_WORDS:
                assert word not in folded, f"Forbidden word {word!r} in texts_ta.{name}"


def test_context_and_greeting_stems_are_pre_normalised() -> None:
    for name in ("CONTEXT_STEMS", "GREETING_STEMS"):
        stems = getattr(scam_rules, name)
        assert stems, f"{name} is empty"
        assert len(set(stems)) == len(stems), f"{name} has duplicate stems"
        for stem in stems:
            assert stem == scam_rules.normalise_stem(stem), (
                f"Stem {stem!r} in {name} is not equal to its normalised form"
            )


def test_welcome_and_off_topic_texts_are_bilingual_or_tamil_and_contain_no_safe_words() -> None:
    welcome_ta, welcome_en = texts_ta.WA_WELCOME.split("\n\n")
    assert any("஀" <= ch <= "௿" for ch in welcome_ta)
    assert welcome_en.isascii()
    assert any("஀" <= ch <= "௿" for ch in texts_ta.WA_OFF_TOPIC)
    for text in (texts_ta.WA_WELCOME, texts_ta.WA_OFF_TOPIC):
        folded = text.casefold()
        for word in FORBIDDEN_SAFE_WORDS:
            assert word not in folded


def test_english_signs_cover_every_tamil_sign_key() -> None:
    assert set(texts_en.SIGNS) == set(texts_ta.SIGNS)
    assert all(sign.strip() for sign in texts_en.SIGNS.values())


def test_texts_en_contains_no_safe_words() -> None:
    forbidden = (*FORBIDDEN_SAFE_WORDS, "no risk", "genuine", "not a scam", "nothing to worry")
    for name, value in vars(texts_en).items():
        if name.startswith("_"):
            continue
        for text in _iter_strings(value):
            folded = text.casefold()
            for word in forbidden:
                assert word not in folded, f"Forbidden word {word!r} in texts_en.{name}"


_VERDICT_REPLY_CONSTANTS = (
    "WA_LEVEL_LABELS",
    "HEADLINES",
    "WA_HEARD_PREFIX",
    "WA_HEARD_FIX_HINT",
    "WA_ALREADY_PAID",
    "WA_SIGNS_TITLE",
    "WA_ADVICE_TITLE",
    "WA_CALL_1930_LINE",
    "WA_REPORT_LINE",
    "WA_FORWARD_LINE",
    "WA_PRIVACY_LINE",
    "WA_MORE_DETAIL",
    "WA_OFF_TOPIC",
    "WA_FAMILY_CARD_TEMPLATE",
    "WA_FAMILY_CARD_NO_SIGNS",
    "WA_FAMILY_CARD_SIGNS_JOINER",
)


def test_every_tamil_verdict_reply_constant_has_an_english_twin() -> None:
    for name in _VERDICT_REPLY_CONSTANTS:
        assert hasattr(texts_ta, name), f"texts_ta.{name} is missing"
        assert hasattr(texts_en, name), f"texts_en.{name} is missing"
        tamil, english = getattr(texts_ta, name), getattr(texts_en, name)
        if isinstance(tamil, dict):
            assert set(english) == set(tamil), name
        assert not any("஀" <= ch <= "௿" for text in _iter_strings(english) for ch in text), name


def test_english_family_card_templates_keep_the_signs_placeholder() -> None:
    assert "{signs}" in texts_en.WA_FAMILY_CARD_TEMPLATE
    assert "{" not in texts_en.WA_FAMILY_CARD_NO_SIGNS


def test_english_advice_has_one_line_for_each_tamil_advice_line() -> None:
    samples = {
        "danger": "Digital arrest CBI call, share OTP now",
        "suspicious": "I paid the electricity bill",
        "not_sure": "my son called about dinner",
        "link only": "please open the link and update your KYC",
        "story only": "This is a digital arrest, do not tell anyone",
        "three asks": "click the link, tell the OTP, install the app, share Aadhaar urgent",
    }
    for name, text in samples.items():
        verdict = scam_rules.check(text)
        english = scam_rules.advice_lines(verdict.level, verdict.rule_ids, texts_en)
        assert len(english) == len(verdict.advice_ta), name
        assert english[-2:] == (texts_en.CALL_FAMILY_LINE, texts_en.CALL_1930_LINE), name
        if verdict.level == "not_sure":
            assert english[0] == texts_en.NOT_SURE_LINE
    assert scam_rules.check(samples["danger"]).level == "danger"
    assert scam_rules.check(samples["suspicious"]).level == "suspicious"
    assert scam_rules.check(samples["not_sure"]).level == "not_sure"


def test_english_per_ask_advice_and_next_step_have_a_tamil_twin() -> None:
    assert set(texts_en.ADVICE_BY_RULE) == set(texts_ta.ADVICE_BY_RULE)
    assert hasattr(texts_en, "NEXT_STEP_LINE") and hasattr(texts_ta, "NEXT_STEP_LINE")
    assert all(line.strip() for line in texts_en.ADVICE_BY_RULE.values())
    assert all(line.strip() for line in texts_ta.ADVICE_BY_RULE.values())
    assert not any(
        "஀" <= ch <= "௿"
        for text in (*texts_en.ADVICE_BY_RULE.values(), texts_en.NEXT_STEP_LINE)
        for ch in text
    )


def test_tamil_advice_texts_contain_no_safe_words() -> None:
    for text in (*texts_ta.ADVICE_BY_RULE.values(), texts_ta.NEXT_STEP_LINE):
        folded = text.casefold()
        for word in FORBIDDEN_SAFE_WORDS:
            assert word not in folded


def test_pre_language_replies_and_unsupported_language_reply_are_bilingual() -> None:
    names = (
        "WA_LANG_UNSUPPORTED",
        "WA_VOICE_DOWN",
        "WA_CANT_HEAR",
        "WA_UNSUPPORTED",
        "WA_MEDIA_TYPE_IT",
    )
    for name in names:
        tamil_part, english_part = getattr(texts_ta, name).split("\n\n")
        assert any("஀" <= ch <= "௿" for ch in tamil_part), name
        assert english_part.isascii(), name
        folded = getattr(texts_ta, name).casefold()
        for word in FORBIDDEN_SAFE_WORDS:
            assert word not in folded
    assert "Tamil and English" in texts_ta.WA_LANG_UNSUPPORTED
