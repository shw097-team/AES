#!/usr/bin/env python3
"""Run r14 full-scope oracle, ledger pin, anchor, finalize and Mission E2E."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace").resolve()
AES = WS / "AES"
RESEARCH = WS / "research/aes-v1.0.0-fullstack-construction-2026-12-23"
sys.path.insert(0, str(AES / "src"))

from aes import full_scope  # noqa: E402
from aes.control_ledger import canonical_digest  # noqa: E402


def run(argv: list[str]) -> None:
    env = dict(__import__("os").environ)
    env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1",
                "PYTHONPATH": str(AES / "src")})
    cp = subprocess.run(argv, cwd=str(AES), env=env, capture_output=True, text=True,
                        encoding="utf-8", errors="replace")
    print(cp.stdout)
    if cp.stderr:
        print(cp.stderr, file=sys.stderr)
    if cp.returncode != 0:
        raise SystemExit(f"command failed ({cp.returncode}): {argv}")


def main() -> int:
    # 0) refresh capability evidence digests from the live release/evidence bytes
    run([sys.executable, "-B", str(RESEARCH / "build_capability_evidence.py")])
    # 1) package_review_v1 already executed the single 51-node ledger run and
    # sealed fsar-review.json against that exact ledger.  Verify presence here.
    fs = AES / "evidence/r14/full-scope"
    ledger = json.loads((fs / "ledger.json").read_text(encoding="utf-8"))
    binding = json.loads((fs / "binding.json").read_text(encoding="utf-8"))
    review = json.loads((fs / "fsar-review.json").read_text(encoding="utf-8"))
    if ledger.get("ok") is False or not ledger.get("cases"):
        raise SystemExit("verified ledger missing or failed")
    if review.get("ledger_digest") != ledger.get("ledger_digest"):
        raise SystemExit("fsar-review ledger binding mismatch")
    if binding.get("subject_digest") != review.get("subject_digest"):
        raise SystemExit("binding/review subject mismatch")
    raw_entries = [
        {"path": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
        for p in sorted((fs / "raw").glob("*.json"))
    ]
    (AES / "core/ledger-pin.json").write_text(json.dumps({
        "schema_version": 1, "kind": "AES_LEDGER_PIN",
        "ledger_digest": full_scope.ledger_digest(ledger),
        "raw_digest": canonical_digest(raw_entries),
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # 2) build preliminary repo-mode anchor; emit r14 loop audit; then re-anchor
    # so the final anchor pins the live structural audit receipt as well.
    run([sys.executable, "-B", str(RESEARCH / "build_anchor_v1.py")])
    run([sys.executable, "-B", "-m", "aes", "loop", "audit",
         "--out", "evidence/r14/loop-audit.json"])
    run([sys.executable, "-B", str(RESEARCH / "build_anchor_v1.py")])
    # 3) finalize against exact FSAR review and trusted anchor
    run([sys.executable, "-B", str(AES / "scripts/full_scope_gate.py"), "finalize",
         "--root", str(AES),
         "--review", str(fs / "fsar-review.json"),
         "--out", str(fs / "acceptance-result.json"),
         "--state", str(fs / "state.db")])
    acceptance = json.loads((fs / "acceptance-result.json").read_text(encoding="utf-8"))
    (AES / "AMBP/r14/FULL-SCOPE-ACCEPTANCE.json").write_text(
        json.dumps(acceptance, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # 4) actual Mission gate E2E + idempotent reuse
    run([sys.executable, "-B", str(RESEARCH / "e2e_mission_acceptance_r14.py")])
    e2e = json.loads((fs / "mission-acceptance-e2e.json").read_text(encoding="utf-8"))
    print(json.dumps({"acceptance": acceptance.get("status"),
                      "e2e_ok": e2e.get("ok"),
                      "idempotent_reuse": e2e.get("idempotent_reuse")},
                     ensure_ascii=False))
    return 0 if acceptance.get("ok") and e2e.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
