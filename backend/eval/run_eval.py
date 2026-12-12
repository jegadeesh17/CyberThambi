"""Report how the scam rules do on a hand-written set of unseen descriptions.

Run from the backend folder: ``python -m eval.run_eval [--json]``.
This is a report, not a gate: it always exits 0.
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import scam_rules  # noqa: E402

DATASET_PATH = Path(__file__).resolve().parent / "heldout.json"
LEVELS = ("danger", "suspicious", "not_sure")
REQUIRED_FIELDS = ("id", "lang", "kind", "scam_type", "text", "source_note")


def load_items(path: Path = DATASET_PATH) -> list[dict[str, str]]:
    """Read the held-out items from a JSON file."""
    items = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(items, list):
        raise ValueError(f"{path} must contain a JSON list")
    return items


def _empty_counts() -> dict[str, int]:
    return {level: 0 for level in LEVELS}


def summarise(items: list[dict[str, str]]) -> dict[str, Any]:
    """Run the public check on every item and tally the levels."""
    scam_total = _empty_counts()
    harmless_total = _empty_counts()
    scam_by_lang: dict[str, dict[str, int]] = {}
    scam_by_type: dict[str, dict[str, int]] = {}
    missed_scams: list[str] = []
    harmless_danger: list[str] = []
    harmless_flagged: list[str] = []
    levels_by_id: dict[str, str] = {}

    for item in items:
        level = scam_rules.check(item["text"]).level
        levels_by_id[item["id"]] = level
        if item["kind"] == "scam":
            scam_total[level] += 1
            scam_by_lang.setdefault(item["lang"], _empty_counts())[level] += 1
            scam_by_type.setdefault(item["scam_type"], _empty_counts())[level] += 1
            if level == "not_sure":
                missed_scams.append(item["id"])
        else:
            harmless_total[level] += 1
            if level == "danger":
                harmless_danger.append(item["id"])
            if level != "not_sure":
                harmless_flagged.append(item["id"])

    kinds = Counter(item["kind"] for item in items)
    return {
        "scam_count": kinds["scam"],
        "harmless_count": kinds["harmless"],
        "scam": scam_total,
        "scam_by_lang": scam_by_lang,
        "scam_by_type": scam_by_type,
        "harmless": harmless_total,
        "missed_scams": missed_scams,
        "harmless_flagged_danger": harmless_danger,
        "harmless_flagged_any": harmless_flagged,
        "levels_by_id": levels_by_id,
    }


def _line(label: str, counts: dict[str, int]) -> str:
    total = sum(counts.values())
    cells = "  ".join(f"{level}={counts[level]}" for level in LEVELS)
    return f"  {label:<20} n={total:<3} {cells}"


def format_report(summary: dict[str, Any]) -> str:
    """Render the summary as plain text."""
    scam_n = summary["scam_count"]
    caught = scam_n - summary["scam"]["not_sure"]
    lines = [
        f"Scam descriptions: {scam_n}",
        _line("all", summary["scam"]),
        f"  flagged (danger or suspicious): {caught}/{scam_n}",
        "By language:",
    ]
    lines += [_line(lang, counts) for lang, counts in sorted(summary["scam_by_lang"].items())]
    lines.append("By scam type:")
    lines += [_line(kind, counts) for kind, counts in sorted(summary["scam_by_type"].items())]
    lines += [
        f"Harmless messages: {summary['harmless_count']}",
        _line("all", summary["harmless"]),
        "Missed scams (not_sure): " + (", ".join(summary["missed_scams"]) or "none"),
        "Harmless flagged danger: " + (", ".join(summary["harmless_flagged_danger"]) or "none"),
        "Harmless flagged danger or suspicious: "
        + (", ".join(summary["harmless_flagged_any"]) or "none"),
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Print the report. Always returns 0."""
    parser = argparse.ArgumentParser(description="Held-out accuracy report for the scam rules.")
    parser.add_argument("--json", action="store_true", help="print the summary as JSON")
    parser.add_argument(
        "--dataset",
        type=Path,
        default=DATASET_PATH,
        help="JSON file of items to score (default: heldout.json)",
    )
    args = parser.parse_args(argv)

    summary = summarise(load_items(args.dataset))
    if args.json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        print(format_report(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
