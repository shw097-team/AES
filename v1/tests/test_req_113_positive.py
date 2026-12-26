import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import stages_v1

def test_req_113_positive(tmp_path):
    raw = tmp_path / "raw.md"; raw.write_text("full independent review text\n", encoding="utf-8")
    axes = [{"axis": a, "status": "PASS"} for a in stages_v1.ABAR_AXES_REQUIRED]
    receipts = {}
    for profile in stages_v1.PROFILES:
        r = stages_v1.issue_review_receipt(
            profile, reviewer_context_id="fresh-ctx", maker_context_id="main",
            subject_digest="a"*64, plan_digest="b"*64, oracle_digest="c"*64,
            revision="2026.12.23-r14", axes=axes if profile == "ABAR" else [{"axis":"full","status":"PASS"}],
            raw_ref=str(raw),
        )
        receipts[profile] = r
        adm = stages_v1.stage_admission(profile, r, expected_subject_digest="a"*64,
                                        expected_plan_digest="b"*64, expected_oracle_digest="c"*64)
        assert adm["ok"] is True and adm["profile"] == profile
    store = tmp_path / "reviews.json"
    store.write_text(json.dumps({"schema_version":1,"receipts":list(receipts.values())}), encoding="utf-8")
    inv = stages_v1.persist_invalidation(store, reason="source_changed", subject_digest="a"*64)
    assert inv["stale_marked"] == 3
    assert all(x["stale"] is True for x in json.loads(store.read_text(encoding="utf-8"))["receipts"])
