"""Self-explaining CLI examples and stable error-code catalog for P2."""
from __future__ import annotations

from typing import Any

CLAIM_CEILING = "TEST_ENV_ONLY"

ERROR_CATALOG: dict[str, dict[str, Any]] = {
    "BAD_ARGUMENTS": {
        "exit_code": 2, "category": "ARGUMENT",
        "reason": "A required option or value is missing or invalid.",
        "repair": "Run the command with --help and copy the minimal example.",
    },
    "UNSAFE_PATH": {
        "exit_code": 2, "category": "ARGUMENT",
        "reason": "Path is absolute, traverses parents, or escapes the workspace.",
        "repair": "Use a plain relative POSIX-style path inside the workspace.",
    },
    "PRECONDITION_FAILED": {
        "exit_code": 4, "category": "BLOCKED",
        "reason": "A required premise, evidence file, or subject binding is missing.",
        "repair": "Run the prerequisite command shown in the message and retry.",
    },
    "VERIFICATION_FAILED": {
        "exit_code": 3, "category": "DENIED",
        "reason": "A negative/positive predicate or exact reconciliation failed.",
        "repair": "Read the returned errors, fix the subject, and rerun the verifier.",
    },
    "PROTECTED_WRITE_REFUSED": {
        "exit_code": 3, "category": "DENIED",
        "reason": "Validator output targeted a sealed/protected evidence tree.",
        "repair": "Omit --out or write to a non-protected path / temp directory.",
    },
    "INTERNAL_FAILURE": {
        "exit_code": 5, "category": "FAILED",
        "reason": "Unexpected failure while processing a valid request.",
        "repair": "Keep the JSON error and open an RCA record.",
    },
}

P2_COMMANDS: dict[str, dict[str, Any]] = {
    "entry-truth": {
        "summary": "Verify the single workspace current-status indicator.",
        "usage": "aes p2 entry-truth [--workspace-root DIR]",
        "example_argv": ["aes", "p2", "entry-truth"],
        "errors": ["PRECONDITION_FAILED", "VERIFICATION_FAILED"],
    },
    "baseline": {
        "summary": "Build or validate the five-field convergence baseline.",
        "usage": "aes p2 baseline --input MEASUREMENTS.json --source SOURCE --source-receipt RECEIPT --raw-log LOG",
        "example_argv": ["aes", "p2", "baseline", "--input",
                         "construction/AES-P2-UPGRADE-2026-12-29-01/examples/BASELINE-INPUT.json",
                         "--source", "p2-construction",
                         "--source-receipt",
                         "construction/AES-P2-UPGRADE-2026-12-29-01/examples/BASELINE-SOURCE.json",
                         "--raw-log",
                         "construction/AES-P2-UPGRADE-2026-12-29-01/examples/BASELINE-RAW.log"],
        "errors": ["BAD_ARGUMENTS", "UNSAFE_PATH", "VERIFICATION_FAILED"],
    },
    "validate-readonly": {
        "summary": "Run a validator read-only; refusals protect sealed trees.",
        "usage": "aes p2 validate-readonly --root AES --target r23-ambp",
        "example_argv": ["aes", "p2", "validate-readonly", "--root", "AES",
                         "--target", "r23-ambp"],
        "errors": ["BAD_ARGUMENTS", "PROTECTED_WRITE_REFUSED", "VERIFICATION_FAILED"],
    },
    "chore-classify": {
        "summary": "Classify a post-closeout zip/README/hygiene/closeout chore.",
        "usage": "aes p2 chore-classify --kind zip --path evidence/x.zip",
        "example_argv": ["aes", "p2", "chore-classify", "--kind", "zip",
                         "--path", "evidence/example.zip"],
        "errors": ["BAD_ARGUMENTS", "VERIFICATION_FAILED"],
    },
    "claim-verify": {
        "summary": "Strict gate-generated claim verification; handwritten or forged-acceptance claims fail.",
        "usage": "aes p2 claim-verify --doc CLAIM.md --receipts receipts/ [--subject-digest HEX64] [--acceptances DIR]",
        "example_argv": ["aes", "p2", "claim-verify",
                         "--doc", "construction/AES-P2-UPGRADE-2026-12-29-01/examples/CLAIM.md",
                         "--receipts", "construction/AES-P2-UPGRADE-2026-12-29-01/examples/receipts"],
        "expect_ok": False,
        "expected_reason_code": "CLAIM_NOT_GATE_GENERATED",
        "negative_fixture": True,
        "errors": ["BAD_ARGUMENTS", "UNSAFE_PATH", "VERIFICATION_FAILED"],
    },
    "finding-reconcile": {
        "summary": "Exact finding-set/count/disposition reconciliation.",
        "usage": "aes p2 finding-reconcile --lanes LANES.json --register REGISTER.json --declared-count N",
        "example_argv": ["aes", "p2", "finding-reconcile",
                         "--lanes", "construction/AES-P2-UPGRADE-2026-12-29-01/examples/lanes.json",
                         "--register", "construction/AES-P2-UPGRADE-2026-12-29-01/examples/register.json",
                         "--declared-count", "1"],
        "errors": ["BAD_ARGUMENTS", "UNSAFE_PATH", "VERIFICATION_FAILED"],
    },
    "tuned-build": {
        "summary": "Validate the B-line premise and build the candidate AES Tuned package.",
        "usage": "aes p2 tuned-build --bline BLINE.json --model MODEL.json --provider PROVIDER.json --harness HARNESS.json --paired-eval PAIRED.json --rollback ROLLBACK.json --health-caps CAPS [--subject-digest HEX64] --out OUT.json",
        "example_argv": ["aes", "p2", "tuned-build",
                         "--bline", "AES/evidence/p2/BLINE-VALIDATION-CLOSURE.json",
                         "--model", "AES/evidence/p2/MODEL-ENTRY.json",
                         "--provider", "AES/evidence/p2/PROVIDER-PIN.json",
                         "--harness", "AES/evidence/p2/HARNESS-READONLY.json",
                         "--paired-eval", "AES/evidence/p2/PAIRED-EVAL.json",
                         "--rollback", "AES/evidence/p2/ROLLBACK.json",
                         "--reasoning-policy", "AES/evidence/p2/REASONING-POLICY.json",
                         "--policy-caps", "structured_output,reasoning,tool_calls,text",
                         "--task-need", "structured_output,reasoning,tool_calls,text",
                         "--health-caps", "structured_output,reasoning,tool_calls,text",
                         "--out", "construction/AES-P2-UPGRADE-2026-12-29-01/examples/TUNED-OUT.json"],
        "errors": ["BAD_ARGUMENTS", "PRECONDITION_FAILED", "VERIFICATION_FAILED"],
    },
    "u1-channel": {
        "summary": "Report whether the CKRS U1 bridge is acknowledged (never a U1 HIT).",
        "usage": "aes p2 u1-channel [--ckrs-root DIR]",
        "example_argv": ["aes", "p2", "u1-channel", "--ckrs-root", "AES-CKRS"],
        "errors": ["BAD_ARGUMENTS", "PRECONDITION_FAILED"],
    },
    "u1-fetch": {
        "summary": "Safe GET-only allowlisted fetch with SSRF/redirect/size guards.",
        "usage": "aes p2 u1-fetch --url URL --allow-host HOST [--max-bytes N] [--timeout S]",
        "example_argv": ["aes", "p2", "u1-fetch", "--self-test"],
        "errors": ["BAD_ARGUMENTS", "VERIFICATION_FAILED"],
    },
    "lane-slice": {
        "summary": "Build a task-slice lane payload with context hash and least privilege.",
        "usage": "aes p2 lane-slice --input SLICE_INPUT.json --out SLICE.json",
        "example_argv": ["aes", "p2", "lane-slice",
                         "--input", "construction/AES-P2-UPGRADE-2026-12-29-01/examples/SLICE-INPUT.json",
                         "--out", "construction/AES-P2-UPGRADE-2026-12-29-01/examples/SLICE-OUT.json"],
        "errors": ["BAD_ARGUMENTS", "UNSAFE_PATH", "VERIFICATION_FAILED"],
    },
    "lane-measure": {
        "summary": "Measure per-call cached re-read against the 440k baseline.",
        "usage": "aes p2 lane-measure --observations OBS.json --baseline BASELINE-440K.json",
        "example_argv": ["aes", "p2", "lane-measure",
                         "--observations", "construction/AES-P2-UPGRADE-2026-12-29-01/examples/LANE-OBS.json",
                         "--baseline", "construction/AES-P2-UPGRADE-2026-12-29-01/examples/BASELINE-440K.json",
                         "--out", "construction/AES-P2-UPGRADE-2026-12-29-01/examples/LANE-MEASURE.json"],
        "errors": ["BAD_ARGUMENTS", "VERIFICATION_FAILED"],
    },
    "p1-gate": {
        "summary": "Run P1 Wave-1/Wave-2/Budget wiring checks on the current surface.",
        "usage": "aes p2 p1-gate --check all --root AES",
        "example_argv": ["aes", "p2", "p1-gate", "--check", "all", "--root", "AES"],
        "errors": ["BAD_ARGUMENTS", "PRECONDITION_FAILED", "VERIFICATION_FAILED"],
    },
    "breaker-inspect": {
        "summary": "Read the persistent work-order circuit-breaker state and counts.",
        "usage": "aes p2 breaker-inspect --work-order-dir WORK_ORDER",
        "example_argv": ["aes", "p2", "breaker-inspect",
                         "--work-order-dir",
                         "construction/AES-CB01-2026-12-29/examples/WO-NOT-CREATED"],
        "expect_ok": False,
        "expected_reason_code": "BREAKER_FAIL_CLOSED",
        "errors": ["BAD_ARGUMENTS", "PRECONDITION_FAILED"],
    },
    "breaker-record": {
        "summary": "Persist one review round (blocking_id + family fingerprint counts).",
        "usage": "aes p2 breaker-record --work-order-dir WORK_ORDER --round-id ATTEMPT-01 --work-order-id WO --findings FINDINGS.json",
        "example_argv": ["aes", "p2", "breaker-record",
                         "--work-order-dir",
                         "construction/AES-CB01-2026-12-29/examples/WO-CB-EXAMPLE",
                         "--round-id", "EXAMPLE-ROUND", "--work-order-id",
                         "WO-CB-EXAMPLE",
                         "--findings",
                         "construction/AES-CB01-2026-12-29/examples/CB-ROUND.json"],
        "errors": ["BAD_ARGUMENTS", "UNSAFE_PATH", "VERIFICATION_FAILED"],
    },
    "breaker-admit": {
        "summary": "The repair-admission checkpoint; refuses instance repair on trip/fault.",
        "usage": "aes p2 breaker-admit --work-order-dir WORK_ORDER --blocking-id B-05 --finding FINDING.json --strategy-class INSTANCE",
        "example_argv": ["aes", "p2", "breaker-admit",
                         "--work-order-dir",
                         "construction/AES-CB01-2026-12-29/examples/WO-CB-EXAMPLE",
                         "--blocking-id", "B-05", "--finding",
                         "construction/AES-CB01-2026-12-29/examples/CB-FINDING.json",
                         "--strategy-class", "INSTANCE"],
        "errors": ["BAD_ARGUMENTS", "PRECONDITION_FAILED", "VERIFICATION_FAILED"],
    },
    "breaker-unlock": {
        "summary": "Validate deputy ruling + mechanism change + review pass to enter half-open.",
        "usage": "aes p2 breaker-unlock --work-order-dir WORK_ORDER --deputy-ruling RULING.json --mechanism-change CHANGE.json --review-pass REVIEW.json --probe-batch-plan PROBE.json",
        "example_argv": ["aes", "p2", "breaker-unlock",
                         "--work-order-dir",
                         "construction/AES-CB01-2026-12-29/examples/WO-NOT-CREATED",
                         "--deputy-ruling",
                         "construction/AES-CB01-2026-12-29/examples/CB-DEPUTY-RULING.json",
                         "--mechanism-change",
                         "construction/AES-CB01-2026-12-29/examples/CB-MECHANISM-CHANGE.json",
                         "--review-pass",
                         "construction/AES-CB01-2026-12-29/examples/CB-REVIEW-PASS.json",
                         "--probe-batch-plan",
                         "construction/AES-CB01-2026-12-29/examples/CB-PROBE-PLAN.json"],
        "expect_ok": False,
        "expected_reason_code": "BREAKER_STATE_MISSING",
        "errors": ["BAD_ARGUMENTS", "PRECONDITION_FAILED", "VERIFICATION_FAILED"],
    },
    "item-subject": {
        "summary": "Build or diff per-item subject DAG and invalidate stale verdicts.",
        "usage": "aes p2 item-subject --root AES [--out DAG.json]",
        "example_argv": ["aes", "p2", "item-subject", "--root", "AES",
                         "--out", "construction/AES-P2-UPGRADE-2026-12-29-01/examples/ITEM-DAG.json"],
        "errors": ["BAD_ARGUMENTS", "UNSAFE_PATH", "VERIFICATION_FAILED"],
    },
    "examples": {
        "summary": "Emit minimal examples and error-code catalog as Markdown/JSON.",
        "usage": "aes p2 examples [--format md|json]",
        "example_argv": ["aes", "p2", "examples", "--format", "md"],
        "errors": ["BAD_ARGUMENTS"],
    },
}


def error_payload(code: str, detail: str = "") -> dict[str, Any]:
    entry = ERROR_CATALOG.get(code) or ERROR_CATALOG["INTERNAL_FAILURE"]
    return {
        "ok": False,
        "error": {
            "code": code if code in ERROR_CATALOG else "INTERNAL_FAILURE",
            "category": entry["category"],
            "exit_code": entry["exit_code"],
            "reason": entry["reason"],
            "repair": entry["repair"],
            "detail": detail,
        },
        "claim_ceiling": CLAIM_CEILING,
    }


def find_example(query: str) -> dict[str, Any]:
    """Discover an invocation from catalog metadata without reading source."""
    q = str(query or "").strip().lower()
    if q.startswith("aes p2 "):
        q = q[7:]
    for name, spec in P2_COMMANDS.items():
        hay = name + " " + spec["summary"].lower() + " " + spec["usage"].lower()
        if q and q in hay:
            return {
                "ok": True,
                "command": name,
                "example_argv": spec["example_argv"],
                "usage": spec["usage"],
                "errors": spec["errors"],
                "archaeology_turns": 0,
            }
    return {"ok": False, "reason": "COMMAND_NOT_IN_CATALOG", "archaeology_turns": 0}


def render_markdown(top_level_commands: list[str] | None = None) -> str:
    lines = [
        "# AES P2 CLI — Minimal Examples and Error Codes",
        "",
        f"Claim ceiling: `{CLAIM_CEILING}`.",
        "",
        "## Error catalog",
        "",
        "| code | exit | category | reason | repair |",
        "|---|---:|---|---|---|",
    ]
    for code, e in sorted(ERROR_CATALOG.items()):
        lines.append(
            f"| `{code}` | {e['exit_code']} | {e['category']} | {e['reason']} | {e['repair']} |")
    if top_level_commands:
        lines += ["", "## All top-level commands (minimal smoke form)", "",
                  "Every command is self-explaining with `--help`; no source read is required.", ""]
        for cmd in sorted(set(top_level_commands)):
            lines.append(f"- `aes {cmd} --help`")
    lines += ["", "## P2 commands", ""]
    for name, spec in P2_COMMANDS.items():
        argv = spec["example_argv"]
        shown = " ".join(argv)
        lines += [
            f"### `{name}`",
            "",
            spec["summary"],
            "",
            f"- usage: `{spec['usage']}`",
            f"- example: `{shown}`",
            f"- errors: {', '.join('`' + e + '`' for e in spec['errors'])}",
        ]
        if spec.get("expect_ok") is False:
            lines.append(
                "- expected: `ok=false` negative fixture"
                + (f", reason `{spec.get('expected_reason_code')}`"
                   if spec.get("expected_reason_code") else "")
                + " (forged / handwritten claim must be rejected)")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def catalog_error_codes() -> set[str]:
    return {c for spec in P2_COMMANDS.values() for c in spec["errors"]}


__all__ = [
    "ERROR_CATALOG", "P2_COMMANDS", "catalog_error_codes", "error_payload",
    "find_example", "render_markdown",
]
