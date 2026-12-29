#!/usr/bin/env python3
"""Build delta/patch receipts and run the mechanical baseline-patch gate."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOM = Path(__file__).resolve().parents[1]
WS = ROOM.parents[1]
AES = WS / "AES"
EV = ROOM / "evidence"
sys.path.insert(0, str(AES / "src"))

from aes import full_scope  # noqa: E402


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(obj) -> str:
    return hashlib.sha256(
        json.dumps(
            obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
    ).hexdigest()


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def parse_pytest_log(log_path: Path, exit_path: Path):
    text = log_path.read_text(encoding="utf-8", errors="replace")
    last_line = next(
        (ln.strip() for ln in reversed(text.splitlines()) if ln.strip()), ""
    )
    m = re.search(
        r"(?P<failed>\d+)\s+failed.*?(?P<passed>\d+)\s+passed"
        r"(?:.*?(?P<skipped>\d+)\s+skipped)?",
        last_line,
    )
    if m:
        counts = {
            "failed": int(m.group("failed")),
            "passed": int(m.group("passed")),
            "skipped": int(m.group("skipped") or 0),
            "summary": last_line,
        }
    else:
        m2 = re.search(
            r"(?P<passed>\d+)\s+passed(?:.*?(?P<skipped>\d+)\s+skipped)?",
            last_line,
        )
        p = int(m2.group("passed")) if m2 else None
        s = int(m2.group("skipped") or 0) if m2 else None
        f = 0 if p is not None else None
        counts = {
            "failed": f, "passed": p, "skipped": s, "summary": last_line
        }
    exit_code = None
    if exit_path.is_file():
        try:
            exit_code = int(exit_path.read_text(encoding="utf-8").strip())
        except ValueError:
            exit_code = None
    counts["exit_code"] = exit_code
    counts["green"] = (
        counts.get("failed") == 0
        and counts.get("passed") is not None
        and exit_code == 0
    )
    return counts


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--second-seat", default=None)
    ap.add_argument("--require-second-seat", action="store_true")
    args = ap.parse_args()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    subject, file_count = full_scope._subject_from_root(AES)
    full_counts = parse_pytest_log(
        EV / "regression" / "PYTEST-FULL-FINAL.log",
        EV / "regression" / "PYTEST-FULL-FINAL.exit.txt",
    )
    acceptance = read_json(EV / "acceptance" / "ACCEPTANCE-MATRIX.json")
    mutation = read_json(EV / "mutation" / "MUTATION-RECEIPT.json")
    rollback = read_json(EV / "rollback" / "ROLLBACK-MANIFEST.json")
    seal = read_json(EV / "seal" / "LOCAL-SEALED-READBACK.json")
    install = read_json(EV / "install" / "INSTALL-DISPOSITION.json")
    pin = read_json(AES / "core" / "p2-delivery-pin.json")
    owner_auth = ROOM / "OWNER-AUTHORIZATION-CB01.json"

    second_seat = None
    second_ref = None
    if args.second_seat:
        second_path = Path(args.second_seat)
        if not second_path.is_absolute():
            second_path = ROOM / second_path
    else:
        second_path = EV / "second-seat" / "SECOND-SEAT-REVIEW.json"
    if second_path.is_file():
        ss = read_json(second_path)
        second_seat = {
            "ref": str(second_path.relative_to(WS).as_posix()),
            "sha256": sha(second_path),
            "verdict": ss.get("verdict"),
            "blocking_count": ss.get("blocking_count"),
            "subject_digest": ss.get("subject_digest"),
            "review_digest": ss.get("review_digest"),
        }
        second_ref = second_seat
        if (
            second_seat["verdict"] != "ACCEPT"
            or second_seat["blocking_count"] != 0
            or second_seat["subject_digest"] != subject
        ):
            if args.require_second_seat:
                raise SystemExit("second seat is not ACCEPT/0 on current subject")
    elif args.require_second_seat:
        raise SystemExit("second seat receipt required")

    negative_matrix_ok = bool(
        acceptance.get("all_ok") is True
        and mutation.get("ok") is True
        and mutation.get("mutation_red") is True
    )
    delta = {
        "schema_version": 1,
        "kind": "AES_CB01_DELTA_REVALIDATION_RECEIPT",
        "ticket": "AES-CB01-2026-12-29",
        "created_at_utc": now,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "baseline": {
            "tag": "v1.1.2-p2-20261229",
            "commit": "b21af0ed2a2554ba186b1cab2a4f4b4900dbc223",
            "subject_digest": "34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1",
            "previous_patch_subject_digest": "21c079d2ea6a9ddeb6c5e5017e04cff9bce44311fe7dcc8576c618af904ae990",
        },
        "patched": {
            "subject_digest": subject,
            "file_count": file_count,
            "build_revision": pin.get("build_revision"),
            "plugin_tree_sha256": pin.get("plugin_tree_sha256"),
            "release_zip": pin.get("release_zip"),
            "zip_sha256": pin.get("zip_sha256"),
            "file_count_delivery": pin.get("file_count"),
        },
        "subject_digest": subject,
        "file_count": file_count,
        "ok": bool(full_counts.get("green") and negative_matrix_ok
                   and rollback.get("ok") and seal.get("ok")),
        "blocking": 0,
        "negative_matrix_ok": negative_matrix_ok,
        "mutation_red": bool(mutation.get("mutation_red") is True),
        "checks": {
            "full_suite_green": full_counts.get("green"),
            "full_suite_counts": full_counts,
            "acceptance_matrix_ok": acceptance.get("all_ok"),
            "mutation_red_green_ok": mutation.get("ok"),
            "rollback_lkg_ok": rollback.get("ok"),
            "rollback_simulation": rollback.get("simulation"),
            "sealed_readback_ok": seal.get("ok"),
            "install_refresh_executed": install.get("installed_refresh_executed"),
            "install_drift_disclosed": install.get("drift_disclosed"),
            "second_seat": second_ref or {"status": "PENDING"},
        },
        "evidence_refs": {
            "full_pytest": "construction/AES-CB01-2026-12-29/evidence/regression/PYTEST-FULL-FINAL.log",
            "full_pytest_sha256": sha(EV / "regression" / "PYTEST-FULL-FINAL.log"),
            "acceptance_matrix": "construction/AES-CB01-2026-12-29/evidence/acceptance/ACCEPTANCE-MATRIX.json",
            "acceptance_matrix_sha256": sha(EV / "acceptance" / "ACCEPTANCE-MATRIX.json"),
            "mutation": "construction/AES-CB01-2026-12-29/evidence/mutation/MUTATION-RECEIPT.json",
            "mutation_sha256": sha(EV / "mutation" / "MUTATION-RECEIPT.json"),
            "rollback": "construction/AES-CB01-2026-12-29/evidence/rollback/ROLLBACK-MANIFEST.json",
            "rollback_sha256": sha(EV / "rollback" / "ROLLBACK-MANIFEST.json"),
            "seal_readback": "construction/AES-CB01-2026-12-29/evidence/seal/LOCAL-SEALED-READBACK.json",
            "seal_readback_sha256": sha(EV / "seal" / "LOCAL-SEALED-READBACK.json"),
            "install_disposition": "construction/AES-CB01-2026-12-29/evidence/install/INSTALL-DISPOSITION.json",
            "install_disposition_sha256": sha(EV / "install" / "INSTALL-DISPOSITION.json"),
        },
    }
    if second_seat:
        delta["evidence_refs"]["second_seat"] = second_seat["ref"]
        delta["evidence_refs"]["second_seat_sha256"] = second_seat["sha256"]
    delta["receipt_digest"] = digest(
        {k: v for k, v in delta.items() if k != "receipt_digest"}
    )
    delta_path = EV / "delta" / "DELTA-REVALIDATION-RECEIPT.json"
    write_json(delta_path, delta)

    changed_paths = sorted({
        a["path"].removeprefix("AES/")
        for a in rollback.get("actions") or []
        if a.get("path", "").startswith("AES/")
        and a.get("action") in (
            "restore_from_snapshot", "delete_if_present",
            "leave_non_subject_telemetry",
        )
        and a.get("path") != "AES/evidence/p2/RESEAL-METRICS.json"
    } | {"evidence/p2/RESEAL-METRICS.json"})
    patch_receipt = {
        "schema_version": 1,
        "kind": "AES_CB01_PATCH_RECEIPT",
        "ticket": "AES-CB01-2026-12-29",
        "created_at_utc": now,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "defect_class": "FAKE_COMPLETION",
        "defect_ids": ["AE-P1-02"],
        "classification_reason": (
            "P2 claimed Wave-2 family breaker wired, but baseline call graph had "
            "zero production callers of request_patch/wave2_review_gate outside "
            "synthetic CLI selftest/tests."
        ),
        "previous_subject_digest": "21c079d2ea6a9ddeb6c5e5017e04cff9bce44311fe7dcc8576c618af904ae990",
        "patched_subject_digest": subject,
        "patched_file_count": file_count,
        "owner_authorization_ref": "construction/AES-CB01-2026-12-29/OWNER-AUTHORIZATION-CB01.json",
        "owner_authorization_sha256": sha(owner_auth),
        "delta_revalidation_ref": "construction/AES-CB01-2026-12-29/evidence/delta/DELTA-REVALIDATION-RECEIPT.json",
        "delta_revalidation_sha256": sha(delta_path),
        "changed_paths": changed_paths,
        "status": "PATCH_APPLIED_PENDING_OWNER_ACCEPTANCE",
    }
    patch_receipt["receipt_digest"] = digest(
        {k: v for k, v in patch_receipt.items() if k != "receipt_digest"}
    )
    patch_path = EV / "delta" / "PATCH-RECEIPT.json"
    write_json(patch_path, patch_receipt)

    plan = {
        "schema_version": 1,
        "kind": "AES_CB01_BASELINE_PATCH_GATE_PLAN",
        "ticket": "AES-CB01-2026-12-29",
        "defect_class": "FAKE_COMPLETION",
        "defect_ids": ["AE-P1-02"],
        "baseline_tag": "v1.1.2-p2-20261229",
        "baseline_commit": "b21af0ed2a2554ba186b1cab2a4f4b4900dbc223",
        "baseline_subject_digest": "34feeb09f03c9338ed221baa619ba7d44f4f0b9c9847892450fb4b195ee4afb1",
        "target_subject_digest": subject,
        "target_subject_file_count": file_count,
        "owner_authorization_ref": "construction/AES-CB01-2026-12-29/OWNER-AUTHORIZATION-CB01.json",
        "owner_authorization_sha256": sha(owner_auth),
        "delta_revalidation": {
            "ref": "construction/AES-CB01-2026-12-29/evidence/delta/DELTA-REVALIDATION-RECEIPT.json",
            "sha256": sha(delta_path),
        },
        "changed_paths": changed_paths,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    plan["plan_digest"] = digest(plan)
    plan_path = ROOM / "BASELINE-PATCH-GATE-PLAN.json"
    write_json(plan_path, plan)
    gate_out = EV / "delta" / "BASELINE-PATCH-GATE-RECEIPT.json"
    env = {
        **os.environ,
        "PYTHONPATH": str(AES / "src"),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
    }
    cp = subprocess.run(
        [
            sys.executable, "-B", "-m", "aes", "r23", "baseline-patch-gate",
            "--input", str(plan_path), "--root", str(AES),
            "--out", str(gate_out),
        ],
        cwd=str(WS), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=180,
    )
    (EV / "delta" / "BASELINE-PATCH-GATE-RUN.log").write_text(
        cp.stdout + "\n--- STDERR ---\n" + cp.stderr
        + f"\n--- EXIT {cp.returncode} ---\n",
        encoding="utf-8", newline="\n",
    )
    gate = read_json(gate_out) if gate_out.is_file() else {"ok": False}
    print(json.dumps({
        "ok": bool(delta["ok"] and gate.get("ok")),
        "subject_digest": subject,
        "file_count": file_count,
        "delta_ok": delta["ok"],
        "full_counts": full_counts,
        "negative_matrix_ok": negative_matrix_ok,
        "changed_paths": len(changed_paths),
        "gate_verdict": gate.get("verdict"),
        "gate_errors": gate.get("errors"),
        "second_seat": second_ref,
    }, ensure_ascii=False, indent=2))
    return 0 if delta["ok"] and gate.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
