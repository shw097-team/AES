"""Tree-pin registry and verification for CKRS plugin trees (AC-75).

Only digests found in repository evidence are registered.  Caller-supplied
full 64-hex pins are also accepted for comparison, but they are explicitly
labelled as not registry-known.  Short prefixes (>= 7 hex characters) must
uniquely resolve against the registry; unknown or ambiguous prefixes are
rejected rather than guessed.
"""
from __future__ import annotations

import hashlib
import os
import re
import stat
from pathlib import Path


_HEX_PREFIX_RE = re.compile(r"^[0-9a-f]{7,64}$")
_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
_SKIP_PARTS = {"tests", "__pycache__", ".pytest_cache", ".git"}


class TreePinError(ValueError):
    def __init__(self, code: str, detail: str = ""):
        self.code = code
        self.detail = detail
        super().__init__(code if not detail else f"{code}: {detail}")


# All digests below are copied from existing repository evidence.  None are
# inferred or fabricated.  Sources and limitations are recorded verbatim in
# TREE-PIN-NOTES.md next to this module.
PIN_REGISTRY = (
    {
        "id": "v0.5.0_baseline",
        "version": "0.5.0",
        "role": "released_baseline",
        "pin": "6fbabda2abf9252a32d7660966f5b33d1d688dfbab92f238068c3cab8e7ce82f",
        "aliases": ("baseline", "v0.5.0", "baseline_v0.5.0"),
        "source": (
            "RELEASE-STATUS.md; releases/ckrs-0.5.0-release-receipt.json; "
            "releases/ckrs-0.5.0-install-probe.json; "
            "source/AES-CKRS_升級藍圖.md appendix D/E"
        ),
        "limitations": (
            "Historical baseline pin; archive bytes were not re-downloaded/"
            "rehashed in this runtime check."
        ),
    },
    {
        "id": "v0.5.1_lkg",
        "version": "0.5.1",
        "role": "rollback_lkg",
        "pin": "dd09fa9781ac95799029e62146067bb0e8102e2dee8d8f1c565732ac5446c204",
        "aliases": ("lkg", "v0.5.1", "rollback_lkg"),
        "source": (
            "AGENTS.md v0.5.1 note; releases/ckrs-0.5.1-release-receipt.json; "
            "releases/ckrs-0.5.1-install-probe.json"
        ),
        "limitations": (
            "Historical rollback LKG pin; archive bytes were not re-downloaded/"
            "rehashed in this runtime check."
        ),
    },
    {
        "id": "v0.5.2_current_release",
        "version": "0.5.2",
        "role": "released_previous_primary",
        "pin": "1ba016ff9d32002b1c898bc53298ba5c5cf1c13cc970fa59670689e3b80faccc",
        "aliases": ("previous_release", "v0.5.2"),
        "source": (
            "AGENTS.md v0.5.2 note; RELEASE-STATUS.md; VERSION.json; "
            "releases/ckrs-0.5.2-release-receipt.json; "
            "releases/ckrs-0.5.2-install-probe.json"
        ),
        "limitations": (
            "Official released v0.5.2 tree pin. A v0.6.0 working checkout is "
            "expected to differ; the current release pin is supplied externally "
            "by AES profile/release receipts to avoid a self-referential hash."
        ),
    },
    {
        "id": "v0.5.0_candidate_0972acb",
        "version": "0.5.0",
        "role": "existing_candidate_tree",
        "pin": "0972acb7e8ae8826b9db09bcdbfe8804aaa884639c4253bbabb6e785a6215d47",
        "aliases": ("candidate", "existing_candidate", "v0.5.0_candidate"),
        "source": (
            "source/AES-CKRS_升級藍圖.md §3.1/§5.7/附錄D-E "
            "(adapter_allowed_candidate_tree / existing_candidate_tree)"
        ),
        "limitations": (
            "Candidate pin from blueprint evidence; this checkout was not "
            "recomputed to equal this digest."
        ),
    },
    {
        "id": "remote_observed_b5a4a6a",
        "version": "0.5.0",
        "role": "remote_observed_tree_mismatch",
        "pin": "b5a4a6a76879428db96eade135d549db1b48099142bd1b8b840dacc1594feecf",
        "aliases": ("remote", "remote_observed", "remote_b5a4a6a"),
        "source": (
            "C:/Projects/Agent_Workspace/AES_Workspace/research/"
            "remote_aes_doctor.json (ckrs_live_binding.obs_plugin_tree_sha256)"
        ),
        "limitations": (
            "Observed remote binding mismatch (ok=false vs expected 6fbabda); "
            "recorded for reconciliation only, not a trusted baseline pin."
        ),
    },
)


def _entry_public(entry: dict, *, registry_known: bool) -> dict:
    return {
        "id": entry.get("id"),
        "version": entry.get("version"),
        "role": entry.get("role"),
        "pin": entry.get("pin"),
        "aliases": list(entry.get("aliases") or ()),
        "source": entry.get("source"),
        "limitations": entry.get("limitations"),
        "registry_known": registry_known,
    }


def _alias_map() -> dict[str, dict]:
    mapping: dict[str, dict] = {}
    for entry in PIN_REGISTRY:
        for alias in entry.get("aliases") or ():
            key = str(alias).strip().lower()
            if key:
                mapping[key] = entry
    return mapping


def resolve_pin(spec) -> dict:
    """Resolve an alias, >=7-hex registry prefix, or full 64-hex pin."""
    if not isinstance(spec, str) or not spec.strip():
        raise TreePinError("PIN_EMPTY")
    text = spec.strip().lower()
    aliases = _alias_map()
    if text in aliases:
        entry = aliases[text]
        return _entry_public(entry, registry_known=True)
    if not _HEX_PREFIX_RE.fullmatch(text):
        raise TreePinError("PIN_INVALID", spec)
    if len(text) == 64:
        for entry in PIN_REGISTRY:
            if entry["pin"] == text:
                return _entry_public(entry, registry_known=True)
        return {
            "id": "caller_supplied_full_pin",
            "version": None,
            "role": "caller_supplied_expected_pin",
            "pin": text,
            "aliases": [],
            "source": "caller argument",
            "limitations": (
                "Caller-supplied full digest is compared only; it is not a "
                "repository-registered pin."
            ),
            "registry_known": False,
        }
    matches = [entry for entry in PIN_REGISTRY
               if entry["pin"].startswith(text)]
    if not matches:
        raise TreePinError("PIN_UNKNOWN_PREFIX", spec)
    if len(matches) > 1:
        raise TreePinError(
            "PIN_AMBIGUOUS_PREFIX",
            f"{spec}: {','.join(e['id'] for e in matches)}")
    return _entry_public(matches[0], registry_known=True)


def _is_reparse(path: Path) -> bool:
    try:
        st = os.lstat(path)
    except OSError as exc:
        raise TreePinError("TREE_ROOT_MISSING", f"{path}: {exc}") from exc
    if stat.S_ISLNK(st.st_mode):
        return True
    return bool(getattr(st, "st_file_attributes", 0) & 0x400)


def plugin_tree_sha256(root) -> str:
    """Same content-tree algorithm as ckrs_runtime.builtin._plugin_tree_sha256."""
    root_path = Path(os.path.abspath(str(root)))
    if _is_reparse(root_path):
        raise TreePinError("TREE_ROOT_REPARSE", str(root_path))
    if not root_path.is_dir():
        raise TreePinError("TREE_ROOT_NOT_DIRECTORY", str(root_path))
    rows: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root_path, topdown=True,
                                                followlinks=False):
        dirnames.sort()
        for name in sorted(dirnames + filenames):
            path = Path(dirpath) / name
            rel = path.relative_to(root_path)
            if any(part in _SKIP_PARTS for part in rel.parts):
                continue
            if _is_reparse(path):
                raise TreePinError("TREE_MEMBER_REPARSE",
                                   rel.as_posix())
            if not path.is_file():
                continue
            rows.append(
                rel.as_posix() + "\0"
                + hashlib.sha256(path.read_bytes()).hexdigest() + "\n"
            )
    return hashlib.sha256("".join(sorted(rows)).encode("utf-8")).hexdigest()


def verify_tree_pin(root, expected) -> dict:
    resolved = resolve_pin(expected)
    actual = plugin_tree_sha256(root)
    matches = actual == resolved["pin"]
    expected_text = str(expected).strip()
    is_prefix = (len(expected_text) in range(7, 64)
                 and _HEX_PREFIX_RE.fullmatch(expected_text.lower()) is not None)
    return {
        "schema_version": 1,
        "kind": "TreePinVerification",
        "ok": matches,
        "matches": matches,
        "root_abs": str(Path(os.path.abspath(str(root)))),
        "actual_tree_sha256": actual,
        "expected_input": expected_text,
        "prefix_input": is_prefix,
        "resolved_pin_sha256": resolved["pin"],
        "registry_known": resolved["registry_known"],
        "resolved_entry": resolved,
        "verification_basis": "LOCAL_CONTENT_TREE_SHA256_MATCH_ONLY",
        "limitations": [
            "Local content-tree comparison only; does not prove archive "
            "provenance, external attestation, or release authorization.",
            "A modified working tree is expected to differ from historical "
            "release pins until a new candidate pin is recorded by Main.",
        ],
    }
