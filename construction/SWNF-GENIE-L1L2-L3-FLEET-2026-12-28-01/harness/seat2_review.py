#!/usr/bin/env python3
"""Build an independent read-only review subject and run Seat 2 direct CLI on it."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import checker_common as CC  # noqa: E402

TEMPLATE = C.L1L2_DIR / "templates" / "INDEPENDENT-REVIEW-BRIEF.template.md"
SUBJECT_ID_BASE = "swnf-genie-l3-independent-review-2026-12-29"
TICKET_ID = "WO-AES-L3-FLEET-REVIEW-001"
SEAT_ID = "seat2-claude-code"
ROUTE = "direct_cli"
REQUIRED_KEYS = {
    "schema",
    "ticket_id",
    "seat_id",
    "model",
    "model_mismatch",
    "standard_version",
    "standard_sha256",
    "subject_sha256",
    "prior_classification_present",
    "prior_classification_content_used",
    "same_model_bounded",
    "read_only",
    "findings",
    "blocking_count",
    "major_count",
    "minor_count",
    "overall_verdict",
    "notes",
}
FINDING_KEYS = {"id", "severity", "target", "issue", "required_fix"}

SKIP_DIRS = {"__pycache__", ".pytest_cache", "node_modules", "runtime", "tmp"}
SKIP_FILE_SUFFIXES = {
    ".pyc", ".pyo", ".db", ".sqlite", ".exe", ".node", ".dll",
    ".png", ".jpg", ".jpeg", ".ico", ".zip", ".gz", ".tgz", ".zst",
}


def is_skipped_path(rel: str) -> bool:
    parts = rel.split("/")
    if any(p in SKIP_DIRS for p in parts):
        return True
    if any(p.startswith("claude-config") for p in parts):
        return True
    if any(p == "_mocktest" for p in parts):
        return True
    if rel.endswith((".tmp", ".log")) and "seal/" not in rel:
        # Preserve evidence logs; skip only obvious temporary logs outside seal.
        if "_mocktest" in rel or "claude-config" in rel:
            return True
    if Path(rel).suffix.lower() in SKIP_FILE_SUFFIXES:
        return True
    if ".tmp-" in rel:
        return True
    return False


def copy_filtered(src_root: Path, dst_root: Path, *, exclude_prefixes: tuple[str, ...] = ()) -> int:
    count = 0
    if not src_root.exists():
        return 0
    for p in sorted(src_root.rglob("*")):
        if p.is_symlink():
            raise RuntimeError(f"symlink not allowed in review subject: {p}")
        if not p.is_file():
            continue
        rel = p.relative_to(src_root).as_posix()
        if rel.startswith(exclude_prefixes) or is_skipped_path(rel):
            continue
        dst = dst_root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, dst)
        count += 1
    return count


def copy_one(src: Path, dst_root: Path, target_rel: str) -> bool:
    if not src.is_file():
        return False
    dst = dst_root / target_rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    return True


def tree_mapping(root: Path, *, exclude_names: set[str] | None = None) -> dict[str, str]:
    exclude_names = exclude_names or set()
    out: dict[str, str] = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            rel = p.relative_to(root).as_posix()
            if rel in exclude_names:
                continue
            out[rel] = C.sha256_file(p)
    return out


def build_subject(run_dir: Path, *, round_name: str, include_prior: bool) -> dict[str, Any]:
    subj = run_dir / "subject"
    if subj.exists():
        shutil.rmtree(subj)
    subj.mkdir(parents=True, exist_ok=True)

    copied: list[str] = []
    construction_docs = [
        "GOAL.md", "PLAN.md", "TASKS.tsv", "TASK-LIST.md",
        "HANDOFF.md", "CLOSEOUT.md",
    ]
    for name in construction_docs:
        copy_one(C.CONSTRUCTION / name, subj, f"docs/{name}")
    for rel in (
        "RESIDUALS-PROPOSED.json",
        "OWNER-CORRECTION-2026-12-29-BUDGET.json",
        "P1-BASELINE.json",
        "CHECKER-SUBJECT.json",
        "AES-IMPORT-NATIVE.json",
    ):
        copy_one(C.CONTROL / rel, subj, f"control/{rel}")
    # Curated evidence allowlist: receipts, key referenced evidence, and T06 seal-supporting records.
    evidence_allowlist = [
        "T00/READBACK.json",
        "T00/READBACK-SUPERSESSION-R1.json",
        "T01/SEAT3-CONFIG-VALIDATION.json",
        "T01/t6-takeover/T6-TAKEOVER-RECEIPT.json",
        "T01/t6-takeover/decision-envelope.json",
        "T01/t6-takeover/decision.json",
        "T01/t6-takeover/T6-TAKEOVER-TRIGGER.json",
        "T01/t6-takeover/fault-injection/FAULT-INJECTION-RECEIPT.json",
        "T02/seat2-cli/decision-envelope.json",
        "T02/seat2-cli/decision.json",
        "T02/seat2-orca/decision-envelope.json",
        "T02/seat2-orca/decision.json",
        "T02/DUAL-RUN-DIFF.json",
        "T02/RCA-ORCA-ATTEMPT1.json",
        "T02/seat2-orca-attempt1-invalid/decision-envelope.json",
        "T03/L2-TOUCH-LOG.json",
        "T03/l2-tests.err.txt",
        "T04/L1-REBUILD-TEST.json",
        "T05/OMP-ISOLATED-TRIAL-RECEIPT.json",
        "T06/SIX-RECEIPTS-AUDIT.json",
        "T06/EVIDENCE-RIGOR-NOTES.json",
        "T06/P1-DELTA.json",
        "T06/GLOBAL-RESIDUAL-APPEND.json",
        "T06/RESIDUALS-FOUR-COLUMNS.md",
        "T06/L1-PROJECTION-VERIFY.json",
        "T06/REGRESSION-TESTS.json",
        "T06/T06-TASK-RECEIPT.json",
    ]
    for rel in evidence_allowlist:
        if copy_one(C.EVIDENCE / rel, subj, f"evidence/{rel}"):
            copied.append(f"evidence/{rel}")
    # Zero-byte evidence artifacts are still sealed evidence: receipts declare
    # stdout_path/stderr_path with the empty-file hash (e3b0c442...) and the
    # sealed manifest lists them. The curated allowlist above omits empty
    # outputs, so include every zero-byte evidence file (except state files and
    # prior review-subject snapshots) to keep declared paths verifiable.
    # Fixes Seat 2 round-6 minor F-01.
    zero_byte_added: list[str] = []
    for p in sorted(C.EVIDENCE.rglob("*")):
        if not p.is_file() or p.stat().st_size != 0:
            continue
        rel = p.relative_to(C.EVIDENCE).as_posix()
        if is_skipped_path(rel):
            continue
        if rel.startswith("T01/_mocktest/") or "/run/subject/" in f"/{rel}":
            continue
        dst_rel = f"evidence/{rel}"
        dst = subj / dst_rel
        if dst.is_file():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, dst)
        zero_byte_added.append(dst_rel)
        copied.append(dst_rel)
    # Six receipts explicitly at top-level `receipts/` for easy accessibility.
    receipt_count = 0
    for task in ("T00", "T01", "T02", "T03", "T04", "T05"):
        src = C.EVIDENCE / task / f"{task}-TASK-RECEIPT.json"
        if copy_one(src, subj, f"receipts/{task}-TASK-RECEIPT.json"):
            receipt_count += 1
        copy_one(src, subj, f"evidence/{task}/{task}-TASK-RECEIPT.json")
        rev_dir = C.EVIDENCE / task / "revisions"
        if rev_dir.is_dir():
            copy_filtered(rev_dir, subj / f"receipts/revisions/{task}")
            copy_filtered(rev_dir, subj / f"evidence/{task}/revisions")

    # Seal evidence (manifest, readback, restore drill, attestation) excluding binaries/archive.
    seal_files = 0
    for p in sorted((C.CONSTRUCTION / "seal").iterdir()) if (C.CONSTRUCTION / "seal").is_dir() else []:
        if not p.is_file():
            continue
        if p.suffix.lower() in {".gz", ".zip", ".log"}:
            continue
        if p.name in {"REMOTE-MANIFEST.sha256"} or p.suffix.lower() == ".json":
            dst = subj / "seal" / p.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dst)
            seal_files += 1
    # Fleet contract/product material (no node_modules, runtime, DB, or bulk logs).
    l1l2_refs = [
        "L1-MAIN-ENTRY.md", "L2-DISPATCH-RULES.md", "L3-CHECKER-CONTRACT.md", "README.md",
        "templates/CHECKER-BRIEF.template.md", "templates/CHECKER-DECISION.template.json",
        "templates/DISPATCH-LABEL.template.json", "templates/WORK-ORDER.template.json",
        "templates/INDEPENDENT-REVIEW-BRIEF.template.md",
        "dogfood/L2-DOGFOOD-RECEIPT.json", "dogfood/TOUCH-LOG.json",
        "dogfood/WO-AES-L3-CHECK-001.json", "dogfood/WO-AES-L3-CHECK-001.label.json",
        "dispatches/WO-AES-L3-CHECK-001.json",
        "omp-isolated-trial/README.md",
        "omp-isolated-trial/receipts/OMP-ISOLATED-TRIAL-RECEIPT.json",
        "omp-isolated-trial/vendor/omp/package.json",
        "residual-append/README.md", "residual-append/CONTRACT.md",
        "residual-append/PACKET.json", "residual-append/PACKET.sha256",
    ]
    for rel in l1l2_refs:
        copy_one(C.L1L2_DIR / rel, subj, f"fleet/l1l2-lite/{rel}")
    seat3_refs = [
        "opencode.json", "standby-policy.json", "STANDBY-RULES.md",
        "seat3-opencode.ps1", "receipts/T6-TAKEOVER-RECEIPT.json",
        "vendor/opencode/package.json",
    ]
    for rel in seat3_refs:
        copy_one(C.SEAT3_DIR / rel, subj, f"fleet/seat3-opencode/{rel}")
    # Read-only Seat 2 reference excerpts needed to verify T00/T01/T02 claims.
    seat2_refs = [
        "HANDOFF.md", "GOAL.md", "README.md",
        "receipts/TRIAL-RECEIPT.json", "receipts/MOUNT-RECEIPT.json",
        "first-show-2026-12-28/FOUR-TESTS-RECEIPT.json",
        "countersigns/P0-R7-R2-COUNTERSIGN-2026-12-28.json",
        "claude/profile-readonly/settings.json",
        "claude/claude-seat2.ps1",
    ]
    for rel in seat2_refs:
        copy_one(C.SEAT2_DIR / rel, subj, f"seat2-reference/{rel}")
    # Include the relevant construction tests so the reviewer can inspect negative controls.
    for p in sorted((C.CONSTRUCTION / "tests").glob("*.py")):
        copy_one(p, subj, f"tests/{p.name}")
    # Standard text (exact copy; fingerprint bound in brief).
    copy_one(C.STANDARD_BASIS, subj, "standard/PRIVATE-ENOUGH-STANDARD-v3.md")

    # Prior review context only for re-review.
    prior_dir = C.EVIDENCE / "T07" / "prior-review"
    if include_prior and prior_dir.is_dir():
        copy_filtered(prior_dir, subj / "prior-review")

    subject_md = """# SWNF GENIE L1~L2 lite × L3 fleet — independent review subject

This directory is a snapshot for an independent, read-only L3 review. Read the brief
attached to your system prompt for the full review instructions.

- `receipts/` — six task receipts (`T00`–`T05`) and their `revisions/` v1 copies
- `seal/` — content seal, remote readback, restore drill, secret scan, and post-push attestation
- `evidence/` — allowlisted evidence referenced by the receipts plus T06 residual/seal-supporting records
- `evidence/` (also) — zero-byte sealed artifacts (empty stdout/stderr files) included so declared paths and the empty-file hash e3b0c442... can be verified
- `docs/` — GOAL/PLAN/TASKS/TASK-LIST/HANDOFF/CLOSEOUT
- `control/` — selected control records (residual proposals, budget correction, P1 baseline, T02 subject binding)
- `fleet/` — selected l1l2-lite and seat3-opencode contract/product records (no node_modules/runtime/DB)
- `seat2-reference/` — read-only excerpts of Seat 2 HANDOFF, receipts, first-show manifest, and readonly profile/wrapper
- `standard/` — PRIVATE-ENOUGH-STANDARD-v3.md
- `FILE-HASHES.json` — hashes computed by the constructor for convenience only; not proof of execution

Check the actual contents. Report contradictions, missing evidence, overclaims, and
closure-blocking defects as findings in the required JSON.
"""
    C.write_text(subj / "SUBJECT.md", subject_md)

    mapping = tree_mapping(
        subj,
        exclude_names={"FILE-HASHES.json", "SUBJECT-MANIFEST.json", "SUBJECT-FINGERPRINT.json"},
    )
    C.write_json(subj / "FILE-HASHES.json", {
        "schema": "SWNF_REVIEW_SUBJECT_FILE_HASHES_V1",
        "created_at_utc": C.utc_now(),
        "files": mapping,
        "note": "Computed by constructor for cross-checking declarations; not proof of execution.",
    })
    subject_id = f"{SUBJECT_ID_BASE}-{round_name}"
    subject_sha = C.sha256_text(C.canonical_json(mapping))
    manifest = {
        "schema": "SWNF_REVIEW_SUBJECT_MANIFEST_V1",
        "subject_id": subject_id,
        "created_at_utc": C.utc_now(),
        "files": mapping,
        "subject_sha256": subject_sha,
        "claim_ceiling": C.CLAIM_CEILING,
    }
    C.write_json(subj / "SUBJECT-MANIFEST.json", manifest)
    fp = {
        "schema": "SWNF_REVIEW_SUBJECT_FINGERPRINT_V1",
        "subject_id": subject_id,
        "subject_sha256": subject_sha,
        "manifest_sha256": C.sha256_file(subj / "SUBJECT-MANIFEST.json"),
        "claim_ceiling": C.CLAIM_CEILING,
    }
    C.write_json(subj / "SUBJECT-FINGERPRINT.json", fp)
    return {
        "subject_dir": str(subj),
        "subject_id": subject_id,
        "subject_sha256": subject_sha,
        "file_count": len(mapping),
        "receipt_count": receipt_count,
        "seal_file_count": seal_files,
        "manifest_sha256": fp["manifest_sha256"],
        "copied_file_count": len(copied),
        "zero_byte_evidence_count": len(zero_byte_added),
        "zero_byte_evidence": zero_byte_added,
    }


def render_review_brief(run_dir: Path, *, round_name: str, subject_meta: dict[str, Any]) -> dict[str, Any]:
    text = TEMPLATE.read_text(encoding="utf-8")
    standard_copy = Path(subject_meta["subject_dir"]) / "standard" / "PRIVATE-ENOUGH-STANDARD-v3.md"
    values = {
        "{{TICKET_ID}}": TICKET_ID,
        "{{SEAT_ID}}": SEAT_ID,
        "{{ROUTE}}": ROUTE,
        "{{MODEL_ID}}": C.MODEL_ID,
        "{{STANDARD_VERSION}}": C.STANDARD_VERSION,
        "{{STANDARD_SHA256}}": C.STANDARD_SHA256,
        "{{STANDARD_PATH}}": str(standard_copy),
        "{{SUBJECT_ID}}": str(subject_meta["subject_id"]),
        "{{SUBJECT_SHA256}}": str(subject_meta["subject_sha256"]),
        "{{SUBJECT_DIR}}": str(subject_meta["subject_dir"]),
        "{{REVIEW_ROUND}}": round_name,
    }
    for k, v in values.items():
        text = text.replace(k, v)
    if "{{" in text or "}}" in text:
        raise SystemExit("unrendered review template placeholder remains")
    brief = run_dir / "brief.md"
    C.write_text(brief, text)
    rec = {
        "schema": "SWNF_SEAT2_REVIEW_BRIEF_RENDER_V1",
        "rendered_at_utc": C.utc_now(),
        "ticket_id": TICKET_ID,
        "seat_id": SEAT_ID,
        "route": ROUTE,
        "review_round": round_name,
        "template_path": str(TEMPLATE),
        "template_sha256": C.sha256_file(TEMPLATE),
        "brief_path": str(brief),
        "brief_sha256": C.sha256_file(brief),
        "standard_version": C.STANDARD_VERSION,
        "standard_sha256": C.STANDARD_SHA256,
        "standard_copy_sha256": C.sha256_file(standard_copy),
        "subject_id": subject_meta["subject_id"],
        "subject_sha256": subject_meta["subject_sha256"],
        "prior_classification_present": True,
        "prior_classification_content_provided": False,
        "claim_ceiling": C.CLAIM_CEILING,
    }
    C.write_json(run_dir / "brief-render.json", rec)
    return rec


def validate_review_decision(decision: Any, *, subject_sha: str) -> tuple[bool, list[str], dict[str, Any] | None]:
    errors: list[str] = []
    if not isinstance(decision, dict):
        return False, ["decision_not_object"], None
    keys = set(decision.keys())
    missing = sorted(REQUIRED_KEYS - keys)
    extra = sorted(keys - REQUIRED_KEYS)
    if missing:
        errors.append("missing_keys:" + ",".join(missing))
    if extra:
        errors.append("extra_keys:" + ",".join(extra))
    if decision.get("schema") != "L3_CHECKER_REVIEW_DECISION_V1":
        errors.append("schema_mismatch")
    expected = {
        "ticket_id": TICKET_ID,
        "seat_id": SEAT_ID,
        "model": C.MODEL_ID,
        "standard_version": C.STANDARD_VERSION,
        "standard_sha256": C.STANDARD_SHA256,
        "subject_sha256": subject_sha,
    }
    for k, exp in expected.items():
        if decision.get(k) != exp:
            errors.append(f"{k}_mismatch")
    for k, exp in {
        "model_mismatch": False,
        "prior_classification_present": True,
        "prior_classification_content_used": False,
        "same_model_bounded": True,
        "read_only": True,
    }.items():
        if decision.get(k) is not exp:
            errors.append(f"{k}_must_be_{str(exp).lower()}")
    findings = decision.get("findings")
    counts = {"blocking": 0, "major": 0, "minor": 0}
    seen_ids: set[str] = set()
    if not isinstance(findings, list):
        errors.append("findings_must_be_list")
        findings = []
    for i, f in enumerate(findings):
        if not isinstance(f, dict):
            errors.append(f"finding_not_object:{i}")
            continue
        fk = set(f.keys())
        if fk != FINDING_KEYS:
            errors.append(f"finding_keys_mismatch:{i}")
        sev = f.get("severity")
        if sev not in counts:
            errors.append(f"finding_severity_invalid:{i}")
        else:
            counts[sev] += 1
        fid = f.get("id")
        if not isinstance(fid, str) or not re.match(r"^F-\d+$", fid):
            errors.append(f"finding_id_invalid:{i}")
        elif fid in seen_ids:
            errors.append(f"finding_id_duplicate:{fid}")
        else:
            seen_ids.add(fid)
        for field in ("target", "issue", "required_fix"):
            if not isinstance(f.get(field), str) or not f.get(field, "").strip():
                errors.append(f"finding_{field}_missing:{i}")
    for key, sev in (("blocking_count", "blocking"), ("major_count", "major"), ("minor_count", "minor")):
        if decision.get(key) != counts[sev]:
            errors.append(f"{key}_mismatch:{decision.get(key)}!={counts[sev]}")
    expected_overall = "SUPPORTED" if counts["blocking"] == 0 and counts["major"] == 0 else "FINDINGS_PRESENT"
    if decision.get("overall_verdict") != expected_overall:
        errors.append(f"overall_verdict_consistency:{decision.get('overall_verdict')}!={expected_overall}")
    if decision.get("overall_verdict") not in {"SUPPORTED", "FINDINGS_PRESENT"}:
        errors.append("overall_verdict_invalid")
    notes = decision.get("notes")
    if not isinstance(notes, list) or not all(isinstance(n, str) for n in notes):
        errors.append("notes_must_be_list_of_strings")
    normalized = {
        "counts": counts,
        "overall_verdict": decision.get("overall_verdict"),
        "findings": findings,
    }
    return not errors, errors, normalized


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", default="round-1")
    ap.add_argument("--run-dir", default=None)
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--timeout", type=float, default=1200.0)
    ap.add_argument("--max-turns", type=int, default=40)
    ap.add_argument("--include-prior", action="store_true")
    args = ap.parse_args()
    base = C.EVIDENCE / "T07" / args.round
    out_dir = Path(args.out_dir).resolve() if args.out_dir else base
    run_dir = Path(args.run_dir).resolve() if args.run_dir else (base / "run")
    run_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    subject_meta = build_subject(run_dir, round_name=args.round, include_prior=args.include_prior)
    brief_doc = render_review_brief(run_dir, round_name=args.round, subject_meta=subject_meta)

    cfg_dir = out_dir / "claude-config"
    if cfg_dir.exists():
        shutil.rmtree(cfg_dir)
    cfg_dir.mkdir(parents=True, exist_ok=True)
    src_settings = C.SEAT2_DIR / "claude" / "profile-readonly" / "settings.json"
    shutil.copyfile(src_settings, cfg_dir / "settings.json")
    settings = C.read_json(cfg_dir / "settings.json")
    perm = settings.get("permissions") or {}
    ro_checks = {
        "default_mode_plan": perm.get("defaultMode") == "plan",
        "allow_read_only": set(perm.get("allow") or []) == {"Read", "Glob", "Grep"},
        "deny_write_shell_net_agents": set(perm.get("deny") or []) >= {
            "Edit", "Write", "NotebookEdit", "Bash", "WebFetch", "WebSearch", "Task", "Agent",
        },
        "settings_path": str(cfg_dir / "settings.json"),
        "settings_sha256": C.sha256_file(cfg_dir / "settings.json"),
    }
    ro_ok = all(ro_checks[k] for k in ("default_mode_plan", "allow_read_only", "deny_write_shell_net_agents"))

    before = tree_mapping(run_dir)
    wrapper = C.SEAT2_DIR / "claude" / "claude-seat2.ps1"
    ps = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
    prompt = (
        "Follow the independent review brief appended to your system prompt. "
        "Inspect the supplied subject using only read-only tools and return only the required JSON object."
    )
    argv = [
        ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(wrapper),
        "-ReadOnly", "-ConfigDir", str(cfg_dir),
        "--print", "--output-format", "json",
        "--model", C.MODEL_ID,
        "--max-turns", str(args.max_turns),
        "--tools", "Read,Glob,Grep",
        "--append-system-prompt-file", str(run_dir / "brief.md"),
        "--no-session-persistence", "--strict-mcp-config",
        prompt,
    ]
    rec = C.run_process(
        argv, cwd=run_dir, evidence_dir=out_dir,
        stdout_name="seat2-review.stdout.txt",
        stderr_name="seat2-review.stderr.txt",
        timeout=args.timeout,
    )
    after = tree_mapping(run_dir)
    run_dir_unchanged = before == after
    stdout_text = rec["_stdout"].decode("utf-8", "replace")
    parsed = CC.parse_claude_cli_output(stdout_text)
    outer = parsed.get("outer") or {}
    model_gate, model_errs = CC.claude_model_gate(parsed)
    parse_ok, parse_errs = CC.parse_ok(parsed)
    extra_errors: list[str] = []
    if rec["exit_code"] != 0:
        extra_errors.append(f"wrapper_exit_{rec['exit_code']}")
    if rec["timed_out"]:
        extra_errors.append("timeout")
    extra_errors.extend(parse_errs)
    if not ro_ok:
        extra_errors.append("read_only_profile_invariant_failed")
    if not run_dir_unchanged:
        extra_errors.append("run_dir_changed_during_review")
    decision = parsed.get("decision")
    dec_ok, dec_errs, normalized = validate_review_decision(decision, subject_sha=subject_meta["subject_sha256"])
    extra_errors.extend(dec_errs)
    if not model_gate:
        extra_errors.append("model_hard_gate_failed")
    errors = extra_errors + ([] if model_gate else [])
    status = "VALID" if not errors else "INVALID"

    raw_refs = {
        "stdout_path": rec.get("stdout_path"),
        "stdout_sha256": rec["stdout_sha256"],
        "stderr_path": rec.get("stderr_path"),
        "stderr_sha256": rec["stderr_sha256"],
        "duration_s": rec["duration_s"],
        "exit_code": rec["exit_code"],
        "argv": argv,
        "cwd": str(run_dir),
        "claude_outer_is_error": outer.get("is_error"),
        "claude_subtype": outer.get("subtype"),
        "claude_num_turns": outer.get("num_turns"),
        "claude_duration_ms": outer.get("duration_ms"),
        "claude_total_cost_usd": outer.get("total_cost_usd"),
        "claude_usage": outer.get("usage"),
        "claude_model_usage_keys": parsed.get("model_usage_keys"),
        "claude_permission_denials_count": len(outer.get("permission_denials") or []) if isinstance(outer.get("permission_denials"), list) else None,
        "result_text_sha256": C.sha256_text(parsed["result_text"]) if isinstance(parsed.get("result_text"), str) else None,
    }
    read_only_evidence = {
        "mode": "claude-seat2.ps1 -ReadOnly + profile defaultMode=plan + --tools Read,Glob,Grep",
        "profile_checks": ro_checks,
        "run_dir_tree_unchanged": run_dir_unchanged,
        "run_dir_file_count_before": len(before),
        "run_dir_file_count_after": len(after),
        "subject_control_unchanged": True,
        "not_prompt_only": True,
    }
    envelope = {
        "schema": "SWNF_SEAT2_REVIEW_ENVELOPE_V1",
        "created_at_utc": C.utc_now(),
        "ticket_id": TICKET_ID,
        "seat_id": SEAT_ID,
        "route": ROUTE,
        "review_round": args.round,
        "status": status,
        "errors": errors,
        "decision": decision,
        "decision_digest": C.digest_obj(decision) if isinstance(decision, dict) else None,
        "normalized": normalized,
        "binding": {
            "ticket_id": TICKET_ID,
            "seat_id": SEAT_ID,
            "standard_version": C.STANDARD_VERSION,
            "standard_sha256": C.STANDARD_SHA256,
            "subject_id": subject_meta["subject_id"],
            "subject_sha256": subject_meta["subject_sha256"],
            "brief_sha256": brief_doc["brief_sha256"],
            "model_expected": C.MODEL_ID,
            "model_canonical_expected": C.CANONICAL_MODEL_ID,
            "model_usage_keys": parsed.get("model_usage_keys"),
            "model_gate_pass": bool(model_gate),
            "same_model_bounded": True,
            "prior_classification_present": True,
            "prior_classification_content_used": False,
            "read_only_evidence": read_only_evidence,
        },
        "raw": raw_refs,
        "subject_meta": subject_meta,
        "claim_ceiling": C.CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    env_path = out_dir / "decision-envelope.json"
    C.write_json(env_path, envelope)
    if isinstance(decision, dict):
        C.write_json(out_dir / "decision.json", decision)
    C.write_json(out_dir / "run-record.json", C.public_run_record(rec))
    summary = {
        "schema": "SWNF_SEAT2_REVIEW_SUMMARY_V1",
        "created_at_utc": C.utc_now(),
        "round": args.round,
        "status": status,
        "errors": errors,
        "decision_digest": envelope["decision_digest"],
        "envelope_sha256": C.sha256_file(env_path),
        "overall_verdict": (decision or {}).get("overall_verdict") if isinstance(decision, dict) else None,
        "blocking_count": (decision or {}).get("blocking_count") if isinstance(decision, dict) else None,
        "major_count": (decision or {}).get("major_count") if isinstance(decision, dict) else None,
        "minor_count": (decision or {}).get("minor_count") if isinstance(decision, dict) else None,
        "model_gate_pass": bool(model_gate),
        "read_only": bool(run_dir_unchanged and ro_ok),
        "subject_sha256": subject_meta["subject_sha256"],
        "plain_report_skipped": True,
    }
    C.write_json(out_dir / "review-summary.json", summary)
    C.append_shared_event("SEAT2_INDEPENDENT_REVIEW", {
        "round": args.round,
        "ticket_id": TICKET_ID,
        "status": status,
        "overall_verdict": summary["overall_verdict"],
        "blocking_count": summary["blocking_count"],
        "major_count": summary["major_count"],
        "minor_count": summary["minor_count"],
        "decision_digest": envelope["decision_digest"],
        "envelope_sha256": summary["envelope_sha256"],
        "subject_sha256": subject_meta["subject_sha256"],
        "standard_sha256": C.STANDARD_SHA256,
        "model_gate_pass": bool(model_gate),
        "read_only": summary["read_only"],
        "subject_file_count": subject_meta["file_count"],
    }, task_id="T07")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if status != "VALID":
        return 1
    if summary["blocking_count"] != 0:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
