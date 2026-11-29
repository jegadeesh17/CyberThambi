import json
from pathlib import Path

from app import scam_rules

SAMPLES_PATH = Path(__file__).resolve().parents[2] / "frontend" / "src" / "samples.json"


def test_frontend_samples_match_expected_levels() -> None:
    samples = json.loads(SAMPLES_PATH.read_text(encoding="utf-8"))
    assert len(samples) >= 4

    by_id = {item["id"]: item["text"] for item in samples}

    assert scam_rules.check(by_id["digital-arrest"]).level == "danger"
    assert scam_rules.check(by_id["bank-kyc-otp"]).level == "danger"
    assert scam_rules.check(by_id["eb-power-cut"]).level in ("suspicious", "danger")
    assert scam_rules.check(by_id["relative-message"]).level != "danger"
