"""Read-only verifier/binder for a CKRS 0.6.1 research run directory.

File-receipt boundary only: never imports CKRS, never writes CKRS workspace.
"""

from __future__ import annotations

import json
from pathlib import Path

from .evidence import sha256_file
from .orchestration import AESError, SHA64, utcnow


def _load(path: Path, name: str) -> dict:
    if not path.is_file():
        raise AESError("CKRS_BINDING_INVALID", f"缺少 {name}")
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise AESError("CKRS_BINDING_INVALID", f"{name} JSON 無效：{exc}") from exc
    if not isinstance(obj, dict):
        raise AESError("CKRS_BINDING_INVALID", f"{name} 必須是 JSON object")
    return obj


def _safe_child(root: Path, rel, label: str) -> Path:
    """Resolve a run-relative file name inside root; reject drive/absolute/traversal/symlink escape."""
    if (not isinstance(rel, str) or not rel.strip() or "/" in rel or "\\" in rel
            or ":" in rel or ".." in rel or rel in (".", "..")):
        raise AESError("CKRS_BINDING_INVALID", f"{label} 檔名不安全：{rel!r}")
    candidate = root / rel
    try:
        resolved = candidate.resolve()
        resolved.relative_to(root.resolve())
    except (ValueError, OSError) as exc:
        raise AESError("CKRS_BINDING_INVALID", f"{label} 路徑越界：{rel!r}") from exc
    if not resolved.is_file():
        raise AESError("CKRS_BINDING_INVALID", f"{label} 檔案不存在：{rel}")
    return resolved


def verify_and_bind(run_dir: str | Path, mission_id: str, goal_digest: str, plan_digest: str) -> dict:
    for name, val in (("mission_id", mission_id), ("goal_digest", goal_digest), ("plan_digest", plan_digest)):
        if not isinstance(val, str) or not val.strip():
            raise AESError("CKRS_BINDING_INVALID", f"{name} 必須非空")
    if not SHA64.match(goal_digest) or not SHA64.match(plan_digest):
        raise AESError("CKRS_BINDING_INVALID", "goal_digest/plan_digest 必須 64 hex")
    root = Path(run_dir).resolve()
    if not root.is_dir():
        raise AESError("CKRS_BINDING_INVALID", "run_dir 不存在")
    brief = _load(root / "brief.json", "brief.json")
    goal_card = _load(root / "goal-card.json", "goal-card.json")
    execplan = _load(root / "execplan.json", "execplan.json")
    gate = _load(root / "research-gate.json", "research-gate.json")
    if gate.get("kind") != "ResearchGate" or gate.get("status") not in ("ACTIVE", "COMPLETED"):
        raise AESError("CKRS_BINDING_INVALID", "CKRS gate 非 ACTIVE/COMPLETED")
    run_binding_obj = gate.get("run_binding")
    if not isinstance(run_binding_obj, dict):
        raise AESError("CKRS_BINDING_INVALID", "gate.run_binding 必須是物件")
    run_binding = run_binding_obj.get("files")
    if not isinstance(run_binding, dict) or not run_binding:
        raise AESError("CKRS_BINDING_INVALID", "gate 缺 run_binding.files")
    for name in ("brief.json", "goal-card.json", "execplan.json"):
        p = _safe_child(root, name, "run_binding")
        if not isinstance(run_binding.get(name), str) or run_binding.get(name) != sha256_file(p):
            raise AESError("CKRS_BINDING_INVALID", f"run_binding 不符：{name}")
    for name, digest in run_binding.items():
        if name in ("brief.json", "goal-card.json", "execplan.json"):
            continue
        p = _safe_child(root, name, "run_binding")
        if not isinstance(digest, str) or sha256_file(p) != digest:
            raise AESError("CKRS_BINDING_INVALID", f"run_binding 不符：{name}")
    # activation receipt binding: verify the referenced receipt artifact hash
    activation = _load(root / "host-activation.json", "host-activation.json")
    if (activation.get("kind") != "HostActivation"
            or activation.get("phase") != "activation"
            or activation.get("structural_ok") is not True
            or activation.get("host_authenticity_verified") is not False
            or activation.get("receipt_sha256") != gate.get("activation_receipt_sha256")):
        raise AESError("CKRS_BINDING_INVALID", "host-activation 與 gate 不符")
    act_ref = activation.get("receipt_ref")
    act_path = _safe_child(root, act_ref, "host-activation receipt_ref")
    if sha256_file(act_path) != activation.get("receipt_sha256"):
        raise AESError("CKRS_BINDING_INVALID", "host-activation receipt_ref hash 不符")
    if (goal_card.get("brief_sha256") != sha256_file(root / "brief.json")
            or execplan.get("brief_sha256") != sha256_file(root / "brief.json")):
        raise AESError("CKRS_BINDING_INVALID", "goal-card/execplan brief_sha256 不符")
    completion_present = False
    if gate.get("status") == "COMPLETED":
        if not gate.get("completion_receipt_sha256"):
            raise AESError("CKRS_BINDING_INVALID", "COMPLETED gate 缺 completion_receipt_sha256")
        completion = _load(root / "host-completion.json", "host-completion.json")
        if (completion.get("kind") != "HostCompletion"
                or completion.get("phase") != "completion"
                or completion.get("structural_ok") is not True
                or completion.get("host_authenticity_verified") is not False
                or completion.get("receipt_sha256") != gate.get("completion_receipt_sha256")):
            raise AESError("CKRS_BINDING_INVALID", "host-completion 與 gate 不符")
        comp_ref = completion.get("receipt_ref")
        comp_path = _safe_child(root, comp_ref, "host-completion receipt_ref")
        if sha256_file(comp_path) != completion.get("receipt_sha256"):
            raise AESError("CKRS_BINDING_INVALID", "host-completion receipt_ref hash 不符")
        completion_present = True
    goal_sha = sha256_file(root / "goal-card.json")
    plan_sha = sha256_file(root / "execplan.json")
    brief_sha = sha256_file(root / "brief.json")
    return {
        "schema_version": 1,
        "kind": "AES_CKRS_BINDING_RECEIPT",
        "created_at": utcnow(),
        "ok": True,
        "mission_id": mission_id,
        "parent": {"goal_digest": goal_digest, "plan_digest": plan_digest},
        "child_ckrs_run": {
            "run_ref": root.name,
            "brief_sha256": brief_sha,
            "goal_card_sha256": goal_sha,
            "execplan_sha256": plan_sha,
            "brief_sha_matches_card": goal_card.get("brief_sha256") == brief_sha,
            "execplan_sha_matches_card": execplan.get("brief_sha256") == brief_sha,
            "gate_status": gate.get("status"),
            "completion_present": completion_present,
        },
        "checks": {
            "gate_active_or_completed": True,
            "run_binding_verified": True,
            "activation_receipt_bound": True,
            "completion_receipt_bound": completion_present,
            "activation_receipt_ref_verified": True,
            "completion_receipt_ref_verified": completion_present,
        },
        "host_authenticity_verified": False,
        "acceptance_scope": "LOCAL_TEST_ENV_ONLY_STRUCTURAL",
        "limitations": [
            "Unsigned structural receipts only; CKRS gate with --local-test-env-only is TEST_ENV_ONLY.",
            "Binding proves file/hash consistency, not host attestation or research quality.",
            "Parent digests are caller-declared mission goal/plan identifiers; this receipt does not prove semantic alignment.",
        ],
    }
