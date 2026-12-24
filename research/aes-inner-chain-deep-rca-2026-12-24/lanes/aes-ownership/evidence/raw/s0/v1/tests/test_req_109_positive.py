import hashlib, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from aes import oirp_v1

def test_req_109_positive(tmp_path):
    att = tmp_path / "owner_note.md"; att.write_text("Owner attached intent", encoding="utf-8")
    sha = hashlib.sha256(att.read_bytes()).hexdigest()
    sources = {
        "mission_id": "m", "revision": "v1",
        "turns": [
            {"id": "U01", "speaker": "Owner", "role": "explicit", "text": "full scope", "locator": "turn:U01"},
            {"id": "C01", "speaker": "Owner", "role": "conflict", "text": "supersede old", "supersedes": ["U00"]},
        ],
        "attachments": [{"id": "A1", "path": "owner_note.md", "sha256": sha, "bytes": att.stat().st_size, "name": "note"}],
    }
    ledger = oirp_v1.ingest_sources(sources, source_root=tmp_path)
    assert ledger["ok"] is True
    assert ledger["owner_explicit_count"] == 1 and ledger["missing_count"] == 0
    assert all(len(x["sha256"]) == 64 and x["locator"] for x in ledger["turns"])
    routes = {r: oirp_v1.route_request(r, "CREATE") for r in oirp_v1.ROUTE_PATHS}
    assert set(routes) == set(oirp_v1.ROUTE_PATHS)
    assert all(oirp_v1.route_request("NATIVE_DIRECT", p)["compile_path"] == p for p in oirp_v1.COMPILE_PATHS)

    impact = oirp_v1.delta_impact(
        {"requirements": [{"id": "REQ-AES-001"}], "requirement_traceability": [], "dag": []},
        {"added_requirements": ["REQ-AES-131"]},
    )
    assert "REQ-AES-131" in impact["affected_requirements"]
    assert "REQ-AES-131" in impact["unmapped_added_requirements"]
    assert impact["requires_recompile"] is True

    # Canonical AMBP sources store tasks/acceptance_cases as comma-separated
    # strings.  They must be split into IDs, never iterated character-by-character.
    canonical = json.loads((ROOT / "AMBP/sources.json").read_text(encoding="utf-8"))
    real = oirp_v1.delta_impact(canonical, {"requirement_ids": ["REQ-AES-107"]})
    assert "REQ-AES-107" in real["affected_requirements"]
    direct_tasks = {"T121", "T150", "T151", "T152", "T153", "T154", "T155",
                    "T156", "T157", "T158", "T159", "T160", "T161", "T208"}
    assert direct_tasks <= set(real["affected_tasks"])
    assert set(real["affected_tasks"]) > direct_tasks  # DAG descendants propagated
    assert {"AC-AES-178", "AC-AES-179"} <= set(real["affected_cases"])
    assert all(isinstance(x, str) and len(x) > 1 for x in real["affected_tasks"])
    assert all(isinstance(x, str) and x.startswith("AC-") for x in real["affected_cases"])
