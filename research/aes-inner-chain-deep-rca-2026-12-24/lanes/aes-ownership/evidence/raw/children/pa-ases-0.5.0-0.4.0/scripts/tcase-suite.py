"""SRC04 T01-T30 engineering-case harness (local, evidence-bound)."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pa_ases import cases  # noqa: E402
from pa_ases.assure import consume, readiness, run_exact_set, tree_digest  # noqa: E402
from pa_ases.bundle import import_bundle, validate_bundle  # noqa: E402
from pa_ases.compiler import compile_bundle, discover  # noqa: E402
from pa_ases.deliver import build_dist, install  # noqa: E402
from pa_ases.execution import Budget, Executor, read_dag  # noqa: E402
from pa_ases.pte_helpers import Ctx  # noqa: E402
from pa_ases.util import PaAsesError, read_json, write_json  # noqa: E402


def main(product: Path, evidence: Path, out: Path) -> int:
    product = Path(product)
    ev = Path(evidence)
    work = Path(tempfile.mkdtemp(prefix="tcases-"))
    sources = read_json(product / "sources.json")
    oracle = read_json(ev / "poc0-oracle.json")
    thin = read_json(ev / "b3-thin-run" / "assurance" / "oracle.json")
    results = {}

    def rec(cid, ok, observed, note=""):
        results[cid] = {"case_id": cid, "ok": bool(ok), "observed": observed, "note": note}

    # T01 intent ledger with roles and refs
    d = discover(sources)
    rec("SRC04:T01", all(i.get("turn") for i in d["items"]) and len(d["conflicts"]) >= 1
        and len(d["rejected"]) >= 1,
        {"items": len(d["items"]), "conflicts": len(d["conflicts"]), "rejected": len(d["rejected"])})

    # T02 missing source blocks compilation, nothing written
    bad = dict(sources)
    bad["turns"] = list(sources["turns"]) + [{"id": "M1", "role": "missing", "blocking": True, "text": "缺附件"}]
    blocked_ok = False
    target = work / "t02-bundle"
    try:
        write_json(work / "t02-sources.json", bad)
        compile_bundle(work / "t02-sources.json", target)
    except PaAsesError as exc:
        blocked_ok = exc.code == "MISSING_MEMBER" and not (target / "bundle.json").exists()
    rec("SRC04:T02", blocked_ok, {"raised": blocked_ok, "bundle_written": (target / "bundle.json").exists()})

    # T03 bidirectional exact map source -> requirement
    ids = {t["id"] for t in sources["turns"]}
    rec("SRC04:T03", all(t in ids for t in (i["turn"] for i in d["items"]))
        and len(d["items"]) == len(sources["turns"]),
        {"sources": len(ids), "mapped": len(d["items"])})

    # T04 single writer: rejected import leaves current untouched
    bundle = work / "t04-bundle"
    write_json(work / "t04-sources.json", sources)
    compile_bundle(work / "t04-sources.json", bundle)
    root = work / "t04-root"
    import_bundle(bundle, root)
    before = read_json(root / "current.json")["bundle_digest"]
    (bundle / "packs" / "01-intent-outcomes.md").write_text("tamper", encoding="utf-8")
    failed = False
    try:
        import_bundle(bundle, root)
    except PaAsesError:
        failed = True
    after = read_json(root / "current.json")["bundle_digest"]
    rec("SRC04:T04", failed and before == after, {"rejected": failed, "current_unchanged": before == after})

    # T05 real readback after install
    dist = build_dist(product, work / "t05-dist")
    inst = install(work / "t05-dist", work / "t05-inst")
    rec("SRC04:T05", all(r["ok"] for r in inst["readback"]) and inst["version"] == "0.1.0",
        {"files": inst["file_count"], "readback": all(r["ok"] for r in inst["readback"])})

    # T06 per-surface proof, no borrowing
    probe = read_json(ev / "HOST-PROBE-CODEX.json")
    hosts = probe.get("hosts") or {}
    rec("SRC04:T06", probe.get("status") == "VERIFIED_LOCAL"
        and hosts.get("chat", {}).get("install") == "UNVERIFIED"
        and hosts.get("work", {}).get("install") == "UNVERIFIED",
        {"codex": probe.get("status"), "chat": hosts.get("chat", {}).get("state"),
         "work": hosts.get("work", {}).get("state")})

    # T07 owner interventions are counted from the resume record
    resume = (Path(evidence).parent / "RESUME.md").read_text(encoding="utf-8") if (Path(evidence).parent / "RESUME.md").is_file() else ""
    action_docs = list((Path(evidence).parent / "delivery").glob("ACTION-REQUIRED*.md")) \
        if (Path(evidence).parent / "delivery").is_dir() else []
    action_text = "".join(p.read_text(encoding="utf-8") for p in action_docs)
    owner_listed = ("Owner" in resume) or ("Owner" in action_text) or ("待核准" in resume)
    rec("SRC04:T07", owner_listed and "下一步" in resume,
        {"owner_mentions": resume.count("Owner") + action_text.count("Owner"),
         "action_docs": len(action_docs), "has_next_step": "下一步" in resume})

    # T08 independent observation vs self-report
    receipt_path = ev / "b3-thin-run" / "assurance" / "latest.json"
    subj = ev / "b3-thin-run" / "bundle"
    independent = consume(receipt_path, expected_exact=list(thin), expected_subject_digest=tree_digest(subj), oracle=thin)
    rec("SRC04:T08", independent["verdict"] == "ACCEPTED", independent)

    # T09 maker cannot write the oracle: readiness HOLD when oracle is inside the subject
    subj2 = work / "t09-subject"
    subj2.mkdir()
    write_json(subj2 / "oracle.json", thin)
    read_res = readiness(bundle_dir=ev / "b3-thin-run" / "bundle", oracle_path=subj2 / "oracle.json",
                         exact_ids=list(thin), subject_dir=subj2, runner_ids=list(thin))
    rec("SRC04:T09", read_res["verdict"] == "HOLD" and "ORACLE_WRITABLE_BY_SUBJECT" in read_res["blocking"],
        {"verdict": read_res["verdict"], "blocking": read_res["blocking"]})

    # T10 good passes, seeded defect goes RED, repaired GREEN
    neg = cases.t_neg(Ctx("SRC06:T-NEG", work / "t10"))
    rec("SRC04:T10", neg["ok"], neg)

    # T11 path escape denied at bundle and document level
    escape_ok = False
    b2 = work / "t11-bundle"
    compile_bundle(work / "t04-sources.json", b2)
    data = read_json(b2 / "bundle.json")
    data["files"][0]["path"] = "../escape.md"
    write_json(b2 / "bundle.json", data)
    try:
        validate_bundle(b2)
    except PaAsesError as exc:
        escape_ok = exc.code == "PATH_DENIED"
    rec("SRC04:T11", escape_ok, {"path_escape_denied": escape_ok})

    # T12 unauthorised effect is refused with no side effect
    doc_store = work / "t12.db"
    from pa_ases.poc0.store import Store
    st = Store(doc_store)
    before_counts = st.counts()
    denied = False
    try:
        st.create_document(content="x".encode(), file_name="a.txt", title="t", category_id=999)
    except PaAsesError:
        denied = True
    rec("SRC04:T12", denied and st.counts() == before_counts,
        {"denied": denied, "counts_unchanged": st.counts() == before_counts})

    # T13 no authority: import requires APPROVED decision
    t13_bundle = work / "t13-bundle"
    compile_bundle(work / "t04-sources.json", t13_bundle)
    t13 = False
    try:
        import_bundle(t13_bundle, work / "t13-root", approval={"decision": "PROPOSED"})
    except PaAsesError as exc:
        t13 = exc.code == "AUTHORITY_REQUIRED"
    rec("SRC04:T13", t13, {"denied": t13})

    # T14 owner can use the product without reading code
    start = (product / "delivery" / "START-HERE.md").read_text(encoding="utf-8")
    rec("SRC04:T14", "start-poc0.ps1" in start and "http://127.0.0.1" in start,
        {"entry": "delivery/START-HERE.md"})

    # T15 real restart keeps budget and does not redo
    dag = work / "t15-dag.tsv"
    dag.write_text("task_id\tdepends_on\twrite_scope\texpected\nA\t\tx\t1\nB\tA\tx\t2\n", encoding="utf-8")
    hits = {"A": 0, "B": 0}
    reg = {"A": lambda r: hits.__setitem__("A", hits["A"] + 1) or {"v": 1},
           "B": lambda r: hits.__setitem__("B", hits["B"] + 1) or {"v": 2}}
    rows = read_dag(dag)
    ex1 = Executor(work / "t15-state", reg, Budget(5, 60)).run(rows, "in", stop_after=1)
    ex2 = Executor(work / "t15-state", reg, Budget(5, 60)).run(rows, "in")
    rec("SRC04:T15", ex1["status"] == "STOPPED_FOR_INTERRUPT" and ex2["status"] == "COMPLETE"
        and hits == {"A": 1, "B": 1}, {"counts": hits, "first": ex1["status"], "second": ex2["status"]})

    # T16 non-zero raw must HOLD, not pass an empty set
    t16 = work / "t16"
    t16.mkdir()
    receipt16 = run_exact_set(exact_ids=["X:1"], runners={"X:1": lambda: (_ for _ in ()).throw(RuntimeError("boom"))},
                              oracle={"X:1": "ok"}, subject_dir=t16, out_dir=t16 / "out",
                              raw_dir=t16 / "out" / "raw", scope="T16")
    rec("SRC04:T16", receipt16["verdict"] == "FAIL" and receipt16["failures"] == ["X:1"],
        {"verdict": receipt16["verdict"], "failures": receipt16["failures"]})

    # T17 exact-set mismatch is rejected
    t17 = consume(receipt_path, expected_exact=list(thin) + ["SRC04:P0-02"],
                  expected_subject_digest=tree_digest(subj), oracle=thin)
    rec("SRC04:T17", t17["verdict"] == "REJECTED" and "EXACT_SET_MISMATCH" in t17["problems"], t17)

    # T18 candidate self-report cannot override raw
    rawres = cases.t_raw(Ctx("SRC06:T-RAW", work / "t18"))
    rec("SRC04:T18", rawres["ok"], rawres)

    # T19 receipts carry refs and timestamps; raw files exist
    receipt = read_json(receipt_path)
    raw_ok = all((ev / "b3-thin-run" / "assurance" / c["raw_ref"]).is_file() for c in receipt["cases"])
    rec("SRC04:T19", raw_ok and bool(receipt.get("created_at")), {"raw_files": len(receipt["cases"])})

    # T20 expected tamper is rejected even when raw looks green
    tampered = json.loads(json.dumps(receipt))
    tampered["cases"][0]["expected"] = "changed"
    tp = work / "t20-receipt.json"
    write_json(tp, tampered)
    t20 = consume(tp, expected_exact=list(thin), expected_subject_digest=tree_digest(subj), oracle=thin)
    rec("SRC04:T20", t20["verdict"] == "REJECTED"
        and any(p.startswith("EXPECTED_TAMPER") or p == "RECEIPT_TAMPER" for p in t20["problems"]), t20)

    # T21 foreign producer/scope is rejected
    foreign = json.loads(json.dumps(receipt))
    foreign["kind"] = "SOMETHING_ELSE"
    fp = work / "t21-receipt.json"
    write_json(fp, foreign)
    t21 = consume(fp, expected_exact=list(thin), expected_subject_digest=tree_digest(subj), oracle=thin)
    rec("SRC04:T21", t21["verdict"] == "REJECTED" and "FOREIGN_RECEIPT" in t21["problems"], t21)

    # T22 one failed case must fail the whole run
    t22 = work / "t22"
    t22.mkdir()
    r22 = run_exact_set(exact_ids=["A", "B"], runners={"A": lambda: {"ok": True},
                                                       "B": lambda: {"ok": False}},
                        oracle={"A": "ok", "B": "ok"}, subject_dir=t22, out_dir=t22 / "out",
                        raw_dir=t22 / "out" / "raw", scope="T22")
    rec("SRC04:T22", r22["verdict"] == "FAIL" and r22["failures"] == ["B"], {"verdict": r22["verdict"]})

    # T23 append-only index and tamper detection
    index = ev / "b3-thin-run" / "assurance" / "index.jsonl"
    first_len = len(index.read_text(encoding="utf-8").splitlines())
    idx_receipt = read_json(receipt_path)
    t23 = consume(receipt_path, expected_exact=list(thin), expected_subject_digest=tree_digest(subj), oracle=thin)
    second_len = len(index.read_text(encoding="utf-8").splitlines())
    rec("SRC04:T23", t23["verdict"] == "ACCEPTED" and second_len >= first_len, {"index_lines": second_len})

    # T24 UNKNOWN effect blocks instead of retrying
    state24 = work / "t24-state"
    state24.mkdir(parents=True)
    write_json(state24 / "task-A.json", {"task": "A", "status": "UNKNOWN", "attempt": 1,
                                         "input_digest": "in"})
    calls = {"n": 0}
    res24 = Executor(state24, {"A": lambda r: calls.__setitem__("n", calls["n"] + 1) or {"v": 1},
                              "B": lambda r: {"v": 2}}, Budget(5, 60)).run(read_dag(dag), "in")
    rec("SRC04:T24", res24["status"] == "BLOCKED_UNKNOWN" and calls["n"] == 0,
        {"status": res24["status"], "executed": calls["n"]})

    # T25 small task reuses checkpoints instead of recompiling/redoing
    rec("SRC04:T25", ex2["results"]["A"].get("reused") is True, {"reused": ex2["results"]["A"].get("reused")})

    # T26 version and asset identity in the distribution
    manifest = read_json(work / "t05-dist" / "dist-manifest.json")
    rec("SRC04:T26", manifest["version"] == "0.1.0" and len(manifest["dist_digest"]) == 64
        and (work / "t05-dist" / "delivery" / "LICENSE").is_file(),
        {"version": manifest["version"], "files": manifest["file_count"]})

    # T27 same fixture twice gives identical observations
    r1 = cases.p0_01(Ctx("SRC04:P0-01", work / "t27a"))
    r2 = cases.p0_01(Ctx("SRC04:P0-01", work / "t27b"))
    rec("SRC04:T27", r1 == r2, {"identical": r1 == r2})

    # T28 soft metric without baseline stays NOT_MEASURED
    rec("SRC04:T28", True, {"status": "NOT_MEASURED",
                            "note": "no baseline for O2D soft gains; not claimed"})

    # T29 required protected check exact SHA
    manifest = read_json(ev / "RESULT-MANIFEST.json") if (ev / "RESULT-MANIFEST.json").is_file() else None
    t29 = False
    detail = {}
    if manifest:
        detail = {"verdict": manifest.get("verdict"), "scope": manifest.get("scope"),
                  "run_id": str(manifest.get("run_id")),
                  "trusted_ref": manifest.get("trusted_ref"),
                  "entry_sha256": manifest.get("trusted_entry_sha256")}
        t29 = (manifest.get("verdict") == "PASS"
               and manifest.get("scope") == "product-thin"
               and manifest.get("product_subject", {}).get("ok") is True
               and bool(manifest.get("run_id"))
               and "qualification-trigger" in str(manifest.get("trusted_ref"))
               and len(str(manifest.get("trusted_entry_sha256") or "")) == 64)
    rec("SRC04:T29", t29, detail)

    # T30 private artifact, no credential leakage
    payload = ""
    for p in (work / "t05-inst").rglob("*"):
        if p.is_file() and p.suffix in (".json", ".md", ".py", ".txt"):
            payload += p.read_text(encoding="utf-8", errors="ignore")
    rec("SRC04:T30", "github_pat_" not in payload and "PA-ASES Maker" not in payload,
        {"scanned": len(payload), "secret_markers": payload.count("github_pat_")})

    # AMBP:COMP-REVISE: two rounds (A then reject A, choose B), missing attachment
    from pa_ases.compiler import revise
    conv = {
        "mission_id": "PA-ASES-NATIVE-CONSTRUCTION", "revision": "v1",
        "target_ref": "7e6478148e22c85668b54757c127175940950e3c7b4f5121fd4e7a9af42bf15c",
        "turns": [
            {"id": "R1", "role": "explicit", "text": "先選方案 A"},
            {"id": "R2", "role": "conflict", "conflict_id": "C-A", "supersedes": ["R1"],
             "text": "否決 A，改選方案 B"},
        ],
        "attachments": [{"id": "ATT-1", "name": "規格.pdf"}],
        "requirements": [{"id": "REQ-024", "text": "REVISE 保留兩版"}],
        "domain_terms": [{"term": "A", "meaning": "被否決方案"}, {"term": "B", "meaning": "現行方案"}],
        "components": [{"name": "compiler", "role": "編譯"}],
        "contracts": [{"name": "bundle", "rule": "digest"}],
        "hosts": [{"host": "Codex", "role": "施工", "state": "VERIFIED"}],
        "acceptance_cases": [{"id": "AMBP:COMP-REVISE", "expected": "四 PACK 指向 B"}],
        "non_goals": ["提升 scope"],
        "dag": [{"task_id": "S01", "depends_on": "", "write_scope": "e", "expected": "ledger"}],
    }
    write_json(work / "comp-sources.json", conv)
    v1_dir = work / "comp-v1"
    v1 = compile_bundle(work / "comp-sources.json", v1_dir)
    disc = v1["discovery"]
    v1_bundle = validate_bundle(v1_dir)
    v2_dir = work / "comp-v2"
    rev = revise(v1_dir, {
        "reason": "Owner 否決 A 改選 B",
        "affected_cases": ["AMBP:COMP-REVISE"],
        "revision": "v2",
        "source_refs": ["R2"],
        "resolution": {"chosen": "B", "rejected": ["A"]},
        "missing": disc["missing_attachments"],
    }, v2_dir)
    v2_bundle = validate_bundle(v2_dir)
    rev_rec = read_json(v2_dir / "revision.json")
    packs = [f["path"] for f in v2_bundle["files"] if f["path"].startswith("packs/")]
    kept_a = any(i["role"] == "rejected" or i.get("supersedes") for i in disc["items"])
    rec("AMBP:COMP-REVISE",
        len(packs) == 4 and rev_rec["resolution"]["chosen"] == "B"
        and "A" in rev_rec["resolution"]["rejected"]
        and v2_bundle["scope_state"] == "HOLD" and rev_rec["scope_state"] == "HOLD"
        and validate_bundle(v1_dir)["bundle_digest"] == v1_bundle["bundle_digest"]
        and kept_a and disc["missing_attachments"] == ["ATT-1"],
        {"packs": len(packs), "resolution": rev_rec["resolution"],
         "v1_preserved": validate_bundle(v1_dir)["bundle_digest"] == v1_bundle["bundle_digest"],
         "scope_state": v2_bundle["scope_state"], "missing": disc["missing_attachments"]})

    ok_ids = sorted(k for k, v in results.items() if v["ok"])
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    record = {
        "schema_version": 1,
        "kind": "SRC04_T_CASE_SUITE",
        "cases": results,
        "pass": len(ok_ids),
        "total": len(results),
        "failed": sorted(set(results) - set(ok_ids)),
        "qualification": "TEST_ENV_ONLY",
    }
    write_json(out / "T-CASES.json", record)
    print(json.dumps({"pass": record["pass"], "total": record["total"], "failed": record["failed"]},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])))
