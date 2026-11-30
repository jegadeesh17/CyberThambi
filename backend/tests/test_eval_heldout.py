import json

from eval import run_eval


def test_heldout_file_has_enough_complete_items() -> None:
    items = run_eval.load_items()
    scams = [item for item in items if item["kind"] == "scam"]
    harmless = [item for item in items if item["kind"] == "harmless"]
    assert len(scams) >= 36
    assert len(harmless) >= 18
    for item in items:
        for field in run_eval.REQUIRED_FIELDS:
            assert isinstance(item.get(field), str) and item[field].strip(), (item.get("id"), field)
        assert item["lang"] in {"ta", "tanglish", "en"}
        assert item["kind"] in {"scam", "harmless"}
    assert len({item["id"] for item in items}) == len(items)


def test_summary_runs_and_accounts_for_every_item() -> None:
    items = run_eval.load_items()
    summary = run_eval.summarise(items)
    assert sum(summary["scam"].values()) == summary["scam_count"]
    assert sum(summary["harmless"].values()) == summary["harmless_count"]
    assert len(summary["levels_by_id"]) == len(items)
    assert json.dumps(summary)
    assert "Scam descriptions" in run_eval.format_report(summary)
