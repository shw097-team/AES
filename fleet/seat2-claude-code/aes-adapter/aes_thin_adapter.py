#!/usr/bin/env python3
"""Seat 2 (Claude Code) thin adapter for the stable AES 1.1.2 read-only mount.

Stdlib only, Python 3.12, stdlib ``argparse``; every command prints machine
JSON (or the stable AES CLI's own JSON) on stdout.

Commands
--------
``verify``   Recompute the four pinned tree hashes and plugin.json name/version
             checks against ``pins.json``; fail closed (exit 1) on any
             mismatch, extra file or missing file.
``version``  Verify pins, then run stable ``aes_cli.py version`` with the
             mount as the child-runtime root; re-verify the mount afterwards.
``doctor``   Verify pins, then run stable ``aes_cli.py doctor --root
             <mount>/aes/runtime --ckrs-root <mount>/ckrs``; re-verify after.
``run``      Read-only-ish passthrough restricted to an explicit allowlist
             (version, doctor, profile, policy, intent-verify, handoff-verify,
             host-probe).  Mutating AES commands are not exposed.

Boundaries
----------
* Stable sealed bundle only (AES/gpt-upgrade-2026-12-26-v112).  Candidate/r23
  builds and the drifted global Codex plugin cache are never used.
* The mount is treated as read-only: the child runs with ``-B``,
  ``PYTHONDONTWRITEBYTECODE=1`` and ``PYTHONUTF8=1``; after every CLI
  invocation the mount is re-hashed and any mutation fails the command.
* ``claim_ceiling`` is always ``TEST_ENV_ONLY`` and
  ``host_authenticity_verified`` is always ``false``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ADAPTER_NAME = "aes_thin_adapter"
ADAPTER_VERSION = "1.0.0"
SEAT_ID = "seat2-claude-code"
MODE = "STABLE_THIN_ADAPTER_READ_ONLY_MOUNT"
CLAIM_CEILING = "TEST_ENV_ONLY"
HOST_AUTHENTICITY_VERIFIED = False

ADAPTER_DIR = Path(__file__).resolve().parent
SEAT_ROOT = ADAPTER_DIR.parent
PINS_PATH = ADAPTER_DIR / "pins.json"

# Read-only-ish commands that ``run`` may pass through to the stable AES CLI.
# ``policy`` is part of the requested allowlist; the stable 1.1.2 CLI does not
# define it and answers BAD_ARGUMENTS (exit 2) - it is never mutated into
# something else.  ``profile`` defaults to its ``show`` subcommand.
ALLOWED_RUN_COMMANDS = (
    "version",
    "doctor",
    "profile",
    "policy",
    "intent-verify",
    "handoff-verify",
    "host-probe",
)

# Flags whose value must never point inside the read-only mount when using ``run``.
WRITE_TARGET_FLAGS = ("--out", "--state")

CLI_TIMEOUT_SECONDS = 300


class AdapterError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _print_json(obj) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")
    sys.stdout.flush()


def tree_mapping(root: Path) -> dict[str, str]:
    """Mapping relative POSIX path -> sha256(raw bytes) for every file."""
    return {
        f.relative_to(root).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
        for f in sorted(root.rglob("*"))
        if f.is_file()
    }


def canonical_tree_hash(mapping: dict[str, str]) -> str:
    """Exact algorithm from install_codex_aes112.py."""
    payload = json.dumps(mapping, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(payload).hexdigest()


def load_pins() -> dict:
    if not PINS_PATH.is_file():
        raise AdapterError("PINS_MISSING", f"pins.json not found: {PINS_PATH}")
    try:
        pins = json.loads(PINS_PATH.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise AdapterError("PINS_INVALID", f"pins.json unreadable: {exc}") from exc
    if not isinstance(pins, dict) or pins.get("kind") != "AES_THIN_ADAPTER_PINS":
        raise AdapterError("PINS_INVALID", "pins.json kind must be AES_THIN_ADAPTER_PINS")
    comps = pins.get("components")
    if not isinstance(comps, list) or not comps:
        raise AdapterError("PINS_INVALID", "pins.json components missing")
    for comp in comps:
        for key in ("name", "version", "files", "tree_canonical_sha256", "mount_relpath", "plugin_json_relpath"):
            if key not in comp:
                raise AdapterError("PINS_INVALID", f"component missing key {key}: {comp!r}")
    for key in ("root_relative_to_seat", "aes_cli_relpath", "aes_runtime_root_relpath", "ckrs_root_relpath", "pa_ases_root_relpath"):
        if key not in (pins.get("mount") or {}):
            raise AdapterError("PINS_INVALID", f"pins.json mount.{key} missing")
    return pins


def get_mount_root(pins: dict) -> Path:
    return (SEAT_ROOT / pins["mount"]["root_relative_to_seat"]).resolve()


def _error_doc(stage: str, code: str, message: str, **extra) -> dict:
    doc = {
        "schema_version": 1,
        "kind": "AES_THIN_ADAPTER_ERROR",
        "ok": False,
        "adapter": ADAPTER_NAME,
        "adapter_version": ADAPTER_VERSION,
        "created_at_utc": _utc_now(),
        "seat_id": SEAT_ID,
        "mode": MODE,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": HOST_AUTHENTICITY_VERIFIED,
        "stage": stage,
        "error": {"code": code, "message": message},
    }
    doc.update(extra)
    return doc


def verify_mount(pins: dict) -> dict:
    """Recompute all pinned tree hashes and metadata checks.  Never writes."""
    mount_root = get_mount_root(pins)
    errors: list[str] = []
    rows: list[dict] = []
    expected_names = [c["name"] for c in pins["components"]]
    unexpected_top: list[str] = []
    if not mount_root.is_dir():
        errors.append(f"mount root missing: {mount_root}")
    else:
        top_entries = sorted(p.name for p in mount_root.iterdir())
        unexpected_top = [n for n in top_entries if n not in expected_names]
        if unexpected_top:
            errors.append(f"unexpected top-level entries in mount root: {unexpected_top}")

    all_ok = not errors
    for comp in pins["components"]:
        comp_root = mount_root / comp["mount_relpath"]
        row = {
            "name": comp["name"],
            "expected_version": comp["version"],
            "observed_version": None,
            "expected_files": comp["files"],
            "observed_files": 0,
            "file_count_delta": -int(comp["files"]),
            "expected_tree_canonical_sha256": comp["tree_canonical_sha256"],
            "observed_tree_canonical_sha256": None,
            "plugin_json_relpath": comp["plugin_json_relpath"],
            "plugin_json_name": None,
            "plugin_json_version": None,
            "pycache_present": False,
            "mount_path": str(comp_root),
            "errors": [],
            "match": False,
        }
        if not comp_root.is_dir():
            row["errors"].append(f"component root missing: {comp_root}")
            all_ok = False
            rows.append(row)
            continue

        mapping = tree_mapping(comp_root)
        observed_digest = canonical_tree_hash(mapping)
        row["observed_tree_canonical_sha256"] = observed_digest
        row["observed_files"] = len(mapping)
        row["file_count_delta"] = len(mapping) - int(comp["files"])
        row["pycache_present"] = any(
            ("__pycache__" in Path(rel).parts) or rel.endswith((".pyc", ".pyo"))
            for rel in mapping
        )
        if row["pycache_present"]:
            row["errors"].append("bytecode cache artifacts present in mount component")
        if len(mapping) != int(comp["files"]):
            row["errors"].append(
                f"file count mismatch: expected {comp['files']} observed {len(mapping)}"
            )
        if observed_digest != comp["tree_canonical_sha256"]:
            row["errors"].append("tree_canonical_sha256 mismatch (content or file set differs)")

        pj = comp_root / comp["plugin_json_relpath"]
        if not pj.is_file():
            row["errors"].append(f"plugin.json missing: {pj}")
        else:
            try:
                meta = json.loads(pj.read_text(encoding="utf-8-sig"))
            except Exception as exc:  # noqa: BLE001
                meta = None
                row["errors"].append(f"plugin.json unreadable: {exc}")
            if isinstance(meta, dict):
                row["plugin_json_name"] = meta.get("name")
                row["plugin_json_version"] = meta.get("version")
                row["observed_version"] = meta.get("version")
                if meta.get("name") != comp["name"]:
                    row["errors"].append(
                        f"plugin.json name mismatch: expected {comp['name']!r} observed {meta.get('name')!r}"
                    )
                if meta.get("version") != comp["version"]:
                    row["errors"].append(
                        f"plugin.json version mismatch: expected {comp['version']!r} observed {meta.get('version')!r}"
                    )
            elif meta is not None:
                row["errors"].append("plugin.json is not a JSON object")

        row["match"] = not row["errors"]
        all_ok = all_ok and row["match"]
        rows.append(row)

    return {
        "schema_version": 1,
        "kind": "AES_THIN_ADAPTER_VERIFY",
        "adapter": ADAPTER_NAME,
        "adapter_version": ADAPTER_VERSION,
        "created_at_utc": _utc_now(),
        "seat_id": SEAT_ID,
        "mode": MODE,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": HOST_AUTHENTICITY_VERIFIED,
        "stable_only": True,
        "candidate_excluded": True,
        "mount_root": str(mount_root),
        "pins_path": str(PINS_PATH),
        "pins_sha256": _sha256_file(PINS_PATH) if PINS_PATH.is_file() else None,
        "stable_release": pins.get("stable_release"),
        "expected_total_files": sum(int(c["files"]) for c in pins["components"]),
        "observed_total_files": sum(int(r["observed_files"]) for r in rows),
        "unexpected_top_level_entries": unexpected_top,
        "components": rows,
        "errors": errors,
        "ok": bool(all_ok),
    }


def build_child_env(pins: dict, mount_root: Path) -> dict[str, str]:
    """Environment for the stable AES CLI child process, pinned to the mount."""
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    # Drop fallback root aliases so resolution cannot wander to another tree.
    for name in ("CKRS_PLUGIN_ROOT", "CKRS_HOME", "PA_ASES_ROOT", "PA_ASES_HOME"):
        env.pop(name, None)
    # Drop ambient PYTHONPATH so imports resolve only from the stable mount.
    env.pop("PYTHONPATH", None)
    env["AES_CKRS_ROOT"] = str(mount_root / pins["mount"]["ckrs_root_relpath"])
    env["AES_PA_ASES_ROOT"] = str(mount_root / pins["mount"]["pa_ases_root_relpath"])
    return env


def doctor_args(pins: dict, mount_root: Path) -> list[str]:
    runtime_root = mount_root / pins["mount"]["aes_runtime_root_relpath"]
    ckrs_root = mount_root / pins["mount"]["ckrs_root_relpath"]
    return ["doctor", "--root", str(runtime_root), "--ckrs-root", str(ckrs_root)]


def invoke_aes_cli(pins: dict, cli_args: list[str]) -> tuple[int, str, str]:
    mount_root = get_mount_root(pins)
    cli = mount_root / pins["mount"]["aes_cli_relpath"]
    if not cli.is_file():
        raise AdapterError("AES_CLI_MISSING", f"stable AES CLI not found: {cli}")
    cmd = [sys.executable, "-B", str(cli), *cli_args]
    proc = subprocess.run(
        cmd,
        cwd=str(SEAT_ROOT),
        env=build_child_env(pins, mount_root),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=CLI_TIMEOUT_SECONDS,
    )
    return proc.returncode, proc.stdout, proc.stderr


def guarded_invoke(pins: dict, cli_args: list[str], invocation: str) -> int:
    """verify -> invoke stable AES CLI -> re-verify mount unchanged."""
    pre = verify_mount(pins)
    if not pre["ok"]:
        _print_json(
            _error_doc(
                "precondition_verify",
                "MOUNT_PIN_VERIFY_FAILED",
                "mount does not match the pinned stable trees; refusing to invoke the AES CLI",
                invocation=invocation,
                verify=pre,
            )
        )
        return 1
    try:
        rc, out, err = invoke_aes_cli(pins, cli_args)
    except subprocess.TimeoutExpired:
        _print_json(
            _error_doc(
                "aes_cli_invoke",
                "AES_CLI_TIMEOUT",
                f"stable AES CLI timed out after {CLI_TIMEOUT_SECONDS}s",
                invocation=invocation,
            )
        )
        return 2
    except AdapterError as exc:
        _print_json(_error_doc("aes_cli_invoke", exc.code, exc.message, invocation=invocation))
        return 2

    post = verify_mount(pins)

    # Emit the AES CLI output verbatim on stdout (never mixed with adapter JSON).
    if out:
        sys.stdout.write(out if out.endswith("\n") else out + "\n")
        sys.stdout.flush()
    elif rc != 0:
        _print_json(
            _error_doc(
                "aes_cli_invoke",
                "AES_CLI_NO_OUTPUT",
                f"stable AES CLI exited {rc} without stdout",
                invocation=invocation,
                exit_code=rc,
            )
        )
    if err:
        sys.stderr.write(err if err.endswith("\n") else err + "\n")

    if not post["ok"]:
        sys.stderr.write(
            json.dumps(
                _error_doc(
                    "postcondition_verify",
                    "MOUNT_MUTATED_BY_INVOCATION",
                    "mount tree changed during AES CLI invocation; refusing to report success",
                    invocation=invocation,
                    exit_code=rc,
                    verify=post,
                ),
                ensure_ascii=False,
                indent=2,
            )
            + "\n"
        )
        return 1
    return rc


def _path_inside_mount(value: str, mount_root: Path) -> bool:
    try:
        p = Path(value)
        if not p.is_absolute():
            p = SEAT_ROOT / p
        resolved = p.resolve()
    except OSError:
        return False
    return resolved == mount_root or mount_root in resolved.parents


def _reject_mount_write_targets(tokens: list[str], mount_root: Path) -> None:
    for i, tok in enumerate(tokens):
        for flag in WRITE_TARGET_FLAGS:
            if tok == flag and i + 1 < len(tokens):
                if _path_inside_mount(tokens[i + 1], mount_root):
                    raise AdapterError(
                        "MOUNT_WRITE_FORBIDDEN",
                        f"{flag} must not point inside the read-only mount: {tokens[i + 1]}",
                    )
            elif tok.startswith(flag + "="):
                value = tok.split("=", 1)[1]
                if _path_inside_mount(value, mount_root):
                    raise AdapterError(
                        "MOUNT_WRITE_FORBIDDEN",
                        f"{flag} must not point inside the read-only mount: {value}",
                    )


def _cmd_verify(pins: dict) -> int:
    result = verify_mount(pins)
    _print_json(result)
    return 0 if result["ok"] else 1


def _cmd_version(pins: dict) -> int:
    return guarded_invoke(pins, ["version"], "version")


def _cmd_doctor(pins: dict) -> int:
    mount_root = get_mount_root(pins)
    return guarded_invoke(pins, doctor_args(pins, mount_root), "doctor")


def _cmd_run(pins: dict, command: str, extra: list[str]) -> int:
    if command not in ALLOWED_RUN_COMMANDS:
        _print_json(
            _error_doc(
                "run_allowlist",
                "COMMAND_NOT_ALLOWED",
                f"command {command!r} is not in the read-only-ish allowlist; mutating AES commands are not exposed by default",
                allowed_commands=list(ALLOWED_RUN_COMMANDS),
            )
        )
        return 2
    mount_root = get_mount_root(pins)
    runtime_root = mount_root / pins["mount"]["aes_runtime_root_relpath"]
    extra = list(extra)
    if command == "version" and not extra:
        cli_args = ["version"]
    elif command == "doctor" and not extra:
        cli_args = doctor_args(pins, mount_root)
    elif command == "profile":
        if not extra or extra[0].startswith("-"):
            extra = ["show", *extra]
        if "--root" not in extra:
            extra = [*extra, "--root", str(runtime_root)]
        cli_args = ["profile", *extra]
    else:
        cli_args = [command, *extra]
    try:
        _reject_mount_write_targets(cli_args, mount_root)
    except AdapterError as exc:
        _print_json(_error_doc("run_allowlist", exc.code, exc.message))
        return 2
    return guarded_invoke(pins, cli_args, "run:" + command)


class _JsonArgumentParser(argparse.ArgumentParser):
    def error(self, message):  # noqa: D401 - argparse hook
        _print_json(
            _error_doc("bad_arguments", "BAD_ARGUMENTS", message)
        )
        raise SystemExit(2)


def build_parser() -> argparse.ArgumentParser:
    ap = _JsonArgumentParser(
        prog="aes_thin_adapter",
        description="Seat 2 thin adapter for the stable AES 1.1.2 read-only mount",
    )
    ap.add_argument("--version", action="version", version=f"aes_thin_adapter {ADAPTER_VERSION}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("verify", help="recompute pinned tree hashes and metadata; fail closed")
    sub.add_parser("version", help="verify pins then run stable AES `version`")
    sub.add_parser("doctor", help="verify pins then run stable AES `doctor` against the mount")
    pr = sub.add_parser("run", help="read-only-ish allowlisted passthrough to the stable AES CLI")
    pr.add_argument("command", help="one of: " + ", ".join(ALLOWED_RUN_COMMANDS))
    pr.add_argument("args", nargs=argparse.REMAINDER, help="arguments passed to the allowlisted command")
    return ap


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        pins = load_pins()
    except AdapterError as exc:
        _print_json(_error_doc("load_pins", exc.code, exc.message))
        return 2
    if args.cmd == "verify":
        return _cmd_verify(pins)
    if args.cmd == "version":
        return _cmd_version(pins)
    if args.cmd == "doctor":
        return _cmd_doctor(pins)
    if args.cmd == "run":
        return _cmd_run(pins, args.command, args.args)
    _print_json(_error_doc("dispatch", "UNKNOWN_COMMAND", f"unknown command: {args.cmd}"))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
