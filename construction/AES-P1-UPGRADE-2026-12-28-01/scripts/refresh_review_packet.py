"""Refresh the unsigned external-review packet with the frozen P1 subject
bytes and current evidence (construction-side only; never mutates AES)."""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
AES = ROOT / "AES"
CKRS = ROOT / "AES-CKRS" / "plugin-dist" / "ckrs"
PKT = Path(__file__).resolve().parents[1] / "external-review-packet"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def put(src: Path, rel: str) -> None:
    dst = PKT / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(src.read_bytes())


def main() -> int:
    code_map = {
        "src/aes/r23/signing.py": "code/src/aes/r23/signing.py",
        "src/aes/r23/touch_surface.py": "code/src/aes/r23/touch_surface.py",
        "src/aes/r23/residual_ledger.py": "code/src/aes/r23/residual_ledger.py",
        "src/aes/r23/release_gate_pev3.py": "code/src/aes/r23/release_gate_pev3.py",
        "src/aes/r23/consequence_card.py": "code/src/aes/r23/consequence_card.py",
        "src/aes/r23/four_gates.py": "code/src/aes/r23/four_gates.py",
        "src/aes/r23/transition_points.py": "code/src/aes/r23/transition_points.py",
        "src/aes/r23/countersign_sampling.py": "code/src/aes/r23/countersign_sampling.py",
        "src/aes/r23/ambp_r23.py": "code/src/aes/r23/ambp_r23.py",
        "src/aes/r23/budget_calibration.py": "code/src/aes/r23/budget_calibration.py",
        "src/aes/r23/trust_root_slice.py": "code/src/aes/r23/trust_root_slice.py",
        "src/aes/r23/trust_anchors.py": "code/src/aes/r23/trust_anchors.py",
        "src/aes/r23/effect_policy.py": "code/src/aes/r23/effect_policy.py",
        "src/aes/r23/validator.py": "code/src/aes/r23/validator.py",
        "src/aes/r23/run_facade.py": "code/src/aes/r23/run_facade.py",
        "src/aes/r23/policy_defaults.py": "code/src/aes/r23/policy_defaults.py",
        "src/aes/cli.py": "code/src/aes/cli.py",
        "src/aes/loop_audit.py": "code/src/aes/loop_audit.py",
        "src/aes/release_gate_r16.py": "code/src/aes/release_gate_r16.py",
        "bootstrap/run_custody_worker.py": "code/bootstrap/run_custody_worker.py",
    }
    for rel, dst in code_map.items():
        put(AES / rel, dst)
    for p in sorted((AES / "tests").glob("test_pev3_*.py")):
        put(p, "code/tests/" + p.name)
    put(CKRS / "scripts/ckrs_runtime/aikd.py",
        "code/ckrs/scripts/ckrs_runtime/aikd.py")
    put(CKRS / "tests/test_r23_aikd_near_template.py",
        "code/ckrs/tests/test_r23_aikd_near_template.py")
    put(CKRS / "tests/fixtures/aikd_56_capsule_10_content.json",
        "code/ckrs/tests/fixtures/aikd_56_capsule_10_content.json")

    ev_map = {
        "evidence/p1-pev3/P1-CLOSURE.json": "evidence/P1-CLOSURE.json",
        "evidence/p1-pev3/P1-FREEZE-BEFORE-REVIEW.json": "evidence/P1-FREEZE-BEFORE-REVIEW.json",
        "evidence/p1-pev3/TRUST-ROOT-SLICE.json": "evidence/TRUST-ROOT-SLICE.json",
        "evidence/p1-pev3/PREVERIFIED-INSTALL-PACKAGE.json":
            "evidence/PREVERIFIED-INSTALL-PACKAGE.json",
        "evidence/p1-pev3/P1-RESIDUAL-LEDGER-SUMMARY.json":
            "evidence/P1-RESIDUAL-LEDGER-SUMMARY.json",
        "evidence/p1-pev3/BUDGET-CALIBRATION.json": "evidence/BUDGET-CALIBRATION.json",
        "evidence/p1-pev3/EXTERNAL-REVIEW-DELTA.json": "evidence/EXTERNAL-REVIEW-DELTA.json",
        "evidence/p1-pev3/EXTERNAL-REVIEW-DELTA-ROUND1.json":
            "evidence/EXTERNAL-REVIEW-DELTA-ROUND1.json",
        "evidence/p1-pev3/EXTERNAL-REVIEW-DELTA-ROUND2.json":
            "evidence/EXTERNAL-REVIEW-DELTA-ROUND2.json",
        "evidence/p1-pev3/EXTERNAL-REVIEW-DELTA-ROUND3.json":
            "evidence/EXTERNAL-REVIEW-DELTA-ROUND3.json",
        "evidence/p1-pev3/EXTERNAL-REVIEW-DELTA-ROUND4.json":
            "evidence/EXTERNAL-REVIEW-DELTA-ROUND4.json",
        "evidence/p1-pev3/R2-FINDINGS-CLASSIFICATION-COUNTERSIGN.json":
            "evidence/R2-FINDINGS-CLASSIFICATION-COUNTERSIGN.json",
        "evidence/p1-pev3/R-02-R-03-DISPOSITION.json":
            "evidence/R-02-R-03-DISPOSITION.json",
        "evidence/p1-pev3/P0-6-RECLASSIFICATION.json":
            "evidence/P0-6-RECLASSIFICATION.json",
        "evidence/p1-pev3/R23-AIKD-SUPERSESSION.json":
            "evidence/R23-AIKD-SUPERSESSION.json",
        "evidence/p1-pev3/V3-SELFCHECK-RESULTS.json":
            "evidence/V3-SELFCHECK-RESULTS.json",
        "evidence/p1-pev3/TEST-RESULT-SUMMARY.json":
            "evidence/TEST-RESULT-SUMMARY.json",
        "AMBP/governance/RESIDUAL-LEDGER.jsonl": "evidence/RESIDUAL-LEDGER.jsonl",
        "AMBP/governance/RESIDUAL-PREAUTH.json": "evidence/RESIDUAL-PREAUTH.json",
        "AMBP/governance/RESIDUAL-ACTIVE-TRIGGERS.json":
            "evidence/RESIDUAL-ACTIVE-TRIGGERS.json",
        "AMBP/governance/P1-BACKLOG.json": "evidence/P1-BACKLOG.json",
        "AMBP/r23/manifest.json": "evidence/AMBP-r23-manifest.json",
        "AMBP/r23/denominator.json": "evidence/AMBP-r23-denominator.json",
        "AMBP/r23/review/independent-spec-verifier.json":
            "evidence/AMBP-r23-verifier-receipt.json",
        "AMBP/r23/review/independent-spec-verifier.pub":
            "evidence/AMBP-r23-verifier.pub",
        "AMBP/r23/review/independent-spec-verifier.pub.pin":
            "evidence/AMBP-r23-verifier.pub.pin",
        "AMBP/governance/RELEASE-TRUST-STORE.json":
            "evidence/RELEASE-TRUST-STORE.json",
        "AMBP/governance/RELEASE-TRUST-STORE.json.pin":
            "evidence/RELEASE-TRUST-STORE.json.pin",
        "AMBP/governance/VERIFIER-TRUST-STORE.json":
            "evidence/VERIFIER-TRUST-STORE.json",
        "AMBP/governance/VERIFIER-TRUST-STORE.json.pin":
            "evidence/VERIFIER-TRUST-STORE.json.pin",
        "evidence/p1-pev3/AMBP-VALIDATION.json":
            "evidence/AMBP-VALIDATION.json",
    }
    for rel, dst in ev_map.items():
        p = AES / rel
        if p.is_file():
            put(p, dst)
    # External workspace trust anchors are outside the AES repo; snapshot them
    # into the packet for review (they are not part of the package tree).
    anchors = ROOT / "trust-anchors"
    if anchors.is_dir():
        for p in sorted(anchors.rglob("*")):
            if p.is_file() and "ledger-heads" not in p.parts:
                put(p, "evidence/trust-anchors/" + p.relative_to(anchors).as_posix())

    # Current subject digest text + git status.
    closure = json.loads((AES / "evidence/p1-pev3/P1-CLOSURE.json").read_text(encoding="utf-8"))
    (PKT / "subject_digest.txt").write_text(closure["subject_digest"] + "\n", encoding="ascii")

    files = {}
    for p in sorted(PKT.rglob("*")):
        if p.is_file() and p.name != "EVIDENCE-DIGEST.json":
            files[p.relative_to(PKT).as_posix()] = sha(p)
    doc = {
        "schema_version": 1, "kind": "AES_P1_EXTERNAL_REVIEW_EVIDENCE_DIGEST",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "subject_digest": closure["subject_digest"],
        "file_count": len(files), "files": files,
    }
    (PKT / "EVIDENCE-DIGEST.json").write_bytes(
        (json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    print(json.dumps({"files": len(files), "subject_digest": closure["subject_digest"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
