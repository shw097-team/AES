"""Read-only verifier/binder for CKRS v0.5.0 research runs.

This module does not import CKRS and never writes into a CKRS workspace.  It
binds the AES parent goal/plan digests to an actual OutcomeContract/JIT run
whose report audit, ledger summary and delivery manifest are all hash-consistent.
The receipt is structural and remains LOCAL_TEST_ENV_ONLY; it is not host
attestation or research-quality proof.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

from .orchestration import AESError, SHA64, utcnow


CKRS_VERSION = "0.5.2"
CKRS_PLUGIN_TREE = "1ba016ff9d32002b1c898bc53298ba5c5cf1c13cc970fa59670689e3b80faccc"
REQUIRED_DONE_NODES = ("O0", "O1", "O2", "O3", "O4", "O5", "O7", "O8")


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_object(path: Path, label: str) -> dict:
    if not path.is_file():
        raise AESError("CKRS_V050_BINDING_INVALID", f"缺少 {label}")
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise AESError("CKRS_V050_BINDING_INVALID", f"{label} JSON 無效：{exc}") from exc
    if not isinstance(obj, dict):
        raise AESError("CKRS_V050_BINDING_INVALID", f"{label} 必須是 JSON object")
    return obj


def _safe_relative(name: object, label: str) -> str:
    if not isinstance(name, str) or not name.strip():
        raise AESError("CKRS_V050_BINDING_INVALID", f"{label} 必須是非空相對路徑")
    text = name.strip()
    if "\\" in text or ":" in text or text.startswith("/") or ".." in text.split("/"):
        raise AESError("CKRS_V050_BINDING_INVALID", f"{label} 不安全：{name!r}")
    if any(part in ("", ".") for part in text.split("/")):
        raise AESError("CKRS_V050_BINDING_INVALID", f"{label} 非正規相對路徑：{name!r}")
    return text


def _safe_child(root: Path, rel: object, label: str) -> Path:
    clean = _safe_relative(rel, label)
    candidate = (root / clean).resolve()
    try:
        candidate.relative_to(root.resolve())
    except (ValueError, OSError) as exc:
        raise AESError("CKRS_V050_BINDING_INVALID", f"{label} 路徑越界：{rel!r}") from exc
    if not candidate.is_file():
        raise AESError("CKRS_V050_BINDING_INVALID", f"{label} 檔案不存在：{clean}")
    return candidate


def _verify_manifest(root: Path, manifest: dict) -> dict:
    if (manifest.get("schema_version") != 1 or manifest.get("kind") != "DeliveryManifest"
            or manifest.get("ok") is not True or manifest.get("root_ref") != "."
            or manifest.get("issues") != []):
        raise AESError("CKRS_V050_BINDING_INVALID", "delivery-manifest 不是 ok DeliveryManifest")
    canonical = _safe_relative(manifest.get("canonical_report"), "manifest.canonical_report")
    files = manifest.get("files")
    if not isinstance(files, list) or not files:
        raise AESError("CKRS_V050_BINDING_INVALID", "manifest.files 必須是非空陣列")
    if manifest.get("file_count") != len(files):
        raise AESError("CKRS_V050_BINDING_INVALID", "manifest.file_count 與 files 數量不符")
    seen: set[str] = set()
    total = 0
    canonical_entry = None
    for idx, entry in enumerate(files):
        if not isinstance(entry, dict):
            raise AESError("CKRS_V050_BINDING_INVALID", f"manifest.files[{idx}] 必須是物件")
        rel = _safe_relative(entry.get("path"), f"manifest.files[{idx}].path")
        if rel in seen:
            raise AESError("CKRS_V050_BINDING_INVALID", f"manifest 路徑重複：{rel}")
        seen.add(rel)
        path = _safe_child(root, rel, f"manifest.files[{idx}]")
        size = path.stat().st_size
        if entry.get("bytes") != size or isinstance(entry.get("bytes"), bool):
            raise AESError("CKRS_V050_BINDING_INVALID", f"manifest bytes 不符：{rel}")
        digest = entry.get("sha256")
        if not isinstance(digest, str) or not SHA64.match(digest) or _sha256_file(path) != digest:
            raise AESError("CKRS_V050_BINDING_INVALID", f"manifest sha256 不符：{rel}")
        total += size
        if rel == canonical:
            canonical_entry = entry
    if manifest.get("total_bytes") != total:
        raise AESError("CKRS_V050_BINDING_INVALID", "manifest.total_bytes 與檔案不符")
    if canonical_entry is None:
        raise AESError("CKRS_V050_BINDING_INVALID", f"manifest 未列 canonical report：{canonical}")
    actual: set[str] = set()
    skip_dirs = {".git", "__pycache__", ".pytest_cache"}
    for current, dirs, names in os.walk(root, followlinks=False):
        cur = Path(current)
        for d in list(dirs):
            dp = cur / d
            if os.path.islink(dp):
                raise AESError("CKRS_V050_BINDING_INVALID", f"manifest inventory 不允許 symlink：{d}")
            if d in skip_dirs:
                dirs.remove(d)
        for name in names:
            fp = cur / name
            if os.path.islink(fp):
                raise AESError("CKRS_V050_BINDING_INVALID", f"manifest inventory 不允許 symlink：{name}")
            rel = fp.relative_to(root).as_posix()
            if rel == "delivery-manifest.json":
                continue
            actual.add(rel)
    unlisted = sorted(actual - seen)
    missing = sorted(seen - actual)
    if unlisted or missing:
        raise AESError("CKRS_V050_BINDING_INVALID",
                       f"manifest inventory 不符：unlisted={unlisted[:5]} missing={missing[:5]}")
    return {"canonical_report": canonical, "canonical_sha256": canonical_entry["sha256"],
            "files_verified": len(files), "total_bytes": total, "unlisted": []}


def verify_and_bind(run_dir: str | Path, mission_id: str,
                    goal_digest: str, plan_digest: str) -> dict:
    """Verify a CKRS v0.5.0 OutcomeContract/JIT run and return a binding receipt."""
    if not isinstance(mission_id, str) or not mission_id.strip():
        raise AESError("CKRS_V050_BINDING_INVALID", "mission_id 必須非空")
    for name, value in (("goal_digest", goal_digest), ("plan_digest", plan_digest)):
        if not isinstance(value, str) or not SHA64.match(value):
            raise AESError("CKRS_V050_BINDING_INVALID", f"{name} 必須是 64 hex")

    root = Path(run_dir).resolve()
    if not root.is_dir():
        raise AESError("CKRS_V050_BINDING_INVALID", "run_dir 不存在")

    # Strictly reject the deprecated v0.6.x shape rather than letting a mixed
    # run claim v0.5 compatibility.
    for legacy_name in ("research-gate.json", "host-activation.json",
                        "host-completion.json", "goal-card.json", "execplan.json"):
        if (root / legacy_name).exists():
            raise AESError("CKRS_V050_BINDING_INVALID",
                           f"偵測到 deprecated v0.6.x artifact：{legacy_name}")

    brief_path = _safe_child(root, "brief.json", "brief.json")
    jit_path = _safe_child(root, "jit-state.json", "jit-state.json")
    audit_path = _safe_child(root, "report-audit.json", "report-audit.json")
    summary_path = _safe_child(root, "query-summary.json", "query-summary.json")
    manifest_path = _safe_child(root, "delivery-manifest.json", "delivery-manifest.json")

    brief = _load_object(brief_path, "brief.json")
    if brief.get("kind") != "ResearchBrief" or not isinstance(brief.get("outcome_contract"), dict):
        raise AESError("CKRS_V050_BINDING_INVALID", "brief.json 不是 v0.5 ResearchBrief/OutcomeContract")
    if brief.get("schema_version") != 1:
        raise AESError("CKRS_V050_BINDING_INVALID", "brief.schema_version 必須是 1")
    if brief.get("status") != "READY_FOR_RESEARCH":
        raise AESError("CKRS_V050_BINDING_INVALID", "brief.status 必須是 v0.5 READY_FOR_RESEARCH")

    brief_sha = _sha256_file(brief_path)
    jit = _load_object(jit_path, "jit-state.json")
    if jit.get("schema_version") != 1:
        raise AESError("CKRS_V050_BINDING_INVALID", "jit.schema_version 必須是 1")
    if jit.get("kind") != "OutcomeJitDag" or jit.get("status") != "COMPLETE":
        raise AESError("CKRS_V050_BINDING_INVALID", "jit-state 不是 COMPLETE OutcomeJitDag")
    if jit.get("brief_sha256") != brief_sha:
        raise AESError("CKRS_V050_BINDING_INVALID", "jit.brief_sha256 與 brief.json 不符")
    nodes = jit.get("nodes")
    if not isinstance(nodes, dict):
        raise AESError("CKRS_V050_BINDING_INVALID", "jit.nodes 必須是物件")
    for node_id in REQUIRED_DONE_NODES:
        node = nodes.get(node_id)
        if not isinstance(node, dict) or node.get("status") != "DONE":
            raise AESError("CKRS_V050_BINDING_INVALID", f"JIT node {node_id} 尚未 DONE")
    triggered = jit.get("triggered")
    if not isinstance(triggered, bool):
        raise AESError("CKRS_V050_BINDING_INVALID", "jit.triggered 必須是布林")
    o6 = nodes.get("O6")
    if triggered:
        if not isinstance(o6, dict) or o6.get("status") != "DONE":
            raise AESError("CKRS_V050_BINDING_INVALID", "triggered=true 但 O6 尚未 DONE")
    else:
        if not isinstance(o6, dict) or o6.get("status") != "NOT_TRIGGERED":
            raise AESError("CKRS_V050_BINDING_INVALID", "triggered=false 時 O6 必須是 NOT_TRIGGERED")
    for gap_node in ("O1b", "O3b"):
        node = nodes.get(gap_node)
        if node is not None and (not isinstance(node, dict) or node.get("status") != "DONE"):
            raise AESError("CKRS_V050_BINDING_INVALID", f"JIT gap node {gap_node} 未完成")
    if jit.get("required_missing"):
        raise AESError("CKRS_V050_BINDING_INVALID", "jit.required_missing 非空")

    summary = _load_object(summary_path, "query-summary.json")
    if (summary.get("schema_version") != 1 or summary.get("kind") != "QuerySummary"
            or summary.get("ok") is not True
            or summary.get("computed_from_ledgers") is not True
            or summary.get("errors")):
        raise AESError("CKRS_V050_BINDING_INVALID", "query-summary 不是乾淨 ledger 重算結果")

    manifest = _load_object(manifest_path, "delivery-manifest.json")
    mv = _verify_manifest(root, manifest)
    audit = _load_object(audit_path, "report-audit.json")
    if (audit.get("schema_version") != 1 or audit.get("kind") != "ReportAudit"
            or audit.get("ok") is not True
            or audit.get("errors") or audit.get("missing_dimensions")):
        raise AESError("CKRS_V050_BINDING_INVALID", "report-audit 非 ok 或有 errors/missing_dimensions")
    if audit.get("report_ref") != mv["canonical_report"]:
        raise AESError("CKRS_V050_BINDING_INVALID", "report-audit.report_ref 與 manifest canonical_report 不符")
    if audit.get("report_sha256") != mv["canonical_sha256"]:
        raise AESError("CKRS_V050_BINDING_INVALID", "report-audit sha256 與 manifest canonical report 不符")

    return {
        "schema_version": 1,
        "kind": "AES_CKRS_V050_BINDING_RECEIPT",
        "created_at": utcnow(),
        "ok": True,
        "contract_family": "ckrs-v0.5.0",
        "plugin_binding": {
            "id": "ckrs",
            "version": CKRS_VERSION,
            "plugin_tree_sha256": CKRS_PLUGIN_TREE,
            "identity_basis": "AES_PROFILE_AND_V050_CONTRACT_SHAPE_NOT_RUN_ATTESTATION",
        },
        "mission_id": mission_id.strip(),
        "parent": {"goal_digest": goal_digest, "plan_digest": plan_digest},
        "child_ckrs_run": {
            "run_ref": root.name,
            "brief_sha256": brief_sha,
            "jit_state_sha256": _sha256_file(jit_path),
            "report_audit_sha256": _sha256_file(audit_path),
            "query_summary_sha256": _sha256_file(summary_path),
            "delivery_manifest_sha256": _sha256_file(manifest_path),
            "canonical_report": mv["canonical_report"],
            "canonical_report_sha256": mv["canonical_sha256"],
            "files_manifest_verified": mv["files_verified"],
            "jit_status": "COMPLETE",
        },
        "checks": {
            "brief_jit_bound": True,
            "jit_complete": True,
            "triggered_challenge_complete": (
                (triggered is False and o6.get("status") == "NOT_TRIGGERED")
                or (triggered is True and o6.get("status") == "DONE")
            ),
            "query_summary_computed": True,
            "report_audit_ok": True,
            "report_hash_bound": True,
            "manifest_verified": True,
            "run_binding_verified": True,
        },
        "host_authenticity_verified": False,
        "acceptance_scope": "LOCAL_TEST_ENV_ONLY_STRUCTURAL",
        "limitations": [
            "File/hash consistency only; does not prove semantic truth or research quality.",
            "Plugin identity is bound by AES profile and v0.5 contract shape, not a cryptographic run attestation.",
            "Parent digests are caller-declared mission identifiers; AES activation rechecks them against GoalCard/ExecPlan.",
        ],
    }
