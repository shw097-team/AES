"""Native-host capability matrix and unattended loop routing (REQ-AES-122)."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from .control_ledger import canonical_digest
from .orchestration import AESError

REQUIRED_CAPABILITIES = (
    "goal", "plan", "tasks", "subagent", "worktree", "resume", "sandbox", "auto_review",
)
FAILURE_ROUTES = {
    "MISSING_EVIDENCE": "RE_READ_OR_COLLECT_EVIDENCE",
    "DESIGN_DEFECT": "RCA_PATCH_AND_REGRESSION",
    "AMBIGUITY": "OWNER_CR_AUTHORITY",
    "CONFLICT": "OWNER_AUTHORITY_CONFLICT",
    "TOOL_GAP": "SBB_TRC_QUALIFY_OR_FALLBACK",
    "HOST_LIMIT": "HONEST_LIMITED_BOUNDARY",
}
CLAIM_CEILING = "TEST_ENV_ONLY"
TRUSTED_RAW_ENV = "AES_HOST_RAW_ROOT"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _trusted_raw_root() -> Path | None:
    raw = os.environ.get(TRUSTED_RAW_ENV)
    if not raw:
        return None
    try:
        return Path(raw).resolve()
    except OSError:
        return None


def verify_host_raw_observation(observation: dict) -> dict:
    """Only files under the operator-pinned raw root count as local raw."""
    if not isinstance(observation, dict):
        raise AESError("HOST_OBSERVATION_INVALID", "observation 必須是物件")
    raw_ref = observation.get("raw_ref")
    if not raw_ref:
        return {
            "evidence_class": "CALLER_SELF_REPORT_REJECTED",
            "host_authenticity_verified": False,
            "reason": "RAW_REF_REQUIRED",
        }
    root = _trusted_raw_root()
    path = Path(raw_ref)
    if root is None or not path.is_file():
        return {
            "evidence_class": "LOCAL_LIMITED_NO_TRUSTED_RAW",
            "host_authenticity_verified": False,
            "reason": "UNTRUSTED_OR_MISSING_RAW",
        }
    try:
        resolve = path.resolve()
        resolve.relative_to(root)
    except Exception:  # noqa: BLE001
        return {
            "evidence_class": "CALLER_SELF_REPORT_REJECTED",
            "host_authenticity_verified": False,
            "reason": "RAW_OUTSIDE_TRUSTED_ROOT",
        }
    actual = _sha(resolve)
    if observation.get("raw_sha256") and observation["raw_sha256"] != actual:
        return {
            "evidence_class": "CALLER_SELF_REPORT_REJECTED",
            "host_authenticity_verified": False,
            "reason": "RAW_SHA_MISMATCH",
        }
    return {
        "evidence_class": "HOST_RAW_VERIFIED_LOCAL",
        "host_authenticity_verified": False,
        "raw_ref": str(resolve),
        "raw_sha256": actual,
        "claim_ceiling": CLAIM_CEILING,
    }


def build_host_matrix(observations: list[dict] | None = None,
                      *, observed_locally: bool = True) -> dict:
    """Build the honest supported/unsupported/unknown capability matrix."""
    checked = []
    for obs in observations or []:
        result = verify_host_raw_observation(obs)
        checked.append({"observation": obs, "verification": result})
    raw_verified = any(
        x["verification"].get("evidence_class") == "HOST_RAW_VERIFIED_LOCAL" for x in checked
    )
    capabilities = {}
    for cap in REQUIRED_CAPABILITIES:
        capabilities[cap] = {
            "status": "OBSERVED_LOCAL_NOT_HOST_ATTESTED" if observed_locally else "UNKNOWN",
            "host_authenticity_verified": False,
        }
    matrix = {
        "schema_version": 1,
        "kind": "AES_V1_HOST_CAPABILITY_MATRIX",
        "capabilities": capabilities,
        "raw_verified_local": raw_verified,
        "host_authenticity_verified": False,
        "claim": "LOCAL_LIMITED_NOT_HOST_ATTESTED",
        "raw_observations": checked,
        "claim_ceiling": CLAIM_CEILING,
    }
    matrix["matrix_digest"] = canonical_digest(matrix)
    return matrix


def route_failure(kind: str) -> dict:
    if kind not in FAILURE_ROUTES:
        raise AESError("FAILURE_ROUTE_UNKNOWN", f"未知失敗類型：{kind}")
    return {
        "schema_version": 1,
        "kind": "AES_V1_FAILURE_ROUTE",
        "failure": kind,
        "route": FAILURE_ROUTES[kind],
        "automatic": True,
        "bounded": True,
    }


def resume_budget(previous: dict | None, *, rounds_used: int, strategies_by_root: dict | None = None,
                  unknown_effects: list[str] | None = None) -> dict:
    """Resume must never reset rounds/strategies/UNKNOWN state."""
    prev = previous or {}
    old_rounds = int(prev.get("rounds_used") or 0)
    old_strategies = {
        str(k): list(v or []) for k, v in (prev.get("strategies_by_root") or {}).items()
    }
    old_unknown = list(prev.get("unknown_effects") or [])
    merged_rounds = max(old_rounds, int(rounds_used))
    merged_strategies = {}
    for key in set(old_strategies) | set(strategies_by_root or {}):
        merged_strategies[key] = sorted(
            set(old_strategies.get(key, [])) | set((strategies_by_root or {}).get(key) or [])
        )
    merged_unknown = sorted(set(old_unknown) | set(unknown_effects or []))
    if merged_rounds > 3:
        raise AESError("ROUNDS_EXHAUSTED", "resume 後 rounds 不得超過 3")
    for root, strategies in merged_strategies.items():
        if len(strategies) > 2:
            raise AESError("STRATEGY_CAP", f"root_cause {root} 超過 2 策略")
    return {
        "schema_version": 1,
        "kind": "AES_V1_RESUME_BUDGET",
        "rounds_used": merged_rounds,
        "rounds_remaining": 3 - merged_rounds,
        "strategies_by_root": merged_strategies,
        "unknown_effects": merged_unknown,
        "unknown_blocks_progress": bool(merged_unknown),
        "reset": False,
        "claim_ceiling": CLAIM_CEILING,
    }
