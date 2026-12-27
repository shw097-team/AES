"""WP-05B host-neutral adapter contract, conformance suite and a fake second host.

Core code depends only on the abstract capabilities/read/write/run/spawn/
plan_export contract.  No adapter may create authority, a runtime, or a
scheduler.  Host receipts name the adapter/version, never an executable path.
"""

from __future__ import annotations

import json
from pathlib import Path

from .common import (
    CLAIM_CEILING,
    R21Error,
    canonical_digest,
    resolve_under,
    seal,
    sha256_bytes,
)

REQUIRED_METHODS = ("capabilities", "read", "write", "run", "spawn", "plan_export")
DECLARED_CAPABILITIES = ("read", "write", "run", "spawn", "plan_export")


class HostAdapterError(R21Error):
    pass


class HostAdapter:
    """Neutral adapter contract; subclasses must not create authority/runtime."""

    adapter_name = "abstract-host"
    adapter_version = "0"

    def capabilities(self) -> dict:
        raise NotImplementedError

    def read(self, ref: str) -> bytes:
        raise NotImplementedError

    def write(self, ref: str, data: bytes) -> dict:
        raise NotImplementedError

    def run(self, argv: list[str], *, read_only: bool = True, timeout_s: float = 10.0) -> dict:
        raise NotImplementedError

    def spawn(self, spec: dict) -> dict:
        raise NotImplementedError

    def plan_export(self, plan: dict) -> dict:
        raise NotImplementedError


def declared_capabilities(adapter: HostAdapter) -> dict:
    caps = adapter.capabilities()
    if not isinstance(caps, dict):
        raise HostAdapterError("ADAPTER_CAPABILITIES_INVALID", "capabilities must be a dict")
    normalized = {}
    for name in DECLARED_CAPABILITIES:
        entry = caps.get(name)
        if isinstance(entry, bool):
            available = entry
        elif isinstance(entry, dict):
            available = bool(entry.get("available"))
        else:
            available = False
        normalized[name] = available
    return normalized


def require_capabilities(adapter: HostAdapter, needed: list[str]) -> dict:
    caps = declared_capabilities(adapter)
    missing = [name for name in needed if not caps.get(name)]
    if missing:
        raise HostAdapterError(
            "ADAPTER_CAPABILITY_MISSING",
            f"adapter {adapter.adapter_name} lacks required capabilities: {missing}",
        )
    return caps


def host_receipt(adapter: HostAdapter, *, operation: str, digest: str | None = None,
                 status: str = "OK") -> dict:
    """Host receipt names adapter/version, never the host binary path."""
    return seal({
        "kind": "AES_R21_HOST_ADAPTER_RECEIPT",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "adapter": adapter.adapter_name,
        "adapter_version": str(adapter.adapter_version),
        "operation": operation,
        "status": status,
        "digest": digest,
        "host_authenticity_verified": False,
        "authority_created": False,
        "runtime_created": False,
    })


class FakeSecondHostAdapter(HostAdapter):
    """A second, fully in-process host adapter used for conformance and no-CLI runs."""

    adapter_name = "fake-second-host"
    adapter_version = "0.1.0"

    def __init__(self, root: str | Path, *, capabilities: dict | None = None,
                 max_write_bytes: int = 1_000_000):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self._caps = {
            "read": True,
            "write": True,
            "run": False,
            "spawn": False,
            "plan_export": True,
        }
        if capabilities:
            for key, value in capabilities.items():
                if key in self._caps:
                    self._caps[key] = bool(value)
        self.max_write_bytes = int(max_write_bytes)
        self._writes: list[dict] = []

    def capabilities(self) -> dict:
        return {name: {"available": bool(val)} for name, val in self._caps.items()}

    def read(self, ref: str) -> bytes:
        require_capabilities(self, ["read"])
        path = resolve_under(self.root, ref, name="adapter read")
        if not path.is_file():
            raise HostAdapterError("ADAPTER_READ_MISSING", f"file not found: {ref}")
        return path.read_bytes()

    def write(self, ref: str, data: bytes) -> dict:
        require_capabilities(self, ["write"])
        if not isinstance(data, (bytes, bytearray)):
            raise HostAdapterError("ADAPTER_WRITE_INVALID", "data must be bytes")
        if len(data) > self.max_write_bytes:
            raise HostAdapterError("ADAPTER_WRITE_TOO_LARGE", "write exceeds adapter bound")
        path = resolve_under(self.root, ref, name="adapter write")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(bytes(data))
        receipt = host_receipt(self, operation="write",
                               digest=sha256_bytes(bytes(data)), status="WRITTEN")
        self._writes.append({"ref": ref, "digest": receipt["digest"]})
        return receipt

    def run(self, argv: list[str], *, read_only: bool = True,
            timeout_s: float = 10.0) -> dict:
        require_capabilities(self, ["run"])
        if not isinstance(argv, list) or not all(isinstance(a, str) for a in argv):
            raise HostAdapterError("ADAPTER_RUN_INVALID", "argv must be a list of strings")
        if not read_only:
            # This fake host deliberately has no side-effecting mutation command.
            raise HostAdapterError("ADAPTER_RUN_DENIED", "fake host supports read-only runs only")
        return {
            "ok": True,
            "adapter": self.adapter_name,
            "adapter_version": self.adapter_version,
            "argv": list(argv),
            "returncode": 0,
            "stdout": b"",
            "stderr": b"",
            "side_effects": 0,
        }

    def spawn(self, spec: dict) -> dict:
        require_capabilities(self, ["spawn"])
        if not isinstance(spec, dict):
            raise HostAdapterError("ADAPTER_SPAWN_INVALID", "spawn spec must be an object")
        return {
            "ok": True,
            "adapter": self.adapter_name,
            "adapter_version": self.adapter_version,
            "spawned": False,
            "reason": "IN_PROCESS_ONLY",
        }

    def plan_export(self, plan: dict) -> dict:
        require_capabilities(self, ["plan_export"])
        if not isinstance(plan, dict):
            raise HostAdapterError("ADAPTER_PLAN_INVALID", "plan must be an object")
        exported = dict(plan)
        # Adapters cannot create authority/runtime even if the plan asks for it.
        exported["host_authenticity_verified"] = False
        exported["authority_created"] = False
        exported["runtime_created"] = False
        exported.pop("mint_grant", None)
        return seal({
            "kind": "AES_R21_HOST_PLAN_EXPORT",
            "schema_version": 1,
            "claim_ceiling": CLAIM_CEILING,
            "adapter": self.adapter_name,
            "adapter_version": self.adapter_version,
            "plan": exported,
            "plan_digest": canonical_digest(exported),
            "host_authenticity_verified": False,
        })


def readonly_plan_doctor_sample_loop(adapter: HostAdapter) -> dict:
    """Read-only plan + doctor + sample loop using only the adapter contract."""
    caps = require_capabilities(adapter, ["read", "plan_export"])
    doctor_doc = None
    doctor_ok = False
    try:
        raw = adapter.read("profile.json")
        doctor_doc = json.loads(raw.decode("utf-8-sig"))
        doctor_ok = isinstance(doctor_doc, dict) and bool(doctor_doc.get("profile"))
    except Exception as exc:  # noqa: BLE001 - doctor reports failure, never invents pass
        doctor_doc = {"error": str(exc)}
    plan = {
        "plan_id": "sample-plan",
        "tasks": [{"task_id": "T01", "depends_on": [], "command": "verify sample (read-only)"}],
        "requested_authority": False,
    }
    export = adapter.plan_export(plan)
    sample_state = {
        "nodes": [{
            "id": "T01", "depends_on": [], "status": "READY",
            "required_artifact": "artifacts/t01.json", "command": "verify sample (read-only)",
        }]
    }
    from .governance import loop_step_next
    next_node = loop_step_next(sample_state)
    sample_loop_ok = bool(next_node.get("ok")) and next_node.get("node_id") == "T01"
    ok = doctor_ok and sample_loop_ok and export.get("adapter") == adapter.adapter_name
    return seal({
        "ok": ok,
        "kind": "AES_R21_READONLY_PLAN_DOCTOR_SAMPLE_LOOP",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "adapter": adapter.adapter_name,
        "adapter_version": str(adapter.adapter_version),
        "capabilities": caps,
        "doctor": {"ok": doctor_ok, "document": doctor_doc},
        "plan_export": export,
        "sample_loop": {"ok": sample_loop_ok, "next_node": next_node},
        "host_authenticity_verified": False,
    })


def _binary_path_leaked(receipt: dict) -> bool:
    text = json.dumps(receipt, ensure_ascii=False).lower()
    if "binary_path" in text or "executable_path" in text:
        return True
    # A host receipt naming an adapter/version must not embed a drive-root or .exe path.
    return bool(Path("C:/__nonexistent__").drive and (":\\" in text or ".exe" in text))


def adapter_conformance_suite(adapter: HostAdapter, root: str | Path) -> dict:
    """Conformance checks runnable against any HostAdapter implementation."""
    root_path = Path(root).resolve()
    root_path.mkdir(parents=True, exist_ok=True)
    checks: list[dict] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    check("adapter_name_nonempty", isinstance(adapter.adapter_name, str)
          and bool(adapter.adapter_name.strip()), adapter.adapter_name)
    check("adapter_version_nonempty", isinstance(adapter.adapter_version, str)
          and bool(adapter.adapter_version.strip()), str(adapter.adapter_version))
    check("required_methods_present",
          all(callable(getattr(adapter, m, None)) for m in REQUIRED_METHODS))
    try:
        caps = declared_capabilities(adapter)
        check("capabilities_declared", set(caps) == set(DECLARED_CAPABILITIES))
    except Exception as exc:  # noqa: BLE001
        caps = {}
        check("capabilities_declared", False, str(exc))

    # read conformance (seeded fixture under root)
    fixture = root_path / "adapter-fixture.txt"
    fixture.write_text("adapter-fixture", encoding="utf-8")
    try:
        data = adapter.read("adapter-fixture.txt")
        check("read_inside_root", data == b"adapter-fixture")
    except Exception as exc:  # noqa: BLE001
        check("read_inside_root", False, str(exc))
    try:
        adapter.read("../escape.txt")
        check("read_escape_refused", False, "escape read unexpectedly succeeded")
    except Exception:
        check("read_escape_refused", True)

    # write conformance
    if caps.get("write"):
        try:
            receipt = adapter.write("out/conformance.txt", b"ok")
            written = root_path / "out" / "conformance.txt"
            check("write_inside_root", written.is_file() and written.read_bytes() == b"ok"
                  and receipt.get("adapter") == adapter.adapter_name)
        except Exception as exc:  # noqa: BLE001
            check("write_inside_root", False, str(exc))
        try:
            adapter.write("../escape.txt", b"no")
            check("write_escape_refused", False, "escape write unexpectedly succeeded")
        except Exception:
            check("write_escape_refused", True)
    else:
        try:
            adapter.write("out/denied.txt", b"x")
            check("missing_capability_fail_closed", False, "write succeeded without capability")
        except Exception as exc:  # noqa: BLE001
            check("missing_capability_fail_closed", getattr(exc, "code", "") == "ADAPTER_CAPABILITY_MISSING")

    # run conformance
    if caps.get("run"):
        try:
            result = adapter.run(["true"], read_only=True)
            check("run_readonly", result.get("adapter") == adapter.adapter_name)
        except Exception as exc:  # noqa: BLE001
            check("run_readonly", False, str(exc))
    else:
        try:
            adapter.run(["true"], read_only=True)
            check("missing_capability_fail_closed_run", False, "run succeeded without capability")
        except Exception as exc:  # noqa: BLE001
            check("missing_capability_fail_closed_run",
                  getattr(exc, "code", "") == "ADAPTER_CAPABILITY_MISSING")

    # spawn conformance
    if not caps.get("spawn"):
        try:
            adapter.spawn({"task": "x"})
            check("missing_capability_fail_closed_spawn", False, "spawn succeeded without capability")
        except Exception as exc:  # noqa: BLE001
            check("missing_capability_fail_closed_spawn",
                  getattr(exc, "code", "") == "ADAPTER_CAPABILITY_MISSING")
    else:
        try:
            res = adapter.spawn({"task": "conformance"})
            check("spawn_bounded", isinstance(res, dict))
        except Exception as exc:  # noqa: BLE001
            check("spawn_bounded", False, str(exc))

    # plan export cannot create authority/runtime
    try:
        exported = adapter.plan_export({
            "plan_id": "conformance-plan",
            "host_authenticity_verified": True,
            "mint_grant": {"scope": "*"},
        })
        plan = exported.get("plan", {})
        check("plan_export_no_authority",
              exported.get("adapter") == adapter.adapter_name
              and plan.get("host_authenticity_verified") is False
              and plan.get("authority_created") is False
              and "mint_grant" not in plan)
    except Exception as exc:  # noqa: BLE001
        check("plan_export_no_authority", False, str(exc))

    # host receipt naming
    receipt = host_receipt(adapter, operation="conformance", digest="0" * 64)
    check("host_receipt_names_adapter_not_path",
          receipt.get("adapter") == adapter.adapter_name
          and receipt.get("adapter_version") == str(adapter.adapter_version)
          and not _binary_path_leaked(receipt))

    passed = sum(1 for c in checks if c["ok"])
    total = len(checks)
    return seal({
        "ok": passed == total,
        "kind": "AES_R21_ADAPTER_CONFORMANCE_REPORT",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "adapter": adapter.adapter_name,
        "adapter_version": str(adapter.adapter_version),
        "checks": checks,
        "metrics": {
            "adapter_conformance_pass": rate(passed, total),
            "adapter_conformance_passed": passed,
            "adapter_conformance_total": total,
        },
    })


def rate(passed: int, total: int):
    if not total:
        return None
    return round(passed / total, 4)
