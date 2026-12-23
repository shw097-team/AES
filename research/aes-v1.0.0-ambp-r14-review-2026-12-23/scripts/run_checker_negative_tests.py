#!/usr/bin/env python3
"""Generate checks/checker-negative-tests.json by executing the on-disk run_checks.py
against mutated temp mirrors (no real deliverable/check file is modified).

Primary proof: TOOLCHAIN-REGISTRY / TOOL-COVERAGE tampering is rejected fail-closed
even when a valid-shaped fresh ACCEPT review slot is present.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WS = Path(__file__).resolve().parents[3]
CHECKS = ROOT / "checks"
OUT = ROOT / "deliverable" / "AMBP"
AES = WS / "AES"
PREDEC_NAME = "aes-v1.0.0-ambp-microrefactor-2026-12-23"
PREDEC = WS / "research" / PREDEC_NAME / "deliverable" / "AMBP"


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def make_mirror(td: str) -> Path:
    ws = Path(td) / "WS"
    pkg = ws / "research" / ROOT.name
    shutil.copytree(ROOT, pkg, ignore=shutil.ignore_patterns(
        "__pycache__", "*.pyc", "checker-negative-tests.json", "predecessor-r13-snapshot"))
    # AES baseline needed by run_checks.py
    dst_aes = ws / "AES" / "AMBP"
    (dst_aes / "acceptance").mkdir(parents=True, exist_ok=True)
    shutil.copy2(AES / "AMBP" / "sources.json", dst_aes / "sources.json")
    shutil.copy2(AES / "AMBP" / "acceptance" / "cases.tsv", dst_aes / "acceptance" / "cases.tsv")
    # Predecessor r13 sources for the regression comparison.
    if (PREDEC / "sources.json").is_file():
        dst_pre = ws / "research" / PREDEC_NAME / "deliverable" / "AMBP"
        dst_pre.mkdir(parents=True, exist_ok=True)
        shutil.copy2(PREDEC / "sources.json", dst_pre / "sources.json")
    # Indexed source files (hardlink where possible; keeps temp mirror fast and read-only).
    idx = load(ROOT / "inputs" / "source-index.json")
    for f in idx["files"]:
        src = WS / f["path"]
        dst = ws / f["path"]
        dst.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.link(src, dst)
        except Exception:
            shutil.copy2(src, dst)
    # Remove prior review/negative receipts so each variant is explicit.
    for name in ("independent-review.json", "independent-review-raw.md", "checker-negative-tests.json"):
        q = pkg / "checks" / name
        if q.exists():
            q.unlink()
    return pkg


def write_valid_review(pkg: Path) -> None:
    bundle = load(pkg / "deliverable/AMBP/bundle/bundle.json")
    sources = load(pkg / "deliverable/AMBP/sources.json")
    axes = [{"axis": f"axis-{i:02d}", "status": "PASS", "finding": "synthetic test review axis", "evidence": "test"}
            for i in range(1, 24)]
    rv = {
        "schema_version": 1,
        "kind": "AES_V1_INDEPENDENT_REVIEW",
        "reviewer_context": "FRESH_INDEPENDENT",
        "reviewed_at_utc": datetime.now(timezone.utc).isoformat(),
        "reviewed_subject": "research/aes-v1.0.0-ambp-r14-review-2026-12-23/deliverable/AMBP",
        "revision": sources.get("revision"),
        "bundle_digest_recomputed": bundle.get("bundle_digest"),
        "content_digest_recomputed": bundle.get("content_digest"),
        "sources_sha256": sha_bytes((pkg / "deliverable/AMBP/sources.json").read_bytes()),
        "verdict": "ACCEPT",
        "blocking_findings": [],
        "axes": axes,
        "evidence": {"note": "synthetic schema-valid review slot for checker negative harness only"},
        "claim_boundary": "TEST_ENV_ONLY; checker negative harness only; not a real review",
    }
    (pkg / "checks" / "independent-review.json").write_text(
        json.dumps(rv, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def mutate_case(pkg: Path, case: str) -> None:
    reg_path = pkg / "deliverable/AMBP/TOOLCHAIN-REGISTRY.json"
    cov_path = pkg / "deliverable/AMBP/TOOL-COVERAGE.md"
    reg = load(reg_path)
    if case == "trailing_comma":
        reg["tools"][0]["required_by"] += ","
        reg_path.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    elif case == "double_comma":
        s = reg["tools"][0]["required_by"]
        reg["tools"][0]["required_by"] = s.replace(",", ",,", 1)
        reg_path.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    elif case == "duplicate_token":
        s = reg["tools"][0]["required_by"]
        first = s.split(",")[0]
        reg["tools"][0]["required_by"] = first + "," + s
        reg_path.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    elif case == "coverage_tamper":
        lines = cov_path.read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(lines):
            if line.startswith("| codex-native |"):
                lines[i] = line.replace("| ACTIVE_REQUIRED |", "| JIT_ON_DEMAND |", 1)
                break
        cov_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    else:
        raise ValueError(case)


def run_variant(case: str, with_review: bool, env_base) -> dict:
    td = tempfile.mkdtemp(prefix="r14n_", dir=str(WS))
    try:
        pkg = make_mirror(td)
        if with_review:
            write_valid_review(pkg)
        mutate_case(pkg, case)
        env = dict(env_base)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONUTF8"] = "1"
        env["PYTHONPATH"] = str(WS / "AES-PA-ASES" / "src") + os.pathsep + env.get("PYTHONPATH", "")
        p = subprocess.run([sys.executable, "-B", str(pkg / "scripts/run_checks.py")],
                           cwd=str(pkg), env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        summary = None
        tool = None
        gate = None
        try:
            summary = load(pkg / "checks/summary.json")
            tool = load(pkg / "checks/tool-coverage-anti-degradation.json")
            gate = load(pkg / "checks/final-gate.json")
        except Exception:
            pass
        return {
            "returncode": p.returncode,
            "ok_rejected": bool(p.returncode == 2 and tool and tool.get("ok") is False),
            "tool_check": {"ok": tool.get("ok"), "status": tool.get("status"),
                           "blocking": len(tool.get("blocking_findings", []))} if tool else None,
            "final_gate": {"ok": gate.get("ok"), "status": gate.get("status"),
                           "blocking": len(gate.get("blocking_findings", []))} if gate else None,
            "summary_all_ok": summary.get("all_ok") if summary else None,
        }
    finally:
        shutil.rmtree(td, ignore_errors=True)


def main() -> int:
    env_base = os.environ.copy()
    cases = ["trailing_comma", "double_comma", "duplicate_token", "coverage_tamper"]
    variants = {"without_review": {}, "with_valid_review": {}}
    primary = []
    for case in cases:
        variants["without_review"][case] = run_variant(case, False, env_base)
        variants["with_valid_review"][case] = run_variant(case, True, env_base)
        r = variants["without_review"][case]
        primary.append({"case": case, "kind": "coverage" if case == "coverage_tamper" else "registry",
                        **r})
    all_ok = all(v["ok_rejected"] for grp in variants.values() for v in grp.values())
    receipt = {
        "schema_version": 1,
        "kind": "AES_V1_CHECKER_NEGATIVE_TESTS",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "generator": "scripts/run_checker_negative_tests.py",
        "script_sha256": sha_bytes((ROOT / "scripts/run_checks.py").read_bytes()),
        "status": "PASS" if all_ok else "FAIL_CLOSED",
        "ok": all_ok,
        "cases": primary,
        "variants": variants,
        "boundary": "TEST_ENV_ONLY; temp mirror mutations only; no real deliverable modified",
    }
    CHECKS.mkdir(parents=True, exist_ok=True)
    (CHECKS / "checker-negative-tests.json").write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": all_ok, "script_sha256": receipt["script_sha256"],
                      "variants": {k: {c: v[c]["ok_rejected"] for c in cases} for k, v in variants.items()}},
                     ensure_ascii=False, indent=2))
    return 0 if all_ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
