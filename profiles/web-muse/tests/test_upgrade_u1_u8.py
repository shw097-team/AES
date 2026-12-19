"""U1-U8 upgrade tests (2026-12-16)."""
from __future__ import annotations
import json
from pathlib import Path
from conftest import make_policy
from web_muse.service import WebMuseService
from web_muse.util import host_authorized

def make_service(tmp_path, net):
    policy = make_policy(tmp_path / "policy.json", allowed_roots=["base.example.test"],
                         timeout_seconds=0.5, max_response_bytes=4096)
    return WebMuseService(tmp_path / "data", policy_path=policy)

def test_u1_host_authorized():
    assert host_authorized("www.python.org", ["python.org"]) == (True, "python.org", "WWW_NORMALIZED")
    assert host_authorized("docs.python.org", ["python.org"])[2] == "SUBDOMAIN_INHERITED"
    assert host_authorized("python.org", ["www.python.org"])[0]
    assert not host_authorized("evilpython.org", ["python.org"])[0]
    assert not host_authorized("python.org.evil.com", ["python.org"])[0]

def test_u3_u4_u5_multi_discover_auto_approve_backfill_autosupport(tmp_path, net):
    service = make_service(tmp_path, net)
    st = service.create_task("What is CKRS?", "up-scope",
        ["approved.example.test", "second.example.test", "blocked.example.test"],
        search_query="CKRS Composable Knowledge", retries=0, upgrade_defaults=True)
    tid = st["task_id"]
    st = service.discover(tid)
    assert st["discovery"]["candidate_count"] == 3  # merged+deduped across queries
    st = service.approve_auto(tid, top=2)
    assert len(st["approvals"]["approved_urls"]) == 2
    st = service.fetch(tid)  # backfill to >=3 usable
    usable = [f for f in st["fetches"] if f["status"] in ("HIT", "PARTIAL")]
    assert len(usable) >= 3
    st = service.synthesize(tid, {
        "conclusion_md": "CKRS 結論。",
        "claims": [{"claim_id": "C1", "text": "CKRS is Composable Knowledge & Research Stack", "semantic_alignment": {"aligned": True, "quote": "Composable Knowledge & Research Stack"},
                    "material": True, "keywords": ["Composable Knowledge & Research Stack"],
                    "challenge_query": "NO-COUNTEREVIDENCE-C1",
                    "support": [], "contrary": [], "contrary_disposition": "UNRESOLVED"}],
        "unresolved_gaps": []})
    grades = {c["claim_id"]: c["status"] for c in st["grading"]["claims"]}
    assert grades["C1"] == "VERIFIED"  # auto-scanned 2 independent origins

def test_u2_seed_when_inscope_candidates_lt2(tmp_path, net):
    service = make_service(tmp_path, net)
    st = service.create_task("seed relax", "seed2", ["approved.example.test"],
                             search_query="CKRS", retries=0)
    tid = st["task_id"]; service.discover(tid)  # 1 in-scope candidate
    st = service.approve(tid, urls=["https://approved.example.test/other.md"], actor="agent")
    assert "https://approved.example.test/other.md" in st["approvals"]["operator_seeded_urls"]

def test_u6_local_source_and_u7_failure_package(tmp_path, net):
    root = tmp_path / "localroot"; (root / "docs").mkdir(parents=True)
    (root / "docs" / "rules.md").write_text(
        "# Rules\nVERIFIED requires two independent source groups.\n"
        "Challenge receipt is mandatory.\n", encoding="utf-8")
    (root / "other.md").write_text(
        "# Other\nIndependent: two independent source groups required.\n"
        "Challenge receipt mandatory here too.\n", encoding="utf-8")
    service = make_service(tmp_path, net)
    st = service.create_task("local rules", "local-scope", ["approved.example.test"],
        search_query="rules", retries=0, local_roots=[str(root)],
        local_files=["docs/rules.md", "other.md"], upgrade_defaults=True)
    tid = st["task_id"]
    st = service.failure_package(tid, "test failure")
    assert st["failure_package"]["research_status"] == "FAILED"
    assert (service.tasks_dir / tid / "deliverables-failure" / "failure-report.md").is_file()
    service.discover(tid); service.approve_auto(tid, top=1)
    st = service.fetch(tid)
    locals_ = [f for f in st["fetches"] if f["source"] == "local"]
    assert len(locals_) == 2 and all(f["status"] == "HIT" for f in locals_)
    st = service.synthesize(tid, {
        "conclusion_md": "本地規則結論。",
        "claims": [{"claim_id": "C1", "text": "two independent source groups",
                    "material": True, "keywords": ["two independent source groups"],
                    "challenge_query": "NO-COUNTEREVIDENCE-C1", "support": [],
                    "contrary": [], "contrary_disposition": "UNRESOLVED"}],
        "unresolved_gaps": []})
    assert st["grading"]["claims"][0]["status"] == "VERIFIED"

def test_u8_bing_rss_engine(tmp_path, net):
    net.set_route("www.bing.com", "/search", status=200,
        headers={"Content-Type": "text/xml; charset=utf-8"},
        body=('<?xml version="1.0"?><rss><channel>'
              '<link>https://www.bing.com/search?q=x</link>'
              '<item><link>https://approved.example.test/doc.md</link></item>'
              '<item><link>https://second.example.test/note.md</link></item>'
              '</channel></rss>'))
    import subprocess, sys
    policy = make_policy(tmp_path / "policy.json", allowed_roots=["base.example.test"])
    bridge = Path(__file__).resolve().parents[1] / "bridge" / "ckrs_bridge.py"
    proc = subprocess.run([sys.executable, "-B", str(bridge), "discover",
        "--query", "CKRS", "--config", str(policy), "--out", str(tmp_path / "o"),
        "--retries", "0", "--engine", "bing-rss"], capture_output=True, text=True)
    body = json.loads(proc.stdout)
    assert body["engine"] == "bing-rss"
    assert [c["host"] for c in body["candidates"]] == ["approved.example.test", "second.example.test"]
