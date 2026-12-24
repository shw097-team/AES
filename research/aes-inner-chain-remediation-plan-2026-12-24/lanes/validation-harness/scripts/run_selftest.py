#!/usr/bin/env python3
"""Build the synthetic fixed fixture, run positive + negative self-tests."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import zipfile
from pathlib import Path

from fixture_builder import build_fixture
from verify_remediation import sha256_file, sha256_json


def rmtree_force(path: Path) -> None:
    def _onerror(func, p, _exc):
        try:
            os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
        except OSError:
            pass
        func(p)
    shutil.rmtree(path, onerror=_onerror)


def run(argv: list[str], *, cwd: Path | None = None) -> dict:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    env["AES_REMEDIATION_FIXTURE"] = "1"
    cp = subprocess.run([str(x) for x in argv], cwd=str(cwd) if cwd else None,
                        capture_output=True, text=True, env=env, timeout=300)
    return {"argv": [str(x) for x in argv], "returncode": cp.returncode,
            "stdout": cp.stdout, "stderr": cp.stderr}


def commit(repo: Path, msg: str) -> None:
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True, capture_output=True)
    cp = subprocess.run(["git", "-C", str(repo), "commit", "-m", msg],
                        capture_output=True, text=True)
    if cp.returncode != 0:
        raise RuntimeError(cp.stdout + cp.stderr)


def rewrite_zip_without_py(path: Path, keep_prefix: str = "") -> None:
    with zipfile.ZipFile(path) as zf:
        files = {n: zf.read(n) for n in zf.namelist() if not n.endswith("/")}
    files = {n: b for n, b in files.items() if not n.endswith(".py")}
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for n in sorted(files):
            info = zipfile.ZipInfo(n, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, files[n])


def mutate_stale_cache(ws: Path) -> None:
    p = ws / "AES" / "src" / "aes" / "child_runtime.py"
    text = p.read_text(encoding="utf-8")
    assert "STRICT_PIN = True" in text
    p.write_text(text.replace("STRICT_PIN = True", "STRICT_PIN = False", 1), encoding="utf-8")
    commit(ws / "AES", "mutant: stale cache accepted")


def mutate_missing_pa_runtime(ws: Path) -> None:
    p = ws / "home" / ".codex" / "plugins" / "cache" / "m" / "comp" / "0.6.0" / "src"
    if p.exists():
        shutil.rmtree(p)


def mutate_metadata_only_zip(ws: Path) -> None:
    rewrite_zip_without_py(ws / "AES-PA-ASES" / "plugin-dist" / "pa-ases-blueprint-compiler.zip")
    commit(ws / "AES-PA-ASES", "mutant: metadata-only plugin zip")


def mutate_wrong_version(ws: Path) -> None:
    p = ws / "AES-CKRS" / "plugin-dist" / "ckrs" / "scripts" / "ckrs_runtime" / "__init__.py"
    p.write_text('__version__ = "0.6.0"\n', encoding="utf-8")
    commit(ws / "AES-CKRS", "mutant: wrong CKRS runtime version")


def mutate_broad_scope(ws: Path) -> None:
    p = ws / "AES" / "AMBP" / "dag.tsv"
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.startswith("T218\t"):
            parts = line.split("\t")
            parts[3] = "AES/src/aes; AES-PA-ASES/src; AES-CKRS/plugin-dist"
            line = "\t".join(parts)
        out.append(line)
    p.write_text("\n".join(out) + "\n", encoding="utf-8")
    commit(ws / "AES", "mutant: broad r15 write scope")


def mutate_overlap_scope(ws: Path) -> None:
    p = ws / "AES" / "AMBP" / "dag.tsv"
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.startswith("T225\t"):
            parts = line.split("\t")
            parts[3] += "; AES/AMBP/dag.tsv"
            line = "\t".join(parts)
        out.append(line)
    p.write_text("\n".join(out) + "\n", encoding="utf-8")
    commit(ws / "AES", "mutant: overlapping r15 task scope")


def mutate_cr_closure_aes(ws: Path) -> None:
    p = ws / "AES" / "AMBP" / "governance" / "CR-CLOSURE-AMENDMENT-R15.tsv"
    lines = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.startswith("CR-V1-07\t"):
            parts = line.split("\t")
            parts[2] = "src/aes/trust_anchors.py;AES/evidence/remediation/receipt.json"
            line = "\t".join(parts)
        lines.append(line)
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    commit(ws / "AES", "mutant: CR closure back to AES")


def mutate_mirror_mismatch(ws: Path) -> None:
    p = ws / "AES" / "AMBP" / "README.md"
    p.write_text(p.read_text(encoding="utf-8") + "\nUNMIRRORED CHANGE\n", encoding="utf-8")
    commit(ws / "AES", "mutant: mirror mismatch")


def mutate_r12_extra_r15_file(ws: Path) -> None:
    (ws / "AES" / "AMBP" / "EXTRA.md").write_text("root extra\n", encoding="utf-8")
    (ws / "AES" / "AMBP" / "r15" / "EXTRA.md").write_text("r15 extra different\n", encoding="utf-8")
    commit(ws / "AES", "mutant: undeclared r15 extra file")


def mutate_r12_root_cr_rewrite(ws: Path) -> None:
    for rel in ("AES/AMBP/governance/CR-REGISTER.tsv", "AES/AMBP/r15/governance/CR-REGISTER.tsv"):
        p = ws / rel
        text = p.read_text(encoding="utf-8").replace("CR-V1-07\tP0\thistorical fixture", "CR-V1-07\tP0\tREWRITTEN HISTORY")
        p.write_text(text, encoding="utf-8")
    commit(ws / "AES", "mutant: rewrite root historical CR and sync r15")


def mutate_published_claim_without_grant(ws: Path) -> None:
    grant = ws / "AES" / "evidence" / "r15" / "release-grant.json"
    if grant.exists():
        grant.unlink()
    commit(ws / "AES", "mutant: remove grant while published artifacts remain")


def mutate_tampered_receipt(ws: Path) -> None:
    p = ws / "AES" / "evidence" / "remediation" / "receipt.json"
    obj = json.loads(p.read_text(encoding="utf-8"))
    obj["verdict"] = "TAMPERED_WITHOUT_RESEAL"
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    commit(ws / "AES", "mutant: tampered receipt")


def mutate_forged_subject_resealed(ws: Path) -> None:
    p = ws / "AES" / "evidence" / "remediation" / "receipt.json"
    obj = json.loads(p.read_text(encoding="utf-8"))
    obj["subject_tree_digest"] = "0" * 64
    obj.pop("receipt_digest", None)
    obj["receipt_digest"] = sha256_json(obj)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    commit(ws / "AES", "mutant: forged subject digest resealed")


def mutate_tampered_remote_asset(ws: Path) -> None:
    p = ws / "remotes" / "AES.git.assets" / "aes-1.1.0-plugin.zip"
    p.write_bytes(p.read_bytes() + b"TAMPERED")


MUTANTS = [
    ("stale_cache", mutate_stale_cache, ["R-04"], 1),
    ("missing_pa_runtime", mutate_missing_pa_runtime, ["R-03", "R-08", "R-09"], 1),
    ("metadata_only_plugin_zip", mutate_metadata_only_zip, ["R-02"], 1),
    ("wrong_version", mutate_wrong_version, ["R-05"], 1),
    ("broad_write_scope", mutate_broad_scope, ["R-10"], 1),
    ("overlap_r15_scope", mutate_overlap_scope, ["R-10"], 1),
    ("cr_closure_aes", mutate_cr_closure_aes, ["R-11"], 1),
    ("mirror_mismatch", mutate_mirror_mismatch, ["R-12"], 1),
    ("r12_extra_r15_file", mutate_r12_extra_r15_file, ["R-12"], 1),
    ("r12_root_cr_rewrite", mutate_r12_root_cr_rewrite, ["R-12"], 1),
    ("published_claim_without_grant", mutate_published_claim_without_grant, ["R-14", "R-15"], 1),
    ("tampered_remote_asset", mutate_tampered_remote_asset, ["R-15"], 1),
    ("forged_subject_resealed", mutate_forged_subject_resealed, ["R-19", "R-21"], 1),
    ("tampered_receipt", mutate_tampered_receipt, ["R-21"], 1),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lane-dir", default=str(Path(__file__).resolve().parent.parent))
    args = ap.parse_args()
    lane = Path(args.lane_dir).resolve()
    raw = lane / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    work = raw / "_w"
    if work.exists():
        rmtree_force(work)
    work.mkdir(parents=True)
    fixture_dir = work / "f"
    fixture = build_fixture(fixture_dir, oracle_dir=lane)
    ws = Path(fixture["workspace"])
    cache = Path(fixture["install_root"])
    verify = Path(__file__).resolve().parent / "verify_remediation.py"
    preflight = Path(__file__).resolve().parent / "preflight.py"
    oracle = lane / "oracle-remediation.json"
    exact = lane / "exact-set.txt"

    positive_report = raw / "selftest-positive-report.json"
    positive = run([
        sys.executable, "-B", str(verify),
        "--workspace", str(ws), "--mode", "post",
        "--install-root", str(cache), "--oracle", str(oracle),
        "--exact-set", str(exact), "--report", str(positive_report),
    ])
    (raw / "selftest-positive.stdout.txt").write_text(positive["stdout"], encoding="utf-8")
    (raw / "selftest-positive.stderr.txt").write_text(positive["stderr"], encoding="utf-8")

    preflight_report = raw / "selftest-preflight.json"
    pf = run([
        sys.executable, "-B", str(preflight),
        "--workspace", str(ws), "--lock", str(fixture_dir / "preflight-lock.json"),
        "--profile", "harness", "--json-out", str(preflight_report),
    ])
    (raw / "selftest-preflight.stdout.txt").write_text(pf["stdout"], encoding="utf-8")
    (raw / "selftest-preflight.stderr.txt").write_text(pf["stderr"], encoding="utf-8")

    summary = {
        "schema_version": 1,
        "kind": "AES_REMEDIATION_HARNESS_SELFTEST",
        "positive": {
            "returncode": positive["returncode"],
            "report": str(positive_report),
            "verdict": (json.loads(positive_report.read_text(encoding="utf-8")).get("verdict")
                        if positive_report.is_file() else None),
            "summary": (json.loads(positive_report.read_text(encoding="utf-8")).get("summary")
                        if positive_report.is_file() else None),
        },
        "preflight": {
            "returncode": pf["returncode"],
            "report": str(preflight_report),
            "verdict": (json.loads(preflight_report.read_text(encoding="utf-8")).get("verdict")
                        if preflight_report.is_file() else None),
        },
        "mutants": [],
    }
    all_ok = positive["returncode"] == 0 and pf["returncode"] == 0

    for mid, mutator, targets, expected_rc in MUTANTS:
        mroot = work / "m" / mid
        shutil.copytree(fixture_dir, mroot)
        mws = mroot / "ws"
        mcache = mws / "home" / ".codex" / "plugins" / "cache"
        mutator(mws)
        report = raw / f"selftest-mutant-{mid}.json"
        res = run([
            sys.executable, "-B", str(verify),
            "--workspace", str(mws), "--mode", "post",
            "--install-root", str(mcache), "--oracle", str(oracle),
            "--exact-set", str(exact), "--report", str(report),
        ])
        data = json.loads(report.read_text(encoding="utf-8")) if report.is_file() else {}
        failing = [
            c.get("case_id") for c in data.get("cases", []) if c.get("status") == "FAIL"
        ]
        target_failed = all(t in failing for t in targets)
        item = {
            "id": mid,
            "returncode": res["returncode"],
            "expected_returncode": expected_rc,
            "target_cases": targets,
            "target_cases_failed": target_failed,
            "failing_cases": failing,
            "verdict": data.get("verdict"),
            "report": str(report),
            "stdout": res["stdout"].strip(),
            "stderr": res["stderr"].strip()[:1000],
            "ok": res["returncode"] == expected_rc and target_failed,
        }
        if not item["ok"]:
            all_ok = False
        summary["mutants"].append(item)

    # skipped exact case: drop R-25 from exact-set only; global fail-closed exit 2
    skipped_dir = work / "m" / "skipped_exact_case"
    skipped_dir.mkdir(parents=True, exist_ok=True)
    bad_exact = skipped_dir / "exact-set.txt"
    lines = [ln for ln in exact.read_text(encoding="utf-8").splitlines() if ln.strip() and ln.strip() != "R-25"]
    bad_exact.write_text("\n".join(lines) + "\n", encoding="utf-8")
    report = raw / "selftest-mutant-skipped_exact_case.json"
    res = run([
        sys.executable, "-B", str(verify),
        "--workspace", str(ws), "--mode", "post",
        "--install-root", str(cache), "--oracle", str(oracle),
        "--exact-set", str(bad_exact), "--report", str(report),
    ])
    data = json.loads(report.read_text(encoding="utf-8")) if report.is_file() else {}
    err_code = (data.get("error") or {}).get("code")
    item = {
        "id": "skipped_exact_case",
        "returncode": res["returncode"],
        "expected_returncode": 2,
        "target_cases": ["R-18"],
        "target_cases_failed": err_code == "EXACT_SET_MISMATCH",
        "error_code": err_code,
        "verdict": data.get("verdict"),
        "report": str(report),
        "stdout": res["stdout"].strip(),
        "stderr": res["stderr"].strip()[:1000],
        "ok": res["returncode"] == 2 and err_code == "EXACT_SET_MISMATCH",
    }
    if not item["ok"]:
        all_ok = False
    summary["mutants"].append(item)

    # Explicit no-release-grant conditional HOLD path: still 25/25 required
    # PASS, but R-14/R-15 must report HOLD_NO_RELEASE and must not claim a
    # remote publication.
    hold_root = work / "hold_no_release"
    if hold_root.exists():
        rmtree_force(hold_root)
    shutil.copytree(fixture_dir, hold_root)
    hws = hold_root / "ws"
    grant = hws / "AES" / "evidence" / "r15" / "release-grant.json"
    if grant.exists():
        grant.unlink()
    rb_path = hws / "AES" / "evidence" / "v1" / "delivery" / "remote-readback.json"
    old_rb = json.loads(rb_path.read_text(encoding="utf-8"))
    hold_rb = {
        "schema_version": 1, "kind": "AES_V1_REMOTE_READBACK",
        "status": "HOLD_NO_RELEASE", "claimed_published": False,
        "remote_main_sha": "", "tag_ref_sha": "", "tag_target_commit": "",
        "assets": [],
        "subject_tree_digest": old_rb.get("subject_tree_digest"),
        "oracle_sha256": old_rb.get("oracle_sha256"),
        "exact_set_sha256": old_rb.get("exact_set_sha256"),
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
    }
    hold_rb["receipt_digest"] = sha256_json(hold_rb)
    rb_path.write_text(json.dumps(hold_rb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    pub_path = hws / "AES" / "evidence" / "r15" / "remote" / "publication.json"
    pub_path.write_text(json.dumps({
        "status": "HOLD_NO_RELEASE", "claimed_published": False,
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    commit(hws / "AES", "selftest: explicit HOLD_NO_RELEASE readback")
    hold_report = raw / "selftest-hold-no-release.json"
    hold_run = run([
        sys.executable, "-B", str(verify),
        "--workspace", str(hws), "--mode", "post",
        "--install-root", str(hws / "home" / ".codex" / "plugins" / "cache"),
        "--oracle", str(oracle), "--exact-set", str(exact),
        "--report", str(hold_report),
    ])
    hold_data = json.loads(hold_report.read_text(encoding="utf-8")) if hold_report.is_file() else {}
    hold_cases = {c.get("case_id"): c for c in hold_data.get("cases", [])}
    r14_status = (hold_cases.get("R-14") or {}).get("observed", {}).get("conditional_status")
    r15_status = (hold_cases.get("R-15") or {}).get("observed", {}).get("conditional_status")
    hold_item = {
        "id": "hold_no_release_positive",
        "returncode": hold_run["returncode"],
        "expected_returncode": 0,
        "verdict": hold_data.get("verdict"),
        "summary": hold_data.get("summary"),
        "r14_conditional_status": r14_status,
        "r15_conditional_status": r15_status,
        "report": str(hold_report),
        "ok": (hold_run["returncode"] == 0
               and hold_data.get("verdict") == "PASS"
               and r14_status == "HOLD_NO_RELEASE"
               and r15_status == "HOLD_NO_RELEASE"),
    }
    if not hold_item["ok"]:
        all_ok = False
    summary["hold_no_release"] = hold_item
    summary["all_ok"] = all_ok
    summary["positive_ok"] = positive["returncode"] == 0
    summary["preflight_ok"] = pf["returncode"] == 0
    summary["mutants_ok"] = all(m["ok"] for m in summary["mutants"])
    (raw / "selftest-mutants.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
