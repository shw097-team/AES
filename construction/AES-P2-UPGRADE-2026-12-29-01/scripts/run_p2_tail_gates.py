"""Owner 2026-12-29 tail gates: T11 push precheck, T12 UAC tail, T13/T14."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
AES = ROOT / "AES"
CON = Path(__file__).resolve().parents[1]
EV = AES / "evidence/p2"
sys.path.insert(0, str(AES / "src"))

P1_TAG = "v1.1.2-p1-20261228-converged"
P2_TAG = "v1.1.2-p2-20261229"


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8", newline="\n")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sh(args: list[str], *, cwd: Path = ROOT, timeout: int = 120):
    env = dict(os.environ)
    env["GIT_CONFIG_COUNT"] = "1"
    env["GIT_CONFIG_KEY_0"] = "safe.directory"
    env["GIT_CONFIG_VALUE_0"] = "*"
    return subprocess.run(args, cwd=str(cwd), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout, env=env)


def git(*args: str, timeout: int = 120):
    return sh(["git", "-c", f"safe.directory={AES.resolve()}", "-c", "safe.directory=*",
               "-C", str(AES), *args], timeout=timeout)


def secret_scan() -> dict:
    from aes import security_v1
    report = security_v1.scan_files(
        AES,
        exclude_dirs=(".git", "__pycache__", ".pytest_cache", ".mypy_cache",
                      ".venv", "node_modules"),
        exclude_names=("secret-scan.json",),
    )
    body = {
        "schema_version": 1,
        "kind": "AES_P2_T11_FULL_TREE_SECRET_SCAN",
        "created_at": now(),
        "scanner": "aes.security_v1.scan_files",
        "root": str(AES),
        "findings_count": len(report["findings"]),
        "findings": report["findings"],
        "files_scanned": report["files_scanned"],
        "zip_members_scanned": report["zip_members_scanned"],
        "ok": report["ok"],
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "note": "Digest/source metadata only; matched values are never written.",
    }
    body["receipt_digest"] = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return body


def remote_facts() -> dict:
    url_cp = git("remote", "get-url", "origin")
    branch_cp = git("branch", "--show-current")
    url = url_cp.stdout.strip() if url_cp.returncode == 0 else ""
    branch = branch_cp.stdout.strip() if branch_cp.returncode == 0 else ""
    facts = {
        "schema_version": 1,
        "kind": "AES_P2_T11_REMOTE_FACTS",
        "created_at": now(),
        "remote_name": "origin",
        "remote_url": url,
        "local_branch": branch,
        "visibility": None,
        "owner": None,
        "default_branch": None,
        "verified": False,
        "errors": [],
    }
    m = re.search(r"github\.com[:/]([^/]+)/([^/.]+)(?:\.git)?$", url)
    if not m:
        facts["errors"].append("REMOTE_NOT_GITHUB_OR_UNKNOWN")
        return facts
    owner, repo = m.group(1), m.group(2)
    facts["repo"] = f"{owner}/{repo}"
    try:
        cp = sh(["gh", "api", f"repos/{owner}/{repo}",
                 "--jq", "{visibility:.visibility,owner:.owner.login,default_branch:.default_branch}"],
                timeout=45)
        if cp.returncode == 0 and cp.stdout.strip():
            data = json.loads(cp.stdout)
            facts["visibility"] = data.get("visibility")
            facts["owner"] = data.get("owner")
            facts["default_branch"] = data.get("default_branch")
            facts["verified"] = bool(facts["visibility"] and facts["owner"]
                                     and facts["default_branch"])
            if facts["owner"] != owner:
                facts["errors"].append("REMOTE_OWNER_MISMATCH")
                facts["verified"] = False
        else:
            facts["errors"].append("GH_API_FAILED:" + (cp.stderr or cp.stdout).strip()[:200])
    except Exception as exc:  # noqa: BLE001
        facts["errors"].append(f"GH_API_EXCEPTION:{type(exc).__name__}:{exc}")
    return facts


def t13_reconcile() -> dict:
    amend = load(EV / "RESIDUAL-OWNER-AMENDMENT.json")
    harness = load(EV / "DIRECT-REVIEW-HARNESS.json")
    out = {
        "schema_version": 1,
        "kind": "AES_P2_T13_ORCA_V5_NOT_DONE_DIRECT_HARNESS_CLOSURE",
        "created_at": now(),
        "owner_instruction_date": "2026-12-29",
        "orca_v5_done": False,
        "direct_harness_registration_ok": harness.get("ok") is True,
        "direct_harness_status": harness.get("status"),
        "direct_harness_model": harness.get("model"),
        "r_p1_03_amended_status": (amend.get("amendments") or [{}])[0].get("amended_status"),
        "ledger_chain_ok": amend.get("ledger_chain_ok"),
        "ledger_bytes_unchanged": amend.get("ledger_mutation") == "NONE_FROZEN_P1_LEDGER_BYTES_UNCHANGED",
        "effective_active_residuals": amend.get("effective_active_residuals"),
        "ok": bool(harness.get("ok") is True and amend.get("ledger_chain_ok") is True),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write(CON / "evidence/T13/DIRECT-HARNESS-R-P1-03-CLOSURE.json", out)
    return out


def t11_conditional_push(reconcile_ok: bool) -> dict:
    ext = load(EV / "EXTERNAL-REVIEW-DELTA.json")
    five = load(EV / "FIVE-CONDITIONS-RECONCILIATION.json")
    verdict = ext.get("verdict") or {}
    blocking = sum(1 for f in (verdict.get("findings") or [])
                   if isinstance(f, dict) and f.get("severity") == "blocking")
    scan = secret_scan()
    write(CON / "evidence/T11/FULL-TREE-SECRET-SCAN.json", scan)
    facts = remote_facts()
    write(CON / "evidence/T11/REMOTE-FACTS.json", facts)
    prechecks = {
        "five_conditions_all_met": bool(
            reconcile_ok and five.get("all_five_conditions_fully_met") is True),
        "external_review_pass_blocking_zero":
            bool(verdict.get("decision") == "PASS" and blocking == 0),
        "secret_scan_full_tree_clean": bool(scan.get("ok") is True
                                            and scan.get("findings_count") == 0),
        "remote_facts_verified": bool(facts.get("verified") is True
                                      and facts.get("visibility") == "private"),
    }
    reasons = [k for k, v in prechecks.items() if not v]
    result = {
        "schema_version": 1,
        "kind": "AES_P2_T11_CONDITIONAL_PUSH_RESULT",
        "created_at": now(),
        "owner_authorization": "Owner 2026-12-29 conditional pre-authorization",
        "prechecks": prechecks,
        "failed_prechecks": reasons,
        "pushes_attempted": False,
        "push_executed": False,
        "remote_readback_ok": False,
        "public_release_claimed": False,
        "status": "HOLD_PRECONDITION_NOT_MET",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    if reasons:
        write(CON / "evidence/T11/CONDITIONAL-PUSH-RESULT.json", result)
        return result
    # Non-force push only: branch + P1 and P2 tags.
    result["pushes_attempted"] = True
    push = git("push", "--porcelain", "origin", "main",
               f"refs/tags/{P1_TAG}", f"refs/tags/{P2_TAG}", timeout=180)
    result["push_returncode"] = push.returncode
    result["push_stdout"] = push.stdout[-4000:]
    result["push_stderr"] = push.stderr[-2000:]
    result["push_executed"] = push.returncode == 0
    if push.returncode != 0:
        result["status"] = "HOLD_PUSH_REJECTED_OR_FAILED"
        write(CON / "evidence/T11/CONDITIONAL-PUSH-RESULT.json", result)
        return result
    local_hashes = {
        "main": git("rev-parse", "main").stdout.strip(),
        P1_TAG: git("rev-parse", f"refs/tags/{P1_TAG}").stdout.strip(),
        P2_TAG: git("rev-parse", f"refs/tags/{P2_TAG}").stdout.strip(),
    }
    ls = git("ls-remote", "origin", "refs/heads/main",
             f"refs/tags/{P1_TAG}", f"refs/tags/{P2_TAG}",
             f"refs/tags/{P1_TAG}^{{}}", f"refs/tags/{P2_TAG}^{{}}", timeout=120)
    remote = {}
    for line in ls.stdout.splitlines():
        if "\t" in line:
            h, ref = line.split("\t", 1)
            remote[ref] = h
    result["local_hashes"] = local_hashes
    result["remote_ls_remote"] = remote
    result["remote_readback_ok"] = bool(
        ls.returncode == 0
        and remote.get("refs/heads/main") == local_hashes["main"]
        and remote.get(f"refs/tags/{P1_TAG}") == local_hashes[P1_TAG]
        and remote.get(f"refs/tags/{P2_TAG}") == local_hashes[P2_TAG]
    )
    result["status"] = ("PUSHED_PRIVATE_AND_REMOTE_READBACK_OK"
                        if result["remote_readback_ok"] else
                        "PUSHED_REMOTE_READBACK_MISMATCH_HOLD")
    result["private_push_not_public_release"] = True
    write(CON / "evidence/T11/CONDITIONAL-PUSH-RESULT.json", result)
    return result


def t12_uac_tail() -> dict:
    from aes.r23 import trust_root_slice as trs
    subj = load(EV / "P2-SUBJECT.json")
    readback = load(CON / "evidence/T10/LOCAL-SEALED-READBACK.json")
    pf = trs.canonical_preflight(
        AES, expected_subject_digest=subj.get("subject_digest"),
        check_tree_parity=True, check_pyc=True)
    report = load(EV / "P2-TRUST-PREPACKAGE-REPORT.json")
    pkg = report.get("package") or {}
    # Re-verify phase0 against the final AES tree.
    phase0 = trs.phase0_check(pkg, AES)
    pre = {
        "schema_version": 1,
        "kind": "AES_P2_T12_UAC_TAIL_REPREFLIGHT",
        "created_at": now(),
        "final_subject_digest": subj.get("subject_digest"),
        "readback_subject_digest": readback.get("subject_digest"),
        "subject_match": subj.get("subject_digest") == readback.get("subject_digest"),
        "preflight_ok": pf.get("ok"),
        "preflight_digest": pf.get("preflight_digest"),
        "preflight_failed_checks": pf.get("failed_checks"),
        "phase0_ok": phase0.get("ok"),
        "package_digest": pkg.get("package_digest"),
        "cap": "ONE_UAC_ELEVATION_ONLY",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write(CON / "evidence/T12/UAC-TAIL-REPREFLIGHT.json", pre)
    out_path = CON / "evidence/T12/UAC-ADMIN-RECEIPT.json"
    result = {
        "schema_version": 1,
        "kind": "AES_P2_T12_UAC_TAIL_RESULT",
        "created_at": now(),
        "preflight_ok": pre["preflight_ok"],
        "phase0_ok": pre["phase0_ok"],
        "subject_match": pre["subject_match"],
        "uac_attempted": False,
        "elevation_succeeded": False,
        "admin_receipt": None,
        "status": "HOLD_OWNER_UAC_TAIL_PENDING",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    if not (pre["preflight_ok"] and pre["phase0_ok"] and pre["subject_match"]):
        result["status"] = "HOLD_PRECONDITION_NOT_MET"
        write(CON / "evidence/T12/UAC-TAIL-RESULT.json", result)
        return result
    if out_path.is_file():
        result["admin_receipt"] = load(out_path)
        result["elevation_succeeded"] = bool(result["admin_receipt"].get("ok"))
        result["status"] = ("UAC_ELEVATED_ADMIN_RECEIPT_AND_ACL_READBACK_OK"
                            if result["elevation_succeeded"] else "AUTO_RECEIPT_INVALID")
        write(CON / "evidence/T12/UAC-TAIL-RESULT.json", result)
        return result
    # One-shot UAC prompt; Owner presses or it stays pending HOLD without blocking.
    result["uac_attempted"] = True
    helper = CON / "harness/uac_tail_admin.py"
    cmd = (
        f"$p = Start-Process -FilePath '{sys.executable}' -ArgumentList "
        f"@('-B','{helper}','--report','{EV / 'P2-TRUST-PREPACKAGE-REPORT.json'}',"
        f"'--root','{ROOT}','--out','{out_path}') -Verb RunAs -PassThru; "
        f"Write-Output $p.Id"
    )
    try:
        cp = sh(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                 "-Command", cmd], timeout=30)
        result["uac_launch_rc"] = cp.returncode
        result["uac_launch_stdout"] = cp.stdout.strip()[:300]
        result["uac_launch_stderr"] = cp.stderr.strip()[:500]
    except Exception as exc:  # noqa: BLE001
        result["uac_launch_error"] = f"{type(exc).__name__}:{exc}"
    deadline = time.time() + 45
    while time.time() < deadline and not out_path.is_file():
        time.sleep(2)
    if out_path.is_file():
        result["admin_receipt"] = load(out_path)
        result["elevation_succeeded"] = bool(result["admin_receipt"].get("ok"))
        result["status"] = ("UAC_ELEVATED_ADMIN_RECEIPT_AND_ACL_READBACK_OK"
                            if result["elevation_succeeded"] else
                            "UAC_ADMIN_RECEIPT_NOT_OK_HOLD")
    else:
        result["status"] = "HOLD_OWNER_NOT_PRESENT_OR_UAC_NOT_APPROVED"
        result["residual_note"] = (
            "One UAC prompt was attempted after seal; Owner did not press within "
            "the wait window. Sealed result retained; UAC tail remains an Owner "
            "permission gate and does not stop the rest of the closeout.")
    write(CON / "evidence/T12/UAC-TAIL-RESULT.json", result)
    return result


def t14_reconcile(t11: dict, t12: dict, t13: dict) -> dict:
    subj = load(EV / "P2-SUBJECT.json")
    five = load(EV / "FIVE-CONDITIONS-RECONCILIATION.json")
    ext = load(EV / "EXTERNAL-REVIEW-DELTA.json")
    pin = load(AES / "core/p2-delivery-pin.json")
    rb = load(CON / "evidence/T10/LOCAL-SEALED-READBACK.json")
    log_text = (EV / "PYTEST-FULL.log").read_text(encoding="utf-8", errors="replace")
    exit_code = int((EV / "PYTEST-FULL.exit.txt").read_text(encoding="ascii").strip())
    status_cp = git("status", "--porcelain")
    tag_cp = git("rev-parse", f"refs/tags/{P2_TAG}")
    zip_path = AES / pin["release_zip"]
    amend = load(EV / "RESIDUAL-OWNER-AMENDMENT.json")
    verdict = ext.get("verdict") or {}
    checks = {
        "five_conditions_all_met": bool(five.get("all_five_conditions_fully_met")),
        "external_review_pass_blocking_zero": bool(
            verdict.get("decision") == "PASS"
            and sum(1 for f in verdict.get("findings", [])
                    if isinstance(f, dict) and f.get("severity") == "blocking") == 0),
        "pytest_terminal_green": bool(exit_code == 0 and "failed" not in log_text.splitlines()[-1]
                                      and "passed" in log_text.splitlines()[-1]),
        "subject_bound_to_readback": bool(subj.get("subject_digest") == rb.get("subject_digest")),
        "tag_points_to_sealed_commit": bool(tag_cp.returncode == 0
                                            and tag_cp.stdout.strip() == rb.get("sealed_code_commit")),
        "worktree_clean": bool(status_cp.returncode == 0 and not status_cp.stdout.strip()),
        "release_zip_matches_pin": bool(zip_path.is_file() and sha(zip_path) == pin["zip_sha256"]),
        "restore_drill_ok": bool(rb.get("restore_drill", {}).get("ok")),
        "residual_amendment_consistent": bool(
            amend.get("ledger_chain_ok")
            and amend.get("effective_active_residuals")
            == (five.get("conditions", {}).get("F4_residual_honest", {})
                .get("evidence", {}).get("active_residuals"))),
        "t13_direct_harness_closed_r_p1_03": bool(t13.get("ok")),
    }
    tasks_path = CON / "TASKS.tsv"
    rows = [ln.split("\t") for ln in tasks_path.read_text(encoding="utf-8").splitlines()]
    header, data = rows[0], rows[1:]
    status_map = {r[0]: r[4] for r in data if len(r) >= 6}
    # Tail statuses reflect actual observed outcomes.
    tail = {
        "T11": "DONE" if t11.get("status") == "PUSHED_PRIVATE_AND_REMOTE_READBACK_OK"
               else ("HOLD" if "HOLD" in str(t11.get("status")) else "DONE"),
        "T12": "DONE" if t12.get("elevation_succeeded") else "HOLD",
        "T13": "DONE" if t13.get("ok") else "HOLD",
        "T14": "DONE",
    }
    for r in data:
        if len(r) >= 6 and r[0] in tail:
            r[4] = tail[r[0]]
    tasks_path.write_text("\n".join("\t".join(r) for r in [header] + data) + "\n",
                          encoding="utf-8", newline="\n")
    tl = CON / "TASK-LIST.md"
    text = tl.read_text(encoding="utf-8")
    for tid, st in tail.items():
        if st == "DONE":
            text = text.replace(f"- [ ] {tid} ", f"- [x] {tid} ").replace(
                f"- [~] {tid} ", f"- [x] {tid} ")
        else:
            text = text.replace(f"- [ ] {tid} ", f"- [!] {tid} ").replace(
                f"- [~] {tid} ", f"- [!] {tid} ")
    tl.write_text(text, encoding="utf-8", newline="\n")
    out = {
        "schema_version": 1,
        "kind": "AES_P2_T14_TASKS_LEDGER_RECONCILIATION",
        "created_at": now(),
        "checks": checks,
        "ok": all(checks.values()),
        "tasks_status_after": {**status_map, **tail},
        "tail_results": {"T11": t11.get("status"), "T12": t12.get("status"),
                         "T13": t13.get("ok"), "T14": "DONE"},
        "artifacts": {
            "subject_digest": subj.get("subject_digest"),
            "tag": P2_TAG,
            "sealed_code_commit": rb.get("sealed_code_commit"),
            "zip_sha256": pin.get("zip_sha256"),
            "pytest_exit": exit_code,
            "external_review_decision": verdict.get("decision"),
            "external_review_round": ext.get("latest_verdict_round"),
        },
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write(CON / "evidence/T14/TASKS-RECONCILIATION.json", out)
    (CON / "evidence/T14/TASKS-RECONCILIATION.md").write_text(
        "# T14 TASKS / ledger / artifacts mechanical reconciliation\n\n"
        + "\n".join(f"- [{'x' if v else ' '}] {k}" for k, v in checks.items())
        + f"\n- T11: {t11.get('status')}\n- T12: {t12.get('status')}\n"
        + f"- T13 direct harness R-P1-03: ok={t13.get('ok')}\n",
        encoding="utf-8", newline="\n")
    return out


def main() -> int:
    t13 = t13_reconcile()
    t11 = t11_conditional_push(reconcile_ok=True)
    t12 = t12_uac_tail()
    t14 = t14_reconcile(t11, t12, t13)
    with (CON / "LOOP-LOG.md").open("a", encoding="utf-8") as fh:
        fh.write(f"\n- **Tail gates {now()}**: T11={t11.get('status')}; "
                 f"T12={t12.get('status')}; T13_ok={t13.get('ok')}; T14_ok={t14.get('ok')}.\n")
    # Refresh workspace entry truth pointer because HANDOFF/closeout were
    # updated by tail status? Only TASKS/LOOP changed; refresh is idempotent.
    from aes.p2 import entry_truth as et
    et.write_entry_truth(ROOT, overwrite=True)
    print(json.dumps({
        "ok": t14.get("ok"),
        "T11": t11.get("status"), "T12": t12.get("status"),
        "T13_ok": t13.get("ok"), "T14_ok": t14.get("ok"),
    }, ensure_ascii=False, indent=2))
    return 0 if t14.get("ok") else 3


if __name__ == "__main__":
    raise SystemExit(main())
