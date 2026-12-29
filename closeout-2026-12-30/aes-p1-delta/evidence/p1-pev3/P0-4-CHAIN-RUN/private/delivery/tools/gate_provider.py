#!/usr/bin/env python3
"""SRC06:G-PROVIDER raw evidence: one pinned provider, really observed.

  * the AMBP toolchain lock exists and its git/node/python/OpenSpec versions
    equal what this host actually reports
  * each skill identity digest in the lock matches the installed skill
  * core/manifest.json names the same revision and spec digest as ACTIVE-TARGET
  * no second provider lock competes with the declared one

  python gate_provider.py --repo <checkout> --revision <AMBP rev> \
         --active-target <R/PA-ASES_AMBP/ACTIVE-TARGET.json> \
         --skills-root <~/.codex/skills> --out EV.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(cmd: list) -> str:
    try:
        # ``openspec`` and ``node`` resolve through .cmd shims on Windows, which
        # a direct exec cannot start.
        out = subprocess.run(" ".join(cmd), capture_output=True, text=True,
                             timeout=20, shell=True)
        return (out.stdout or out.stderr).strip().splitlines()[0] if (out.stdout or out.stderr) else ""
    except Exception as exc:
        return f"{type(exc).__name__}: {exc}"


def normalize(text) -> str:
    if not isinstance(text, str):
        return ""
    return text.replace("OpenSpec ", "").strip()


def evaluate(repo: Path, revision: Path, active_target: Path,
             skills_root: Path) -> dict:
    repo, revision, active_target, skills_root = map(
        Path, (repo, revision, active_target, skills_root))
    checks, unverified = [], []

    def add(name, ok, detail=None, required=True):
        checks.append({"check": name, "ok": bool(ok), "detail": detail,
                       "required": required})

    lock_path = revision / "toolchain" / "local-lock.json"
    if not lock_path.is_file():
        add("lock_present", False, str(lock_path))
        return {"schema_version": 1, "kind": "GATE_PROVIDER_RAW",
                "verdict": "FAIL", "checks": checks}
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    add("lock_present", True, lock_path.name)

    actual = {
        "git": run(["git", "--version"]).replace("git version ", ""),
        "node": run(["node", "-v"]),
        "python": ".".join(str(n) for n in sys.version_info[:3]),
        "openspec": run(["openspec", "--version"]),
    }
    for key in ("git", "node", "python", "openspec"):
        declared = lock.get("writer") if key == "openspec" else lock.get(key)
        add(f"runtime_{key}_matches_lock", normalize(actual[key]) == normalize(declared),
            {"declared": declared, "actual": actual[key]})

    skills = lock.get("skills") or []
    matched, missing = [], []
    for row in skills:
        name, digest = row.get("skill"), row.get("observed_text_sha256")
        target = skills_root / str(name) / "SKILL.md"
        if not target.is_file():
            missing.append(name)
            continue
        if sha(target) == digest:
            matched.append(name)
        else:
            missing.append(name)
    add("skill_identities_match_installed", not missing and bool(skills),
        {"matched": matched, "mismatched_or_missing": missing})
    if missing:
        unverified.extend([f"skill:{m}" for m in missing])

    target_doc = json.loads(active_target.read_text(encoding="utf-8"))
    core = json.loads((repo / "core" / "manifest.json").read_text(encoding="utf-8"))
    baseline = core.get("baseline") or {}
    add("core_baseline_revision_matches_active_target",
        baseline.get("revision") == target_doc.get("revision"),
        {"core": baseline.get("revision"), "active": target_doc.get("revision")})
    add("core_baseline_spec_matches_active_target",
        baseline.get("spec_sha256") == target_doc.get("spec_sha256"),
        {"core": baseline.get("spec_sha256"), "active": target_doc.get("spec_sha256")})

    locks = [p for p in repo.rglob("*lock*.json")
             if "provider" in p.name.lower() or p.name == "local-lock.json"]
    add("single_provider_lock_in_repo", len(locks) == 0,
        {"found": [str(p.relative_to(repo)) for p in locks[:5]]})

    # The gate's expectation also names licence, rights and vulnerability
    # status.  If the lock does not freeze them, the evidence is partial and
    # must not read as a complete gate.
    for key in ("license", "rights", "vulnerability_status"):
        if not lock.get(key):
            unverified.append(f"lock.{key}")

    failed = [c["check"] for c in checks if c["required"] and not c["ok"]]
    verdict = "PASS" if not failed else "FAIL"
    if not failed and unverified:
        verdict = "PARTIAL"
    return {
        "schema_version": 1,
        "kind": "GATE_PROVIDER_RAW",
        "formal": False,
        "lock_sha256": sha(lock_path),
        "actual_runtime": actual,
        "checks": checks,
        "unverified": unverified,
        "verdict": verdict,
        "note": ("Raw evidence for SRC06:G-PROVIDER. Licence/rights and vulnerability "
                 "status are not observable here and stay external."),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--revision", required=True)
    ap.add_argument("--active-target", required=True)
    ap.add_argument("--skills-root", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = evaluate(Path(a.repo), Path(a.revision), Path(a.active_target),
                   Path(a.skills_root))
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8", newline="\n")
    failed = [c["check"] for c in out["checks"] if c["required"] and not c["ok"]]
    print(json.dumps({"verdict": out["verdict"], "failed": failed,
                      "unverified": out.get("unverified")}, ensure_ascii=False))
    return 0 if out["verdict"] in ("PASS", "PARTIAL") else 1


if __name__ == "__main__":
    raise SystemExit(main())
