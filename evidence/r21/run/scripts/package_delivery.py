#!/usr/bin/env python3
"""Create canonical deliverable mirror, evidence receipts, manifest and secret scan."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
AES = WS / "AES"
RUN = WS / "research/aes-ambp-r21-fullstack-upgrade-2026-12-27"
R21 = AES / "evidence/r21/AMBP/r21"
CRED = WS.parent / "API KEY" / "GITHUB-REPO_SHW097-4.txt"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def write_json(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                 encoding="utf-8", newline="\n")


def tree_digest(root: Path, excluded: set[str]) -> tuple[str, int]:
    h = hashlib.sha256()
    files = [p for p in root.rglob("*") if p.is_file()
             and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts
             and p.name not in excluded]
    for p in sorted(files):
        h.update(p.relative_to(root).as_posix().encode("utf-8"))
        h.update(b"\0")
        h.update(hashlib.sha256(p.read_bytes()).digest())
        h.update(b"\n")
    return h.hexdigest(), len(files)


def main() -> int:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    self_check = read_json(R21 / "R21-SELF-CHECK.json")
    neg = read_json(R21 / "R21-NEGATIVE-TESTS.json")
    if self_check.get("ok") is not True or neg.get("ok") is not True:
        raise SystemExit("self-check or negative harness is not green")
    # Canonical deliverable mirror (exact bytes from the sealed r21 evidence tree).
    dst = RUN / "deliverable/AMBP/r21"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(R21, dst, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    tests_dst = RUN / "deliverable/tests"
    tests_dst.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(AES / "evidence/r21/tests/test_ambp_r21_upgrade.py",
                    tests_dst / "test_ambp_r21_upgrade.py")
    # Subject digest copy for review and delivery.
    subj = {
        "schema_version": 1, "kind": "AES_AMBP_R21_DELIVERY_SUBJECT",
        "generated_at": now, "r21_repo_ref": "AES/evidence/r21/AMBP/r21",
        "deliverable_ref": "research/aes-ambp-r21-fullstack-upgrade-2026-12-27/deliverable/AMBP/r21",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "revision": self_check.get("revision"),
        "r21_tree_digest": self_check.get("r21_tree_digest"),
        "r21_tree_file_count": self_check.get("r21_tree_file_count"),
        "receipt_digest": self_check.get("receipt_digest"),
        "r21_bundle_digest": self_check.get("r21_bundle_digest"),
        "policy_pack_digest": self_check.get("policy_pack_digest"),
        "intent_ledger_digest": self_check.get("intent_ledger_digest"),
        "oracle_digest": self_check.get("oracle_digest"),
        "scope_digest": self_check.get("scope_digest"),
        "negative_receipt_digest": neg.get("receipt_digest"),
        "negative_mutant_count": neg.get("mutant_count"),
        "negative_rejected_count": neg.get("rejected_count"),
    }
    write_json(RUN / "deliverable/SUBJECT.json", subj)
    run_meta = {}
    run_meta_path = RUN / "evidence/pytest-run-meta.json"
    if run_meta_path.is_file():
        run_meta = read_json(run_meta_path).get("runs") or {}
    py_receipts = {}
    for name, exit_name in (("pytest-aes-full.txt", "pytest-aes-full.exit.txt"),
                            ("pytest-r21.txt", "pytest-r21.exit.txt")):
        log = RUN / "evidence" / name
        exit_file = RUN / "evidence" / exit_name
        if not log.is_file() or not exit_file.is_file():
            raise SystemExit(f"missing pytest receipt input: {name}/{exit_name}")
        text = log.read_text(encoding="utf-8", errors="replace")
        exit_code = int(exit_file.read_text(encoding="ascii").strip())
        summary_matches = re.findall(r"=+\s*(.*?)\s+in\s+[\d.]+s(?:\s+\([^)]*\))?\s*=+", text)
        summary = summary_matches[-1] if summary_matches else ""
        def _count(word: str) -> int:
            mm = re.search(r"(\d+)\s+" + word + r"\b", summary)
            return int(mm.group(1)) if mm else 0
        rec = {
            "log": f"research/aes-ambp-r21-fullstack-upgrade-2026-12-27/evidence/{name}",
            "sha256": sha(log), "bytes": log.stat().st_size,
            "exit_code": exit_code, "raw_stdout_log": True,
            "summary_line": summary,
            "passed": _count("passed"), "skipped": _count("skipped"),
            "failed": _count("failed"),
            "errors": _count("error") + _count("errors"),
            "command": (run_meta.get(name) or {}).get("command"),
            "cwd": (run_meta.get(name) or {}).get("cwd"),
            "started_utc": (run_meta.get(name) or {}).get("started_utc"),
            "finished_utc": (run_meta.get(name) or {}).get("finished_utc"),
            "claim_ceiling": "TEST_ENV_ONLY",
        }
        if not summary or exit_code != 0 or rec["failed"] or rec["errors"]:
            raise SystemExit(f"pytest receipt not green: {name} {rec}")
        py_receipts[name] = rec
    write_json(RUN / "evidence/pytest-receipts.json", {
        "schema_version": 1, "kind": "AES_R21_PYTEST_RECEIPTS",
        "generated_at": now, "receipts": py_receipts,
        "note": "Raw verbose stdout/stderr logs with session header and summary line; pass/skip/fail/error counts parsed from the pytest summary line; exit files record actual process exit code 0; command/cwd/start/finish in pytest-run-meta.json.",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
    })
    write_json(RUN / "evidence/EVIDENCE-RECEIPTS.json", {
        "schema_version": 1, "kind": "AES_R21_EVIDENCE_RECEIPTS", "generated_at": now,
        "receipts": [
            {"id": "r21-self-check", "path": "AES/evidence/r21/AMBP/r21/R21-SELF-CHECK.json",
             "sha256": sha(R21 / "R21-SELF-CHECK.json"), "ok": self_check.get("ok")},
            {"id": "r21-negative", "path": "AES/evidence/r21/AMBP/r21/R21-NEGATIVE-TESTS.json",
             "sha256": sha(R21 / "R21-NEGATIVE-TESTS.json"), "ok": neg.get("ok"),
             "mutants": neg.get("mutant_count"), "rejected": neg.get("rejected_count")},
            {"id": "pytest-r21", "path": "research/aes-ambp-r21-fullstack-upgrade-2026-12-27/evidence/pytest-r21.txt",
             "sha256": sha(RUN / "evidence/pytest-r21.txt") if (RUN / "evidence/pytest-r21.txt").is_file() else None},
            {"id": "pytest-aes-full", "path": "research/aes-ambp-r21-fullstack-upgrade-2026-12-27/evidence/pytest-aes-full.txt",
             "sha256": sha(RUN / "evidence/pytest-aes-full.txt") if (RUN / "evidence/pytest-aes-full.txt").is_file() else None},
            {"id": "pytest-receipts", "path": "research/aes-ambp-r21-fullstack-upgrade-2026-12-27/evidence/pytest-receipts.json",
             "sha256": sha(RUN / "evidence/pytest-receipts.json")},
            {"id": "pytest-run-meta", "path": "research/aes-ambp-r21-fullstack-upgrade-2026-12-27/evidence/pytest-run-meta.json",
             "sha256": sha(RUN / "evidence/pytest-run-meta.json") if (RUN / "evidence/pytest-run-meta.json").is_file() else None},
        ],
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
    })
    # Secret scan over run artifacts and r21 evidence.
    token_value = ""
    if CRED.is_file():
        token_value = CRED.read_text(encoding="utf-8").strip()
        # The credential may be a full URL or token; use each non-empty line fragment.
    patterns = {
        "github_token": re.compile(r"\b(?:ghp|github_pat|gho|ghu|ghs)_[A-Za-z0-9_]{20,}\b"),
        "openai_key": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
        "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    }
    exact_fragments = [x.strip() for x in token_value.splitlines() if len(x.strip()) >= 20]
    if token_value and len(token_value) >= 20 and len(exact_fragments) > 1:
        exact_fragments.append(token_value)
    findings = []
    scanned = 0
    for base in (RUN, AES / "evidence/r21", WS / "source", WS / "research/aes-owner-policy-pack-2026-12-26",
                 WS / "research/aes-convergence-link-optimization-2026-12-26"):
        if not base.is_dir():
            continue
        for p in base.rglob("*"):
            if not p.is_file() or p.suffix.lower() in {".zip", ".png", ".jpg", ".jpeg", ".pdf", ".html", ".gif"}:
                continue
            if p.stat().st_size > 8 * 1024 * 1024:
                continue
            try:
                text = p.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            scanned += 1
            for name, rx in patterns.items():
                if rx.search(text):
                    findings.append({"path": str(p.relative_to(WS)), "pattern": name})
            for frag in exact_fragments:
                if frag in text:
                    findings.append({"path": str(p.relative_to(WS)), "pattern": "exact_authorized_token"})
                    break
    scan = {
        "schema_version": 1, "kind": "AES_R21_SECRET_SCAN", "generated_at": now,
        "scanned_text_files": scanned, "findings_count": len(findings),
        "findings": findings, "exact_token_checked": bool(exact_fragments),
        "ok": not findings, "claim_ceiling": "TEST_ENV_ONLY",
    }
    write_json(RUN / "delivery/secret-scan.json", scan)
    if findings:
        print(json.dumps({"ok": False, "scan_findings": len(findings)}, ensure_ascii=False))
        return 1
    # Delivery manifest over all run artifacts (excluding manifest itself and transient temp).
    leaves = []
    for base in (RUN / "deliverable", RUN / "evidence", RUN / "lanes", RUN / "review", RUN / "delivery",
                 RUN / "scripts", RUN / "control"):
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file() or "__pycache__" in p.parts or ".pytest_cache" in p.parts:
                continue
            if p.name in ("delivery-manifest.json", "SHA256SUMS.txt"):
                continue
            rel = p.relative_to(WS).as_posix()
            leaves.append({"path": rel, "bytes": p.stat().st_size, "sha256": sha(p)})
    manifest = {
        "schema_version": 1, "kind": "AES_R21_DELIVERY_MANIFEST",
        "generated_at": now, "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False, "file_count": len(leaves),
        "subject_digest": self_check.get("r21_tree_digest"),
        "r21_repo_ref": "AES/evidence/r21/AMBP/r21",
        "canonical_deliverable_ref": "research/aes-ambp-r21-fullstack-upgrade-2026-12-27/deliverable/AMBP/r21",
        "files": leaves,
    }
    write_json(RUN / "delivery/delivery-manifest.json", manifest)
    (RUN / "delivery/SHA256SUMS.txt").write_text(
        "".join(f"{row['sha256']}  {row['path']}\n" for row in leaves), encoding="utf-8", newline="\n"
    )
    print(json.dumps({
        "ok": True, "manifest_files": len(leaves), "secret_findings": 0,
        "subject_digest": self_check.get("r21_tree_digest"),
        "r21_tree_file_count": self_check.get("r21_tree_file_count"),
        "negative_mutants": neg.get("mutant_count"), "negative_rejected": neg.get("rejected_count"),
    }, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
