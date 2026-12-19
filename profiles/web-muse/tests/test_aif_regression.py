from __future__ import annotations

import hashlib
import json
from pathlib import Path

from conftest import make_policy
from web_muse.service import WebMuseService


PROFILE_DIR = Path(__file__).resolve().parents[1]
FIXTURE_DIR = PROFILE_DIR / "fixtures" / "aif-comparison-2026-12-16"
FIXTURE = json.loads((FIXTURE_DIR / "task.json").read_text(encoding="utf-8"))
AIF_BODY = (FIXTURE_DIR / FIXTURE["snapshots"]["aif_discussion_excerpt"]).read_text(encoding="utf-8")
CKRS_BODY = (FIXTURE_DIR / FIXTURE["snapshots"]["ckrs_readme_excerpt"]).read_text(encoding="utf-8")


def _line_citation(tdir: Path, fetch_id: str, excerpt: str) -> dict:
    snap = next((tdir / "snapshots" / fetch_id).glob("*.md"))
    for idx, line in enumerate(snap.read_text(encoding="utf-8").splitlines(), start=1):
        if excerpt in line:
            return {"fetch_id": fetch_id, "line": idx, "excerpt": excerpt,
                    "authority": "official", "freshness": "current"}
    raise AssertionError(f"excerpt not in {snap}: {excerpt}")


def run_aif_regression(tmp_path, net):
    discovery_html = (
        "<html><body>"
        '<a href="//duckduckgo.com/l/?uddg=https%3A%2F%2Faif.example.test%2F2026-12-16%2Faif-comparison&amp;rut=a">AIF</a>'
        '<a href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fdocs.example.test%2FCKRS-README.md&amp;rut=b">CKRS</a>'
        "</body></html>"
    )
    net.set_route("lite.duckduckgo.com", "/lite/",
                  headers={"Content-Type": "text/html; charset=utf-8"}, body=discovery_html)
    net.set_route("aif.example.test", "/2026-12-16/aif-comparison",
                  headers={"Content-Type": "text/markdown; charset=utf-8"}, body=AIF_BODY)
    net.set_route("docs.example.test", "/CKRS-README.md",
                  headers={"Content-Type": "text/markdown; charset=utf-8"}, body=CKRS_BODY)
    policy = make_policy(tmp_path / "policy.json", allowed_roots=["base.example.test"],
                         timeout_seconds=0.5, max_response_bytes=4096)
    service = WebMuseService(tmp_path / "data", policy_path=policy)
    st = service.create_task(
        FIXTURE["question"], FIXTURE["scope_id"], FIXTURE["authorized_hosts"],
        search_query=FIXTURE["search_query"], retries=1,
    )
    tid = st["task_id"]
    st = service.discover(tid)
    assert [c["url"] for c in st["discovery"]["candidates"]] == FIXTURE["candidate_urls"]
    # Agent auto-approval is allowed because both hosts are in the user task scope.
    st = service.approve(tid, candidate_ids=["cand-001", "cand-002"], actor="agent")
    assert st["approvals"]["approved_hosts"] == sorted(FIXTURE["authorized_hosts"])
    assert all(r.get("basis") == "WITHIN_USER_TASK_SCOPE_AUTO_APPROVED"
               for r in st["approvals"]["records"] if r.get("decision") == "APPROVED")
    st = service.fetch(tid)
    assert st["current_state"] == "grading"
    assert all(f["status"] == "HIT" for f in st["fetches"])
    tdir = tmp_path / "data" / "tasks" / tid
    source_to_fetch = {
        "aif_discussion_excerpt": "fetch-001",
        "ckrs_readme_excerpt": "fetch-002",
    }
    claims = []
    for c in FIXTURE["claims"]:
        citations = []
        for sup in c["support"]:
            citations.append(_line_citation(
                tdir, source_to_fetch[sup["source"]], sup["excerpt"]))
        claims.append({
            "claim_id": c["claim_id"], "text": c["text"],
            "material": bool(c.get("material", True)),
            "quantitative": bool(c.get("quantitative", False)),
            "challenge_query": c["challenge_query"],
            "support": citations, "contrary": [],
            **({"semantic_alignment": {"aligned": True,
                                       "quote": c["support"][0]["excerpt"]}}
               if c["support"] else {}),
            "contrary_disposition": "UNRESOLVED",
        })
    synthesis = {
        "conclusion_md": (
            "依 2026-12-16 AIF 對比任務：CKRS 的 Composable Knowledge & Research Stack "
            "定位由 AIF 對比摘錄與 CKRS README 兩個獨立來源支持；量化倉庫數字僅有單一來源，"
            "保持 INSUFFICIENT；19 個 repository 全部可存取的宣稱無來源支持，保持 UNVERIFIED。"
        ),
        "claims": claims,
        "unresolved_gaps": ["AIF 對比完整私有匯出未放入公開 repo；本回歸使用 public-safe 摘錄。"] ,
    }
    st = service.synthesize(tid, synthesis)
    assert st["completed"] is True
    grading = st["grading"]
    by_id = {c["claim_id"]: c for c in grading["claims"]}
    for expected in FIXTURE["claims"]:
        assert by_id[expected["claim_id"]]["status"] == expected["expected_status"]
    assert grading["research_status"] == FIXTURE["expected_research_status"]
    for fam, outcome in FIXTURE["expected_coverage_families"].items():
        assert grading["families"][fam]["outcome"] == outcome
    ledger = json.loads((tdir / "deliverables" / "coverage-ledger.json").read_text(encoding="utf-8"))
    assert ledger["status"]["retrieval_label"] == "BRIDGE_RETRIEVAL_NOT_CKRS_U1"
    assert ledger["status"]["formal_release"] == "OWNER_AUTHORIZED_PROFILE_RELEASE"
    assert ledger["status"]["profile_placement"] == "ADDITIVE_PROFILE_NOT_PRIMARY"
    assert ledger["status"]["base_core"]["version"] == "0.5.0"
    assert ledger["status"]["base_core"]["primary_status"] == "PRIMARY_RELEASED"
    assert ledger["claim_grades"][0]["grade_bucket"] == "VERIFIED"
    assert ledger["claim_grades"][1]["grade_bucket"] == "INSUFFICIENT"
    assert ledger["claim_grades"][2]["grade_bucket"] == "UNVERIFIED"
    gaps = (tdir / "deliverables" / "unresolved-gaps.md").read_text(encoding="utf-8")
    assert "C2" in gaps and "INSUFFICIENT" in gaps
    assert "C3" in gaps and "UNVERIFIED" in gaps
    assert "AIF 對比完整私有匯出" in gaps
    snapshot_hashes = [
        f.get("snapshot_sha256") for f in sorted(st["fetches"], key=lambda x: x["fetch_id"])
    ]
    return {
        "task_id": tid,
        "decision_digest": grading["decision_digest"],
        "research_status": grading["research_status"],
        "claim_statuses": {c["claim_id"]: c["status"] for c in grading["claims"]},
        "snapshot_hashes": snapshot_hashes,
        "ledger": ledger,
    }


def test_aif_comparison_2026_12_16_regression_reproducible(tmp_path, net):
    # Fixture provenance is explicit and the full private AIF export is not copied.
    assert FIXTURE["created_for_date"] == "2026-12-16"
    assert FIXTURE["provenance"]["source_file_sha256"] == (
        "4273d2bfb23517ec76b6ae2c35a99495843ab7ccfbe59b59154597154f7ab827"
    )
    assert FIXTURE["provenance"]["excerpt_only"] is True
    run1 = run_aif_regression(tmp_path / "run1", net)
    run2 = run_aif_regression(tmp_path / "run2", net)
    assert run1["research_status"] == run2["research_status"] == "LIMITED"
    assert run1["claim_statuses"] == run2["claim_statuses"] == {
        "C1": "VERIFIED", "C2": "INSUFFICIENT", "C3": "UNVERIFIED",
    }
    assert run1["snapshot_hashes"] == run2["snapshot_hashes"]
    assert len(run1["snapshot_hashes"]) == 2
    assert all(len(h) == 64 for h in run1["snapshot_hashes"])
    assert run1["decision_digest"] == run2["decision_digest"]
    assert run1["decision_digest"] == (
        "e9232b9832c7057df7663407846de0029a105b5d0d8c5b93318f72d09cf02a47"
    )
    assert len(run1["decision_digest"]) == 64
    # Ledger core (statuses, families, digest) is reproducible even though local
    # task ids and wall-clock fields differ between runs.
    def ledger_core(ledger):
        families = ledger.get("coverage_families") or {}
        return {
            "status": {
                "research_status": (ledger.get("status") or {}).get("research_status"),
                "status_reason": (ledger.get("status") or {}).get("status_reason"),
                "formal_release": (ledger.get("status") or {}).get("formal_release"),
                "retrieval_label": (ledger.get("status") or {}).get("retrieval_label"),
            },
            "claims": [
                {
                    "claim_id": c.get("claim_id"),
                    "grade_bucket": c.get("grade_bucket"),
                    "status": c.get("status"),
                    "reason": c.get("reason"),
                    "independent_support_count": c.get("independent_support_count"),
                    "support_refs": [
                        {
                            "source_id": r.get("source_id"),
                            "origin": r.get("origin"),
                            "locator": r.get("locator"),
                            "source_digest": r.get("source_digest"),
                        }
                        for r in (c.get("support_refs") or [])
                    ],
                }
                for c in (ledger.get("claim_grades") or [])
            ],
            "coverage": {
                fam: {"outcome": (info or {}).get("outcome"),
                      "attempted": bool((info or {}).get("attempted"))}
                for fam, info in families.items()
            },
            "decision_digest": ledger.get("decision_digest"),
        }
    assert ledger_core(run1["ledger"]) == ledger_core(run2["ledger"])
