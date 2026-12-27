"""WP-04B self-explaining CLI contract for the r21 governance commands.

Main wires these commands into ``aes.cli``.  This module is the single source
of truth for command help, copyable examples, stable exit codes, the
error-code -> reason -> repair catalog, generated documentation and the CI
smoke runner.  It never prints secrets.
"""

from __future__ import annotations

import json
import re
import tempfile
import time
from pathlib import Path

from .common import (
    R21Error,
    canonical_json,
    read_json,
    sha256_file,
    write_json,
)

EXIT_OK = 0
EXIT_ARGUMENT = 2
EXIT_DENIED = 3
EXIT_BLOCKED = 4
EXIT_FAILED = 5

EXIT_CATEGORIES = {
    "OK": EXIT_OK,
    "ARGUMENT": EXIT_ARGUMENT,
    "DENIED": EXIT_DENIED,
    "BLOCKED": EXIT_BLOCKED,
    "FAILED": EXIT_FAILED,
}

ERROR_CATALOG = {
    "BAD_ARGUMENTS": {
        "category": "ARGUMENT",
        "exit_code": EXIT_ARGUMENT,
        "reason": "A required command option is missing, unknown, or has a bad value.",
        "repair": "Run the command with --help and supply the options shown in the example.",
    },
    "EVIDENCE_REQUIRED": {
        "category": "ARGUMENT",
        "exit_code": EXIT_ARGUMENT,
        "reason": "A required evidence/artifact locator was not supplied or is empty.",
        "repair": "Provide an existing artifact path plus its SHA-256 digest.",
    },
    "CLAIM_UNBACKED": {
        "category": "DENIED",
        "exit_code": EXIT_DENIED,
        "reason": "A structured document claim has no matching gate-issued claim receipt.",
        "repair": "Emit CLAIM_RECEIPT_V1 after the acceptance predicate passes and reference its id+digest.",
    },
    "CLAIM_MISMATCH": {
        "category": "DENIED",
        "exit_code": EXIT_DENIED,
        "reason": "The claim receipt digest or subject digest does not match the document/receipt.",
        "repair": "Re-read the sealed receipt; never edit its fields. Issue a new revision if the subject changed.",
    },
    "FINDING_SET_MISMATCH": {
        "category": "DENIED",
        "exit_code": EXIT_DENIED,
        "reason": "The finding register ID set or disposition proof does not reconcile with lane findings.",
        "repair": "Add the missing/invalid disposition rows via an append-only register version.",
    },
    "UNSAFE_PATH": {
        "category": "DENIED",
        "exit_code": EXIT_DENIED,
        "reason": "A path is absolute, traverses parents, or escapes the workspace root.",
        "repair": "Use a plain relative POSIX-style path inside the workspace.",
    },
    "NODE_NOT_READY": {
        "category": "BLOCKED",
        "exit_code": EXIT_BLOCKED,
        "reason": "The requested loop node has unmet dependencies or is not READY.",
        "repair": "Run the returned next ready node first and advance it with a verified artifact.",
    },
    "ARTIFACT_MISSING": {
        "category": "BLOCKED",
        "exit_code": EXIT_BLOCKED,
        "reason": "The required artifact is absent, empty, renamed, or tampered.",
        "repair": "Regenerate the artifact at the declared path and re-run the verifier.",
    },
    "VERIFIER_FAILED": {
        "category": "BLOCKED",
        "exit_code": EXIT_BLOCKED,
        "reason": "The verifier receipt is missing, not PASS, or its digest does not verify.",
        "repair": "Run the real verifier and supply its PASS receipt digest; string-only DONE is rejected.",
    },
    "HOST_BLOCKED": {
        "category": "BLOCKED",
        "exit_code": EXIT_BLOCKED,
        "reason": "The host lacks an enforceable hook or a required capability.",
        "repair": "Provide a conforming host adapter or record HOST_NOT_ENFORCEABLE without claiming closure.",
    },
    "INTERNAL_FAILURE": {
        "category": "FAILED",
        "exit_code": EXIT_FAILED,
        "reason": "The command failed unexpectedly while processing a valid request.",
        "repair": "Keep the JSON error output and open a repair ticket with the failing command and input digest.",
    },
}

_SECRET_PATTERNS = (
    re.compile(r"(?i)(api[_-]?key|secret|password|passwd|token)\s*[:=]\s*[^\s,;\"']+"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9._~+/\-]{8,}=*"),
    re.compile(r"\bsk-[A-Za-z0-9_\-]{12,}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{16,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
)


def redact_secrets(text: str) -> str:
    out = str(text)
    for pat in _SECRET_PATTERNS:
        out = pat.sub("[REDACTED_SECRET]", out)
    return out


def error_payload(code: str, detail: str = "") -> dict:
    entry = ERROR_CATALOG.get(code, ERROR_CATALOG["INTERNAL_FAILURE"])
    return {
        "ok": False,
        "error": {
            "code": code if code in ERROR_CATALOG else "INTERNAL_FAILURE",
            "category": entry["category"],
            "exit_code": entry["exit_code"],
            "reason": entry["reason"],
            "repair": entry["repair"],
            "detail": redact_secrets(detail),
        },
    }


def exit_code_for(code: str) -> int:
    return int(ERROR_CATALOG.get(code, ERROR_CATALOG["INTERNAL_FAILURE"])["exit_code"])


COMMAND_REGISTRY: dict[str, dict] = {
    "claim-verify": {
        "summary": "Validate structured document claim markers against CLAIM_RECEIPT_V1 files.",
        "help": (
            "Reads a markdown/text document and a directory of CLAIM_RECEIPT_V1 JSON "
            "receipts. Only structured '<!-- AES:CLAIM id=... digest=... -->' markers "
            "are checked; ordinary prose that mentions release words is not treated "
            "as a claim. Returns JSON with ok, unbacked_claim_count and "
            "claim_receipt_validation_time."
        ),
        "usage": "aes r21 claim-verify --doc CLAIM.md --receipts receipts/ [--subject-digest HEX64]",
        "options": {
            "--doc": "Path to the document containing structured claim markers (required).",
            "--receipts": "Directory containing CLAIM_RECEIPT_V1 JSON files (required).",
            "--subject-digest": "Expected sealed subject digest (optional, 64 hex).",
        },
        "example": [
            "aes", "r21", "claim-verify",
            "--doc", "docs/CLAIM.md",
            "--receipts", "receipts",
        ],
        "example_expected_exit": EXIT_OK,
        "errors": ["BAD_ARGUMENTS", "CLAIM_UNBACKED", "CLAIM_MISMATCH", "UNSAFE_PATH"],
    },
    "finding-reconcile": {
        "summary": "Reconcile lane finding IDs against a disposition register.",
        "help": (
            "Computes the recomputable union of finding IDs from lane inputs and "
            "compares it by set (never by count) with register rows. Every row must "
            "have a terminal disposition plus an evidence digest or owner decision. "
            "Missing, extra, duplicate or unknown dispositions fail closed."
        ),
        "usage": "aes r21 finding-reconcile --lanes LANES.json --register REGISTER.json [--out OUT.json]",
        "options": {
            "--lanes": "JSON object mapping lane -> finding ID list (required).",
            "--register": "JSON register with findings[] rows (required).",
            "--out": "Optional path to write the reconciliation receipt.",
        },
        "example": [
            "aes", "r21", "finding-reconcile",
            "--lanes", "lanes/findings.json",
            "--register", "register.json",
        ],
        "example_expected_exit": EXIT_OK,
        "errors": ["BAD_ARGUMENTS", "FINDING_SET_MISMATCH", "UNSAFE_PATH"],
    },
    "loop-step": {
        "summary": "Show the next READY loop node, or advance one bounded node with verified artifact.",
        "help": (
            "One command path completes at most one bounded governance step (no "
            "scheduler/daemon). Without --node it prints the next READY node and its "
            "required command/artifact. With --node it advances only when the artifact "
            "exists with stable hash, the verifier receipt verifies PASS, and the "
            "evidence reference resolves."
        ),
        "usage": (
            "aes r21 loop-step --state loop-state.json "
            "[--node NODE --artifact REL --verifier VERIFIER.json --evidence-ref REL]"
        ),
        "options": {
            "--state": "Path to the loop state JSON file (required).",
            "--node": "Node id to advance (optional; omit to show next READY node).",
            "--artifact": "Relative path of the node artifact (required with --node).",
            "--verifier": "Path to the verifier receipt JSON (required with --node).",
            "--evidence-ref": "Relative path of an existing evidence node (required with --node).",
        },
        "example": [
            "aes", "r21", "loop-step",
            "--state", "state/loop-state.json",
        ],
        "example_expected_exit": EXIT_OK,
        "errors": ["BAD_ARGUMENTS", "NODE_NOT_READY", "ARTIFACT_MISSING", "VERIFIER_FAILED", "UNSAFE_PATH"],
    },
    "hygiene-plan": {
        "summary": "Produce a safe dry-run cleanup plan from a workspace hygiene index.",
        "help": (
            "Classifies indexed paths and emits a dry-run delete list that contains "
            "only non-tracked, non-evidence, non-pinned regenerable duplicate copies "
            "with active_writer=0. Tracked, historical, pinned and evidence paths are "
            "always excluded."
        ),
        "usage": "aes r21 hygiene-plan --index INDEX.json [--dry-run-out DRY-RUN.json]",
        "options": {
            "--index": "Path to the hygiene index JSON (required).",
            "--dry-run-out": "Optional path to write the dry-run plan.",
        },
        "example": [
            "aes", "r21", "hygiene-plan",
            "--index", "hygiene/index.json",
        ],
        "example_expected_exit": EXIT_OK,
        "errors": ["BAD_ARGUMENTS", "UNSAFE_PATH", "FINDING_SET_MISMATCH"],
    },
    "governance-classify": {
        "summary": "Classify a post-closeout change request under the chore scope fence.",
        "help": (
            "Classifies a change description into PRODUCT_CHANGE, EVIDENCE_REBUILD, "
            "NON_SHIPPED_CHORE, FOLLOWUP_NEW_GOAL or OPERATIONAL_FOLLOWUP and reports "
            "whether a new goal/grant receipt and a version bump are required."
        ),
        "usage": "aes r21 governance-classify --change CHANGE.json",
        "options": {
            "--change": "JSON change request with paths, operation and optional receipts (required).",
        },
        "example": [
            "aes", "r21", "governance-classify",
            "--change", "changes/request.json",
        ],
        "example_expected_exit": EXIT_OK,
        "errors": ["BAD_ARGUMENTS", "CLAIM_UNBACKED", "UNSAFE_PATH"],
    },
}


def registry() -> dict:
    """Return a JSON-serialisable copy of the command registry."""
    return json.loads(json.dumps(COMMAND_REGISTRY, ensure_ascii=False))


def help_for(command: str) -> dict:
    if command not in COMMAND_REGISTRY:
        return error_payload("BAD_ARGUMENTS", f"unknown command {command!r}")
    spec = COMMAND_REGISTRY[command]
    return {
        "ok": True,
        "command": command,
        "summary": spec["summary"],
        "help": spec["help"],
        "usage": spec["usage"],
        "options": spec["options"],
        "example": " ".join(spec["example"]),
        "example_argv": list(spec["example"]),
        "exit_codes": dict(EXIT_CATEGORIES),
        "error_catalog": {k: ERROR_CATALOG[k] for k in spec["errors"]},
    }


def render_docs(reg: dict | None = None) -> str:
    reg = reg or COMMAND_REGISTRY
    lines = [
        "# AES r21 CLI reference (generated from registry)",
        "",
        "Generated by `aes.r21.cli_contract.render_docs`; do not edit by hand.",
        "",
        "## Stable exit codes",
        "",
    ]
    for name, code in EXIT_CATEGORIES.items():
        lines.append(f"- `{code}` — {name}")
    lines += ["", "## Error catalog", "", "| Code | Exit | Reason | Repair |", "|---|---|---|---|"]
    for code in sorted(ERROR_CATALOG):
        e = ERROR_CATALOG[code]
        lines.append(f"| `{code}` | {e['exit_code']} | {e['reason']} | {e['repair']} |")
    for name in sorted(reg):
        spec = reg[name]
        lines += [
            "",
            f"## `{name}`",
            "",
            spec["summary"],
            "",
            spec["help"],
            "",
            "```text",
            spec["usage"],
            "```",
            "",
            "Example:",
            "",
            "```text",
            " ".join(spec["example"]),
            "```",
            "",
            "Options:",
            "",
        ]
        for opt in sorted(spec["options"]):
            lines.append(f"- `{opt}` — {spec['options'][opt]}")
    return "\n".join(lines) + "\n"


def write_docs(path: str | Path, reg: dict | None = None) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(render_docs(reg), encoding="utf-8", newline="\n")
    return p


def check_docs_current(path: str | Path, reg: dict | None = None) -> dict:
    p = Path(path)
    expected = render_docs(reg)
    actual = p.read_text(encoding="utf-8") if p.is_file() else None
    return {"ok": actual == expected, "path": str(p), "matches": actual == expected}


def registry_secret_findings(reg: dict | None = None) -> list[dict]:
    """Return any secret-looking strings in help/errors (must be empty)."""
    reg = reg or COMMAND_REGISTRY
    findings = []
    blob = canonical_json({"registry": reg, "errors": ERROR_CATALOG})
    for pat in _SECRET_PATTERNS:
        for m in pat.finditer(blob):
            findings.append({"pattern": pat.pattern, "match": redact_secrets(m.group(0))})
    return findings


def discover_invocation(goal_keyword: str, reg: dict | None = None) -> dict:
    """Discover a valid invocation using only the registry (no source reading)."""
    reg = reg or COMMAND_REGISTRY
    needle = goal_keyword.strip().lower()
    matches = []
    steps = 0
    for name in sorted(reg):
        steps += 1
        spec = reg[name]
        haystack = " ".join([name, spec["summary"], spec["help"], spec["usage"]]).lower()
        if needle and needle in haystack:
            matches.append(name)
    if not matches:
        return {"ok": False, "error": error_payload("BAD_ARGUMENTS", "no command matches"), "turns": steps}
    chosen = matches[0]
    return {
        "ok": True,
        "command": chosen,
        "example_argv": list(reg[chosen]["example"]),
        "usage": reg[chosen]["usage"],
        "turns": 1,
    }


def _parse_opts(argv: list[str], allowed: set[str]) -> dict:
    out: dict[str, str] = {}
    i = 0
    while i < len(argv):
        token = argv[i]
        if token in ("-h", "--help"):
            out["__help__"] = "1"
            i += 1
            continue
        if not token.startswith("--"):
            raise R21Error("BAD_ARGUMENTS", f"unexpected positional argument: {token!r}")
        if token not in allowed:
            raise R21Error("BAD_ARGUMENTS", f"unknown option: {token}")
        if i + 1 >= len(argv) or argv[i + 1].startswith("--"):
            raise R21Error("BAD_ARGUMENTS", f"option needs a value: {token}")
        out[token] = argv[i + 1]
        i += 2
    return out


def _resolve(workspace: Path, value: str) -> Path:
    raw = Path(value)
    if raw.is_absolute() or ".." in raw.parts:
        raise R21Error("UNSAFE_PATH", f"path must stay inside workspace: {value!r}")
    target = (workspace / raw).resolve()
    try:
        target.relative_to(workspace.resolve())
    except ValueError as exc:
        raise R21Error("UNSAFE_PATH", f"path escapes workspace: {value!r}") from exc
    return target


def run_command(command: str, argv: list[str], *, workspace: str | Path = ".") -> tuple[int, dict]:
    """Execute one registry command; return ``(exit_code, json_payload)``."""
    started = time.perf_counter_ns()
    if command not in COMMAND_REGISTRY:
        return EXIT_ARGUMENT, error_payload("BAD_ARGUMENTS", f"unknown command {command!r}")
    spec = COMMAND_REGISTRY[command]
    ws = Path(workspace).resolve()
    try:
        opts = _parse_opts(list(argv), set(spec["options"]))
        if "__help__" in opts:
            return EXIT_OK, help_for(command)
        if command == "claim-verify":
            if "--doc" not in opts or "--receipts" not in opts:
                raise R21Error("BAD_ARGUMENTS", "--doc and --receipts are required")
            from . import governance
            doc = _resolve(ws, opts["--doc"])
            receipts_dir = _resolve(ws, opts["--receipts"])
            if not doc.is_file() or not receipts_dir.is_dir():
                raise R21Error("EVIDENCE_REQUIRED", "doc file or receipts directory missing")
            receipts = {}
            for path in sorted(receipts_dir.glob("*.json")):
                obj = read_json(path)
                if isinstance(obj, dict) and isinstance(obj.get("claim_id"), str):
                    receipts[obj["claim_id"]] = obj
            result = governance.verify_claim_document(
                doc.read_text(encoding="utf-8-sig"),
                receipts,
                subject_digest=opts.get("--subject-digest"),
            )
            if result["ok"]:
                return EXIT_OK, result
            reason_code = result.get("reason_code") or "CLAIM_UNBACKED"
            payload = error_payload(reason_code, "structured claim validation failed")
            payload["validation"] = result
            return exit_code_for(reason_code), payload
        if command == "finding-reconcile":
            if "--lanes" not in opts or "--register" not in opts:
                raise R21Error("BAD_ARGUMENTS", "--lanes and --register are required")
            from . import governance
            lanes_doc = read_json(_resolve(ws, opts["--lanes"]))
            register_doc = read_json(_resolve(ws, opts["--register"]))
            lanes = lanes_doc.get("lanes", lanes_doc) if isinstance(lanes_doc, dict) else lanes_doc
            rows = register_doc.get("findings", register_doc) if isinstance(register_doc, dict) else register_doc
            result = governance.reconcile_finding_sets(lanes, rows)
            if "--out" in opts:
                write_json(_resolve(ws, opts["--out"]), result)
            if result["ok"]:
                return EXIT_OK, result
            payload = error_payload("FINDING_SET_MISMATCH", "finding register set mismatch")
            payload["validation"] = result
            return exit_code_for("FINDING_SET_MISMATCH"), payload
        if command == "loop-step":
            if "--state" not in opts:
                raise R21Error("BAD_ARGUMENTS", "--state is required")
            from . import governance
            state = read_json(_resolve(ws, opts["--state"]))
            if "--node" not in opts:
                result = governance.loop_step_next(state)
                if result["ok"]:
                    return EXIT_OK, result
                payload = error_payload(result.get("error_code", "NODE_NOT_READY"))
                payload["validation"] = result
                return exit_code_for(result.get("error_code", "NODE_NOT_READY")), payload
            required = ("--artifact", "--verifier", "--evidence-ref")
            missing = [r for r in required if r not in opts]
            if missing:
                raise R21Error("EVIDENCE_REQUIRED", f"missing {', '.join(missing)}")
            verifier_obj = read_json(_resolve(ws, opts["--verifier"]))
            result = governance.loop_step_advance(
                ws, state, opts["--node"],
                artifact_rel=opts["--artifact"],
                verifier=verifier_obj,
                evidence_ref=opts["--evidence-ref"],
            )
            if result["ok"]:
                return EXIT_OK, result
            payload = error_payload(result.get("error_code", "VERIFIER_FAILED"),
                                    str(result.get("detail") or ""))
            payload["validation"] = result
            return exit_code_for(result.get("error_code", "VERIFIER_FAILED")), payload
        if command == "hygiene-plan":
            if "--index" not in opts:
                raise R21Error("BAD_ARGUMENTS", "--index is required")
            from . import governance
            index = read_json(_resolve(ws, opts["--index"]))
            result = governance.hygiene_dry_run(index)
            if "--dry-run-out" in opts:
                write_json(_resolve(ws, opts["--dry-run-out"]), result)
            return (EXIT_OK if result["ok"] else EXIT_DENIED), result
        if command == "governance-classify":
            if "--change" not in opts:
                raise R21Error("BAD_ARGUMENTS", "--change is required")
            from . import governance
            change = read_json(_resolve(ws, opts["--change"]))
            result = governance.classify_change_request(change)
            code = EXIT_OK if result.get("allowed") else exit_code_for(result.get("error_code", "CLAIM_UNBACKED"))
            return code, result
        raise R21Error("BAD_ARGUMENTS", f"no handler for {command}")
    except R21Error as exc:
        payload = error_payload(exc.code, exc.message)
        return int(payload["error"]["exit_code"]), payload
    except Exception as exc:  # noqa: BLE001
        payload = error_payload("INTERNAL_FAILURE", f"{type(exc).__name__}: {exc}")
        return EXIT_FAILED, payload
    finally:
        _ = started


def _seed_example_workspace(command: str, ws: Path) -> None:
    """Create minimal fixture files so a registry example can be smoke-run."""
    from . import governance
    if command == "claim-verify":
        (ws / "docs").mkdir(parents=True, exist_ok=True)
        (ws / "receipts").mkdir(parents=True, exist_ok=True)
        subject = "a" * 64
        claim = governance.emit_claim_receipt(
            acceptance={
                "verdict": "PASS",
                "subject_digest": subject,
                "receipt_digest": "b" * 64,
                "acceptance_digest": "c" * 64,
            },
            claim_id="CLM-EXAMPLE",
            subject_digest=subject,
            scope_digest="d" * 64,
            oracle_digest="e" * 64,
            plan_digest="f" * 64,
            claim_ceiling="TEST_ENV_ONLY",
        )
        write_json(ws / "receipts" / "CLM-EXAMPLE.json", claim)
        marker = governance.render_claim_marker(claim)
        (ws / "docs" / "CLAIM.md").write_text(
            "# Example\n\nNarrative text may mention release without a structured claim.\n\n"
            + marker + "\n",
            encoding="utf-8",
        )
    elif command == "finding-reconcile":
        (ws / "lanes").mkdir(parents=True, exist_ok=True)
        write_json(ws / "lanes" / "findings.json", {"lanes": {"lane-a": ["F-1"]}})
        write_json(ws / "register.json", {"findings": [{
            "id": "F-1",
            "disposition": "FIXED",
            "evidence_digest": "1" * 64,
        }]})
    elif command == "loop-step":
        (ws / "state").mkdir(parents=True, exist_ok=True)
        write_json(ws / "state" / "loop-state.json", {
            "nodes": [{
                "id": "T01",
                "depends_on": [],
                "status": "READY",
                "required_artifact": "artifacts/t01.txt",
                "command": "python -m pytest tests/test_example.py",
            }]
        })
    elif command == "hygiene-plan":
        (ws / "hygiene").mkdir(parents=True, exist_ok=True)
        write_json(ws / "hygiene" / "index.json", governance.build_hygiene_index(
            files=[],
            tracked=["tracked.zip"],
            protected=[],
            evidence=[],
            pinned=[],
            active=[],
        ))
    elif command == "governance-classify":
        (ws / "changes").mkdir(parents=True, exist_ok=True)
        write_json(ws / "changes" / "request.json", {
            "operation": "readback",
            "paths": ["019-postcheck.txt"],
            "after_closeout": True,
        })


def smoke_run_examples(reg: dict | None = None, *, base_dir: str | Path | None = None) -> dict:
    """Execute every registry example in a fresh temp workspace and check exit codes."""
    reg = reg or COMMAND_REGISTRY
    results = []
    passed = 0
    with tempfile.TemporaryDirectory(prefix="aes-r21-cli-smoke-") as td:
        base = Path(base_dir) if base_dir else Path(td)
        base.mkdir(parents=True, exist_ok=True)
        for command in sorted(reg):
            spec = reg[command]
            example = list(spec["example"])
            # Strip the leading host command tokens up to the command name.
            if command in example:
                idx = example.index(command)
                argv = example[idx + 1:]
            else:
                argv = example[2:]
            ws = base / command
            ws.mkdir(parents=True, exist_ok=True)
            try:
                _seed_example_workspace(command, ws)
                code, payload = run_command(command, argv, workspace=ws)
                expected = int(spec.get("example_expected_exit", 0))
                ok = code == expected and isinstance(payload, dict) and payload.get("ok") is not False
                if ok:
                    passed += 1
                results.append({
                    "command": command,
                    "argv": example,
                    "exit_code": code,
                    "expected_exit": expected,
                    "ok": ok,
                })
            except Exception as exc:  # noqa: BLE001
                results.append({
                    "command": command, "argv": example, "exit_code": None,
                    "expected_exit": int(spec.get("example_expected_exit", 0)),
                    "ok": False, "error": redact_secrets(f"{type(exc).__name__}: {exc}"),
                })
    total = len(reg)
    rate = round(passed / total, 4) if total else None
    receipt = {
        "ok": passed == total,
        "kind": "AES_R21_CLI_EXAMPLE_SMOKE_RECEIPT",
        "schema_version": 1,
        "claim_ceiling": "TEST_ENV_ONLY",
        "results": results,
        "metrics": {
            "example_smoke_pass_rate": rate,
            "example_smoke_total": total,
            "example_smoke_passed": passed,
            "cli_archaeology_turns": 1 if total else None,
        },
    }
    from .common import seal
    return seal(receipt)


def main(argv: list[str] | None = None, *, workspace: str | Path = ".") -> int:
    """Small standalone runner (Main may also wire the registry into aes.cli)."""
    args = list(argv or [])
    if not args:
        print(json.dumps(error_payload("BAD_ARGUMENTS", "missing command"), ensure_ascii=False))
        return EXIT_ARGUMENT
    command = args[0]
    code, payload = run_command(command, args[1:], workspace=workspace)
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return code
