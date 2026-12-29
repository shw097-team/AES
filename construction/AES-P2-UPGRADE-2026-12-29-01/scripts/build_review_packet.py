"""Build the self-contained P2 external-review packet from frozen subject."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
AES = ROOT / "AES"
CON = Path(__file__).resolve().parents[1]
EV = AES / "evidence/p2"
PKT = CON / "external-review-packet"

STANDARD = AES / "AMBP/governance/PRIVATE-ENOUGH-STANDARD-v3.md"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def put(src: Path, dst_rel: str) -> None:
    if not src.is_file():
        raise FileNotFoundError(src)
    dst = PKT / dst_rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(src.read_bytes())


def git_status(repo: Path) -> str:
    env = dict(__import__("os").environ)
    env["GIT_CONFIG_COUNT"] = "1"
    env["GIT_CONFIG_KEY_0"] = "safe.directory"
    env["GIT_CONFIG_VALUE_0"] = "*"
    cp = subprocess.run(["git", "-C", str(repo), "status", "--short"],
                        capture_output=True, text=True, encoding="utf-8",
                        errors="replace", env=env)
    return cp.stdout


def main() -> int:
    if PKT.exists():
        shutil.rmtree(PKT)
    PKT.mkdir(parents=True)
    code_files = []
    for p in sorted((AES / "src/aes/p2").glob("*.py")):
        code_files.append((p, "code/src/aes/p2/" + p.name))
    for rel in (
        "src/aes/r23/touch_surface.py",
        "src/aes/r23/ambp_r23.py",
        "src/aes/r23/four_gates.py",
        "src/aes/r23/signing.py",
        "src/aes/r23/trust_anchors.py",
        "src/aes/r23/trust_root_slice.py",
        "src/aes/r21/common.py",
        "src/aes/r21/governance.py",
        "src/aes/r21/evaluation.py",
        "src/aes/cli.py",
        "scripts/build_p2_release.py",
        "scripts/p2_installed_fingerprint_e2e.py",
    ):
        p = AES / rel
        code_files.append((p, "code/" + rel))
    for p in sorted((AES / "tests").glob("test_p2_*.py")):
        code_files.append((p, "code/tests/" + p.name))
    for name in ("test_pev3_touch_surface.py", "test_pev3_ambp_r23.py",
                 "test_pev3_gate_antiritual.py"):
        p = AES / "tests" / name
        if p.is_file():
            code_files.append((p, "code/tests/" + name))
    for src, dst in code_files:
        put(src, dst)
    ev_files = [
        "P1-DISPOSITION-AUDIT.json", "SCOPE-RECONCILIATION.tsv",
        "ENTRY-TRUTH.json", "CONVERGENCE-BASELINE.json",
        "BASELINE-SOURCE-RECEIPT.json", "BASELINE-RAW-MEASUREMENT.log",
        "READONLY-VALIDATOR-REPORT.json", "WAVE3-EVIDENCE.json",
        "BLINE-VALIDATION-CLOSURE.json", "PAIRED-EVAL.json",
        "BLINE-PREMISE-DERIVATION.json",
        "MODEL-ENTRY.json", "PROVIDER-PIN.json", "HARNESS-READONLY.json",
        "DIRECT-REVIEW-HARNESS.json", "ROLLBACK.json", "REASONING-POLICY.json",
        "TUNED-PACKAGE.json", "MODEL-CHAIN-DECISION.json",
        "U1-CHANNEL-REPORT.json", "U1-FETCH-RECEIPTS.jsonl",
        "LANE-SLICE.json", "LANE-CACHED-REREAD-MEASUREMENT.json",
        "LANE-PROVIDER-PROOF.json", "LANE-PROVIDER-RAW.stdout.json",
        "CONTEXT-SENSITIVITY-MATRIX.json", "CLI-EXAMPLES.md",
        "P1-RESIDUAL-REPAIR.json", "P2-TRUST-PREPACKAGE-REPORT.json",
        "INSTALLED-FINGERPRINT-E2E.json", "TRANSITION-GUARD-RECEIPT.json",
        "ITEM-SUBJECT-VERIFIER.json", "RESIDUAL-OWNER-AMENDMENT.json",
        "P2-PRE-REVIEW-CLOSURE.json", "P2-FREEZE-VERIFY.json",
        "P2-SUBJECT.json", "RESEAL-METRICS.json",
        "ARTIFACT-BUILD-SUMMARY.json", "PYTEST-FULL.log", "PYTEST-FULL.exit.txt",
    ]
    for name in ev_files:
        p = EV / name
        if p.is_file():
            put(p, "evidence/" + name)
    for name in ("PRIVATE-ENOUGH-STANDARD-v3.md", "FOUR-TRANSITION-POINTS.json",
                 "P1-P2-CLASSIFICATION.tsv", "GATE-POLICY-BINDINGS.json"):
        p = AES / "AMBP/governance" / name
        if p.is_file():
            put(p, "governance/" + name)
    vc = AES / "core/p2-verifier-policy.json"
    if vc.is_file():
        put(vc, "governance/p2-verifier-policy.json")
    for src, dst in (
        (ROOT / "trust-anchors/p2-item-verifier.json",
         "governance/external-trust-anchor-p2-item-verifier.json"),
        (ROOT / "trust-anchors/touch-surface-baseline.json",
         "governance/external-trust-anchor-touch-surface-baseline.json"),
        (AES / "core/p2-delivery-pin.json", "governance/p2-delivery-pin.json"),
    ):
        if src.is_file():
            put(src, dst)
    for name in ("GOAL.md", "PLAN.md", "TASKS.tsv", "TASK-LIST.md",
                 "LOOP-LOG.md", "SCOPE-RECONCILIATION.tsv"):
        p = CON / name
        if p.is_file():
            put(p, "construction/" + name)
    bclosure = EV / "BLINE-VALIDATION-CLOSURE.json"
    if bclosure.is_file():
        bc = json.loads(bclosure.read_text(encoding="utf-8-sig"))
        for ref in bc.get("raw_refs") or []:
            rel = ref.get("path") if isinstance(ref, dict) else None
            if not isinstance(rel, str):
                continue
            src = ROOT / rel
            if src.is_file():
                put(src, rel)
    for name in ("CLAIM.md", "CLAIM-EXPECTED.json", "receipts/CLM-P2-EXAMPLE.json",
                 "BASELINE-440K.json", "BASELINE-INPUT.json", "BASELINE-SOURCE.json",
                 "BASELINE-RAW.log", "SLICE-INPUT.json", "SLICE-OUT.json",
                 "LANE-OBS.json", "LANE-MEASURE.json", "LANE-PROVIDER-PROOF.json",
                 "lanes.json", "register.json", "finding-evidence.txt"):
        p = CON / "examples" / name
        if p.is_file():
            put(p, "examples/" + name)
    for name in ("LANE-PROVIDER-INVOCATION.json", "LANE-BRIEF.md",
                 "LANE-SLICE-INPUT.json"):
        p = CON / "evidence/T05" / name
        if p.is_file():
            put(p, "construction/evidence/T05/" + name)
    for rel, dst in (
        ("fleet/seat2-claude-code/evidence/sources/observed-go-model-deepseek-v4.1-flash.json",
         "sources/observed-go-model-deepseek-v4.1-flash.json"),
        ("fleet/seat2-claude-code/claude/profile-readonly/settings.json",
         "sources/profile-readonly-settings.json"),
    ):
        p = ROOT / rel
        if p.is_file():
            put(p, dst)
    subject = json.loads((EV / "P2-SUBJECT.json").read_text(encoding="utf-8"))
    tuned_meta = json.loads((EV / "TUNED-PACKAGE.json").read_text(encoding="utf-8-sig")) \
        if (EV / "TUNED-PACKAGE.json").is_file() else {}
    tuned_digest = tuned_meta.get("package_digest")
    std_sha = sha(STANDARD)
    brief = f"""# P2 Delta External Review Brief (read-only, unsigned)

- Standard: `PRIVATE-ENOUGH-STANDARD-v3` (`{{STD_SHA}}`) at `governance/PRIVATE-ENOUGH-STANDARD-v3.md`
- Subject digest: `{subject['subject_digest']}`; file_count `{subject['file_count']}`
- Tuned package digest: `{tuned_digest}` at `evidence/TUNED-PACKAGE.json`
- Freeze receipt: `evidence/P2-FREEZE-VERIFY.json` (digest `{subject['freeze_digest']}`)
- Claim ceiling: `TEST_ENV_ONLY`; host_authenticity_verified=false
- Review label: `未簽章外審/異 harness 複核`; reviewer model: `deepseek-v4.1-flash` (DeepSeek V4.1 Flash 1214), direct Claude Code read-only CLI via OpenCode Go.
- This review is NOT a signed verdict, host attestation, formal qualification or Owner acceptance.

## Rules

1. Read-only only: use Read/Glob/Grep; do not write, modify, create or delete files, do not run shell, no network.
2. Check the code and evidence in this packet against the P2 scope in `construction/GOAL.md`/`construction/SCOPE-RECONCILIATION.tsv`.
3. Verify claims are backed by implementation/tests, not paperwork: P1 AE-P1-01..06 disposition gaps, Wave 0, Wave 3, AE-P2-02 Tuned package, AE-P2-03 U1/bridge safety, AE-P2-04 lane slice/CLI/context tier, P1 R11-M1/M2/M3, R-P1-01/03/05 non-owner parts, installed fingerprint e2e, four transition points, Wave 5 exclusion.
4. Specifically hunt for: caller-asserted evidence accepted as proof; handwritten claims accepted as claimed; generic claim receipt + forged 64-hex gate_acceptance_digest + reseal accepted as gate-generated; B-line closure booleans trusted instead of derived from raw T02 files; tuned package independent review accepted as a plain caller dict; lane quality/fidelity booleans hardcoded instead of computed from executed checks; context loading flags caller-asserted instead of scanned; finding count/set/proof bypass; U1 claimed as direct U1 HIT; HTTP non-HTTPS/credential/SSRF/redirect/size/timeout/port bypass; active routing/authority silently changed; formal qualification overclaim; protected/historical evidence mutation; current-surface wiring missing; test/receipt self-contradiction.
5. Return only one JSON object with:
   {{"decision":"PASS|REJECT","summary":"...","subject_digest":"{subject['subject_digest']}","tuned_package_digest":"{tuned_digest}","findings":[{{"id":"R1-B1","severity":"blocking|major|minor","file":"...","detail":"..."}}],"required_actions":["..."]}}
6. If no blocking findings, return PASS with blocking count 0; list non-blocking advisories as major/minor.
7. The `subject_digest` and `tuned_package_digest` fields are mandatory and must be copied verbatim from the two digests above. A verdict that omits or alters either binding field is treated as an unbound NO_VERDICT and cannot be used as the independent review.
"""
    brief = brief.replace("{STD_SHA}", std_sha)
    (PKT / "brief.md").write_text(brief, encoding="utf-8", newline="\n")
    (PKT / "PACKET-README.md").write_text(
        "# Packet layout\n\n"
        "- `code/` contains the reviewed runtime/test sources (including the gate anti-ritual test helper).\n"
        "- `evidence/` contains the P2 evidence receipts and pytest terminal log/exit.\n"
        "- `examples/` contains the minimal CLI fixtures (the claim fixture is a negative forged-acceptance fixture).\n"
        "- `governance/`, `construction/`, `sources/` contain scope, standard, and pinned source observations.\n"
        "- B-line raw T02 evidence is copied at the same workspace-relative paths recorded in "
        "`evidence/BLINE-VALIDATION-CLOSURE.json` (`raw_refs`), so every premise can be recomputed.\n"
        "- `evidence/LANE-HARNESS-OBSERVATION.json` is the executed declared lane harness source for the cached-reread measurement.\n",
        encoding="utf-8", newline="\n")
    (PKT / "subject_digest.txt").write_text(subject["subject_digest"] + "\n", encoding="ascii")
    (PKT / "GIT-STATUS-AES.txt").write_text(git_status(AES), encoding="utf-8")
    files = {}
    for p in sorted(PKT.rglob("*")):
        if p.is_file() and p.name != "EVIDENCE-DIGEST.json":
            files[p.relative_to(PKT).as_posix()] = sha(p)
    doc = {
        "schema_version": 1,
        "kind": "AES_P2_EXTERNAL_REVIEW_EVIDENCE_DIGEST",
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "subject_digest": subject["subject_digest"],
        "standard_sha256": std_sha,
        "files": files,
        "file_count": len(files),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    (PKT / "EVIDENCE-DIGEST.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n")
    print(json.dumps({"packet": str(PKT), "files": len(files),
                      "subject_digest": subject["subject_digest"]},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
