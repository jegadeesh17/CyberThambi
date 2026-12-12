import ast
import sys
from pathlib import Path

from app import scam_rules, texts_ta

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
