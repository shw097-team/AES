#!/usr/bin/env python3
"""C10 verifier: exact-set 64 cases + same-subject delivery checks."""
from __future__ import annotations
import sys
sys.dont_write_bytecode = True
import argparse, hashlib, json, os, subprocess, time
from pathlib import Path

PRODUCT = Path(__file__).resolve().parents[1]
DELIVERY = Path(__file__).resolve().parent
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def tree_digest(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts:
            h.update(p.relative_to(root).as_posix().encode())
            h.update(b"\0")
            h.update(p.read_bytes())
            h.update(b"\0")
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--formal-root", required=True)
    ap.add_argument("--artifact-dir", required=True)
    ap.add_argument("--artifact-rel-dir", required=True)
    a = ap.parse_args()
    art = Path(a.artifact_dir).resolve()
    raw = art / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    formal = Path(a.formal_root).resolve()
    w = PRODUCT.parent.parent
    ambp = w / "CKRS_AMBP"
    exact_out = art / "e"
    checks = []

    def ok(name, cond, detail=""):
        checks.append({"name": name, "ok": bool(cond), "detail": str(detail)})
        if not cond:
            raise RuntimeError(f"C10_CHECK_FAILED:{name}:{detail}")

    env = dict(ENV)
    proc = subprocess.run(
        [sys.executable, str(DELIVERY / "ckrs_exact_set.py"),
         "--out", str(exact_out), "--ambp-root", str(ambp)],
        cwd=str(PRODUCT), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=180, check=False)
    (raw / "exact-set.stdout.txt").write_text(proc.stdout or "", encoding="utf-8")
    (raw / "exact-set.stderr.txt").write_text(proc.stderr or "", encoding="utf-8")
    (raw / "exact-set.exit.txt").write_text(f"{proc.returncode}\n", encoding="utf-8")
    receipt_path = exact_out / "exact-set-receipt.json"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8")) if receipt_path.is_file() else {}
    expected_ids = json.loads((PRODUCT / "cases" / "expected-case-ids.json").read_text(encoding="utf-8"))
    cases = receipt.get("cases") or []
    ids = [c.get("case_id") for c in cases]
    ok("exact_set_cli_exit", proc.returncode == 0, f"exit={proc.returncode}")
    ok("exact_set_equal_64",
       receipt.get("verdict") == "PASS" and receipt.get("exact_set_equal") is True
       and len(cases) == 64 and set(ids) == set(expected_ids) and len(ids) == len(set(ids)),
       f"verdict={receipt.get('verdict')} count={len(cases)}")
    ok("no_skip_echo",
       receipt.get("skipped_count") == 0 and receipt.get("echo_only_count") == 0
       and all(not c.get("skipped") and not c.get("echo_only") for c in cases)
       and receipt.get("validation_errors") == [],
       f"skip={receipt.get('skipped_count')} echo={receipt.get('echo_only_count')}")
    required_meta = ("expected", "observed", "subject_exit", "harness_exit", "host",
                     "version", "subject_digest", "timestamp", "raw_refs")
    ok("per_case_metadata",
       all(all(k in c for k in required_meta) and c.get("raw_refs") for c in cases)
       and all(c.get("verdict") == "PASS" and c.get("harness_exit") == 0 for c in cases),
       "expected/observed/exit/host/version/subject/time/raw")
    subject = tree_digest(PRODUCT)
    ok("same_subject_tree", receipt.get("subject_digest") == subject,
       f"{subject[:16]} vs {str(receipt.get('subject_digest'))[:16]}")
    ok("raw_files_exist",
       all((exact_out / r).is_file() for c in cases for r in c.get("raw_refs", [])),
       "all raw locators exist")
    cur = json.loads((formal / "current.json").read_text(encoding="utf-8"))
    bundle = json.loads((ambp / "bundle" / "bundle.json").read_text(encoding="utf-8"))
    ok("formal_subject_same",
       cur.get("formal") is True and cur.get("scope_state") == "OPEN"
       and cur.get("bundle_digest") == bundle.get("bundle_digest")
       and receipt.get("ambp_subject") == bundle.get("target_ref"),
       "formal root and frozen AMBP subject")
    for name in ("README.md", "coexistence-report.json", "independence-report.json",
                 "dogfood-report.json"):
        ok(f"delivery_{name}", (DELIVERY / name).is_file() and (DELIVERY / name).stat().st_size > 0, name)
    # Historical fresh-review.md is not acceptance evidence. Require a
    # receipt-bound fresh reviewer for the actual frozen product subject.
    review_path = os.environ.get("CKRS_REVIEW_RECEIPT")
    if review_path:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "ckrs_exact_set_review", DELIVERY / "ckrs_exact_set.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        rerrs, _rev = mod._validate_review_receipt(review_path, subject)
        ok("fresh_review_receipt_bound", not rerrs, str(rerrs))
    else:
        ok("fresh_review_receipt_bound", False,
           "C10_HOLD_REVIEW_RECEIPT_MISSING:CKRS_REVIEW_RECEIPT")
    # immutable final delivery receipt snapshot
    delivery_receipt = {
        "schema_version": 1, "kind": "CKRSFinalDeliveryReceipt",
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "submission_class": "TEST_ENV_ONLY_PRIVATE_CANDIDATE",
        "product_tree_digest": subject,
        "product_plugin_version": json.loads(
            (PRODUCT / "plugin-dist/ckrs/plugin.json").read_text(encoding="utf-8"))["version"],
        "exact_set": {
            "verdict": receipt.get("verdict"), "required": 64,
            "executed": len(cases), "skipped": 0, "echo_only": 0,
            "subject_digest": receipt.get("subject_digest"),
            "ambp_subject": receipt.get("ambp_subject"),
        },
        "checks": checks,
        "c10_gate": {
            "construction_scope": "C01-C09",
            "verification_task": "C10",
            "missing_review_receipt_status": "C10_HOLD_REVIEW_RECEIPT_MISSING",
            "reviewer_context": "fresh_subagent",
            "reviewer_independence": "reviewer_id != author_id; behavior-set/review-data/transcript/host-rollout bound",
            "exact_set_generation": "local_by_product_verifier_not_owner_handcrafted",
            "live_scope_receipts": "capability_scoped_only_not_all_c10_prerequisites",
            "owner_role": "sole final authority; Owner does not hand-sign",
        },
        "scope_limited_cases": [
            c.get("case_id") for c in cases
            if isinstance(c.get("observed"), dict)
            and c["observed"].get("scope_status")
            == "EXPLICIT_CAPABILITY_SCOPE_LIMITED"
        ],
        "capability_claims_excluded": (
            "live-scope receipts absent: no live capability or G05-G08 PASS is claimed"
        ),
        "formal_release": "NOT_AUTHORIZED",
        "private_candidate": "VERIFIED_LOCAL",
    }
    (art / "final-delivery-receipt.json").write_text(
        json.dumps(delivery_receipt, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (art / "verification-summary.json").write_text(
        json.dumps({"schema_version": 1, "kind": "C10VerificationSummary",
                    "checks": checks}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    artifacts = {}
    for pth in sorted(art.rglob("*")):
        if pth.is_file() and "__pycache__" not in pth.parts and "tmp" not in pth.parts:
            artifacts[pth.relative_to(formal).as_posix()] = sha(pth)
    print(json.dumps({
        "ok": True, "task": "C10",
        "evidence": [
            {"kind": "exact-set-64",
             "raw": f"{a.artifact_rel_dir}/raw/exact-set.stdout.txt"},
            {"kind": "exact-set-receipt",
             "raw": f"{a.artifact_rel_dir}/e/exact-set-receipt.json"},
            {"kind": "final-delivery-receipt",
             "raw": f"{a.artifact_rel_dir}/final-delivery-receipt.json"},
            {"kind": "verification-summary",
             "raw": f"{a.artifact_rel_dir}/verification-summary.json"},
        ],
        "artifacts": artifacts, "checks_passed": len(checks),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
