"""r21 evaluation and context/evidence link construction.

Covers WP-04A (capability admission + isolated A/B), WP-04C (CKRS evidence
bridge + U1 channel decision), WP-04D (lane slice + compact return) and
WP-06A (private eval corpus, pass^k, false completion, mutants).
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .common import (
    CLAIM_CEILING,
    R21Error,
    canonical_digest,
    canonical_json,
    is_hex64,
    measured_ms,
    percentile,
    read_json,
    require_hex64,
    require_text,
    resolve_under,
    safe_relative,
    seal,
    sha256_bytes,
    sha256_file,
    utcnow,
    verify_seal,
    write_json,
)

# --------------------------------------------------------------------------
# WP-04A model capability admission and isolated A/B
# --------------------------------------------------------------------------


def _cap_set(value, name: str) -> set[str]:
    if isinstance(value, dict):
        return {str(k) for k, v in value.items() if v}
    if isinstance(value, (set, frozenset, list, tuple)):
        return {str(v) for v in value}
    raise R21Error("CAPABILITY_INVALID", f"{name} must be a capability collection")


def capability_admission(
    task_need,
    *,
    model,
    provider,
    harness,
    policy,
    health,
) -> dict:
    """capability = task_need ∩ model ∩ provider ∩ harness ∩ policy ∩ health."""
    need = _cap_set(task_need, "task_need")
    layers = {
        "model": _cap_set(model, "model"),
        "provider": _cap_set(provider, "provider"),
        "harness": _cap_set(harness, "harness"),
        "policy": _cap_set(policy, "policy"),
        "health": _cap_set(health, "health"),
    }
    effective = set(need)
    missing_by_layer = {}
    for layer, caps in layers.items():
        missing = sorted(need - caps)
        if missing:
            missing_by_layer[layer] = missing
        effective &= caps
    admitted = need.issubset(effective) and not missing_by_layer
    return {
        "admitted": admitted,
        "task_need": sorted(need),
        "effective": sorted(effective),
        "missing_by_layer": missing_by_layer,
        "layers": {k: sorted(v) for k, v in layers.items()},
    }


def choose_model_route(task: dict, candidates: list[dict], policy: dict) -> dict:
    """Choose an admitted route and report route/effort/reason (descriptive)."""
    if not isinstance(task, dict) or not isinstance(candidates, list) or not candidates:
        raise R21Error("ROUTE_CANDIDATES_REQUIRED", "task and candidate routes are required")
    need = task.get("need") or task.get("capabilities")
    if not need:
        raise R21Error("TASK_NEED_REQUIRED", "task must declare needed capabilities")
    policy_caps = policy.get("allowed_capabilities") or policy.get("capabilities") or need
    policy_effort = str(policy.get("default_effort") or "medium")
    task_effort_policy = str(task.get("effort_policy") or policy_effort)
    if task_effort_policy == "high" and not task.get("policy_requires_high"):
        task_effort_policy = policy_effort
    denied = []
    for idx, cand in enumerate(candidates):
        adm = capability_admission(
            need,
            model=cand.get("model_capabilities") or cand.get("capabilities") or [],
            provider=cand.get("provider_capabilities") or cand.get("capabilities") or [],
            harness=cand.get("harness_capabilities") or cand.get("capabilities") or [],
            policy=policy_caps,
            health=cand.get("health") or cand.get("capabilities") or [],
        )
        if not adm["admitted"]:
            denied.append({
                "route": cand.get("route"),
                "model": cand.get("model"),
                "missing_by_layer": adm["missing_by_layer"],
            })
            continue
        requested_effort = str(cand.get("effort") or task_effort_policy)
        effort = requested_effort
        effort_note = "EFFORT_FROM_TASK_POLICY"
        if requested_effort == "high" and task_effort_policy != "high":
            effort = task_effort_policy
            effort_note = "HIGH_NOT_PERMANENT_WITHOUT_TASK_POLICY"
        promised = cand.get("promised_benefit")
        reason_parts = ["ALL_LAYERS_ADMITTED", effort_note]
        if promised:
            reason_parts.append("CANDIDATE_CLAIM_NOT_ACCEPTED_AS_CAUSAL")
        return seal({
            "ok": True,
            "kind": "AES_R21_MODEL_ROUTE_DECISION",
            "schema_version": 1,
            "claim_ceiling": CLAIM_CEILING,
            "chosen_route": cand.get("route"),
            "chosen_model": cand.get("model"),
            "chosen_effort": effort,
            "reason": "+".join(reason_parts),
            "admission": adm,
            "denied_candidates": denied,
            "claim_scope": "DESCRIPTIVE_ONLY",
            "effect_claim": None,
        })
    return seal({
        "ok": False,
        "kind": "AES_R21_MODEL_ROUTE_DECISION",
        "error_code": "NO_ADMITTED_ROUTE",
        "denied_candidates": denied,
        "claim_ceiling": CLAIM_CEILING,
    })


def freeze_ab_protocol(
    tasks: list[dict],
    *,
    seed: int,
    routes: tuple[str, ...] = ("direct", "router"),
    repo_snapshot_digest: str,
) -> dict:
    if not isinstance(tasks, list) or not tasks:
        raise R21Error("TASKS_REQUIRED", "A/B tasks must be a non-empty list")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise R21Error("SEED_INVALID", "seed must be an integer")
    require_hex64(repo_snapshot_digest, "repo_snapshot_digest")
    frozen_tasks = []
    seen = set()
    for task in tasks:
        if not isinstance(task, dict):
            raise R21Error("TASK_INVALID", "task must be an object")
        tid = require_text(task.get("task_id"), "task_id")
        if tid in seen:
            raise R21Error("TASK_DUPLICATE", f"duplicate task_id {tid}")
        seen.add(tid)
        body = {k: v for k, v in task.items() if k not in ("task_digest",)}
        frozen_tasks.append({"task_id": tid, "task_digest": canonical_digest(body)})
    frozen_tasks.sort(key=lambda t: t["task_id"])
    return seal({
        "kind": "AES_R21_AB_PROTOCOL",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "seed": seed,
        "routes": list(routes),
        "repo_snapshot_digest": repo_snapshot_digest,
        "task_set_digest": canonical_digest(frozen_tasks),
        "tasks": frozen_tasks,
        "frozen_before_run": True,
    })


def verify_ab_protocol(protocol: dict, tasks: list[dict]) -> str:
    verify_seal(protocol, code="AB_PROTOCOL_TAMPERED")
    if protocol.get("kind") != "AES_R21_AB_PROTOCOL":
        raise R21Error("AB_PROTOCOL_INVALID", "wrong protocol kind")
    if protocol.get("frozen_before_run") is not True:
        raise R21Error("AB_PROTOCOL_NOT_FROZEN", "protocol must be frozen before the run")
    frozen = [{"task_id": t["task_id"], "task_digest": t["task_digest"]}
              for t in protocol.get("tasks", [])]
    observed = []
    for task in tasks:
        if not isinstance(task, dict):
            raise R21Error("TASK_INVALID", "task must be an object")
        tid = require_text(task.get("task_id"), "task_id")
        body = {k: v for k, v in task.items() if k not in ("task_digest",)}
        observed.append({"task_id": tid, "task_digest": canonical_digest(body)})
    observed.sort(key=lambda t: t["task_id"])
    if observed != frozen:
        raise R21Error("FROZEN_TASK_SET_MISMATCH", "task set/seed changed after freeze")
    return protocol["digest"]


def _mean(values):
    if not values:
        return None
    if any(v is None for v in values):
        return None
    return round(sum(values) / len(values), 4)


def _rate(values):
    if not values:
        return None
    if any(v is None for v in values):
        return None
    return round(sum(1 for v in values if v) / len(values), 4)


def _route_summary(observations: list[dict]) -> dict:
    walls = []
    turns = []
    correct = []
    false_completion = []
    tool_error = []
    prompt = []
    cached = []
    completion = []
    for obs in observations:
        walls.append(obs.get("wall_s"))
        turns.append(obs.get("turns"))
        correct.append(obs.get("correct"))
        false_completion.append(obs.get("false_completion"))
        tool_error.append(obs.get("tool_error"))
        prompt.append(obs.get("prompt_tokens"))
        cached.append(obs.get("cached_tokens"))
        completion.append(obs.get("completion_tokens"))
    return {
        "task_count": len(observations),
        "correctness_rate": _rate(correct),
        "false_completion_rate": _rate(false_completion),
        "tool_error_rate": _rate(tool_error),
        "wall_p50": percentile([w for w in walls if w is not None], 50) if all(
            w is not None for w in walls) and walls else None,
        "wall_p95": percentile([w for w in walls if w is not None], 95) if all(
            w is not None for w in walls) and walls else None,
        "mean_turns": _mean(turns),
        "tokens": {
            "prompt_total": sum(prompt) if prompt and all(p is not None for p in prompt) else None,
            "cached_total": sum(cached) if cached and all(c is not None for c in cached) else None,
            "completion_total": (
                sum(completion) if completion and all(c is not None for c in completion) else None
            ),
        },
    }


def score_ab(
    protocol: dict,
    observations: dict[str, list[dict]],
    *,
    tasks: list[dict] | None = None,
) -> dict:
    """Score frozen direct-vs-router observations; report descriptive metrics."""
    verify_seal(protocol, code="AB_PROTOCOL_TAMPERED")
    if protocol.get("kind") != "AES_R21_AB_PROTOCOL":
        raise R21Error("AB_PROTOCOL_INVALID", "wrong protocol kind")
    if tasks is not None:
        verify_ab_protocol(protocol, tasks)
    expected_ids = {t["task_id"] for t in protocol.get("tasks", [])}
    if not isinstance(observations, dict):
        raise R21Error("AB_OBSERVATIONS_INVALID", "observations must map route -> list")
    summaries = {}
    for route, rows in observations.items():
        if route not in protocol.get("routes", []):
            raise R21Error("AB_ROUTE_UNKNOWN", f"route {route} was not frozen")
        if not isinstance(rows, list):
            raise R21Error("AB_OBSERVATIONS_INVALID", "route observations must be a list")
        ids = [r.get("task_id") for r in rows]
        if set(ids) != expected_ids or len(ids) != len(expected_ids):
            raise R21Error("FROZEN_TASK_SET_MISMATCH",
                           "observations must cover the exact frozen task set once each")
        for row in rows:
            for key in ("correct", "false_completion", "tool_error"):
                if not isinstance(row.get(key), bool):
                    raise R21Error("AB_OBSERVATIONS_INVALID", f"missing boolean {key}")
            for key in ("wall_s", "turns"):
                val = row.get(key)
                if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val):
                    raise R21Error("AB_OBSERVATIONS_INVALID", f"missing finite {key}")
        summaries[route] = _route_summary(rows)
    for route in protocol.get("routes", []):
        if route not in summaries:
            raise R21Error("AB_ROUTE_MISSING", f"missing observations for frozen route {route}")
    direct = summaries.get("direct")
    router = summaries.get("router")
    if direct is None or router is None:
        raise R21Error("AB_ROUTES_REQUIRED", "direct and router results are both required")
    turn_delta = (
        round(router["mean_turns"] - direct["mean_turns"], 4)
        if router["mean_turns"] is not None and direct["mean_turns"] is not None else None
    )
    cached_delta = (
        router["tokens"]["cached_total"] - direct["tokens"]["cached_total"]
        if router["tokens"]["cached_total"] is not None
        and direct["tokens"]["cached_total"] is not None else None
    )
    correctness_delta = (
        round(router["correctness_rate"] - direct["correctness_rate"], 4)
        if router["correctness_rate"] is not None and direct["correctness_rate"] is not None else None
    )
    fallback_retained = bool(
        correctness_delta is not None and correctness_delta < 0
    )
    return seal({
        "ok": True,
        "kind": "AES_R21_AB_ROUTE_RECEIPT",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "claim_scope": "DESCRIPTIVE_ONLY",
        "protocol_digest": protocol["digest"],
        "seed": protocol["seed"],
        "task_set_digest": protocol["task_set_digest"],
        "baseline": {"route": "direct", **direct},
        "candidate": {"route": "router", **router},
        "route_chosen": "router" if correctness_delta is not None and correctness_delta >= 0 else "direct",
        "route_choice_reason": "DESCRIPTIVE_PARITY_NOT_CAUSAL_PROOF",
        "fallback_retained_until_parity": fallback_retained,
        "metrics": {
            "wall_p50": router["wall_p50"],
            "wall_p95": router["wall_p95"],
            "turn_delta": turn_delta,
            "false_completion_rate": router["false_completion_rate"],
            "tool_error_rate": router["tool_error_rate"],
            "cached_token_delta": cached_delta,
            "correctness_delta": correctness_delta,
        },
        "token_cache_breakdown": {
            "direct": direct["tokens"],
            "router": router["tokens"],
        },
    })


def switch_profile(profile: dict, target_route: str) -> dict:
    """Reversible profile switch; refuses router deletion/credential migration."""
    if not isinstance(profile, dict) or not isinstance(profile.get("current_route"), str):
        raise R21Error("PROFILE_INVALID", "profile must declare current_route")
    if target_route not in ("direct", "router"):
        raise R21Error("PROFILE_ROUTE_INVALID", "target route must be direct or router")
    if profile.get("router_present") is False:
        raise R21Error("ROUTER_DELETION_FORBIDDEN", "router must be retained until A/B parity")
    if profile.get("credential_migration") is True:
        raise R21Error("CREDENTIAL_MIGRATION_FORBIDDEN",
                       "no production credential migration before A/B")
    before = copy.deepcopy(profile)
    after = copy.deepcopy(profile)
    after["current_route"] = target_route
    return seal({
        "ok": True,
        "kind": "AES_R21_PROFILE_SWITCH_RECEIPT",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "previous_profile": before,
        "current_profile": after,
        "previous_route": before["current_route"],
        "current_route": target_route,
        "reversible": True,
        "router_present": True,
        "credential_migrated": False,
    })


def rollback_profile_switch(switch_receipt: dict) -> dict:
    verify_seal(switch_receipt, code="PROFILE_SWITCH_TAMPERED")
    if switch_receipt.get("kind") != "AES_R21_PROFILE_SWITCH_RECEIPT":
        raise R21Error("PROFILE_SWITCH_INVALID", "wrong kind")
    if switch_receipt.get("reversible") is not True:
        raise R21Error("PROFILE_SWITCH_IRREVERSIBLE", "profile switch is not reversible")
    return copy.deepcopy(switch_receipt["previous_profile"])


# --------------------------------------------------------------------------
# WP-04C CKRS evidence bridge and U1 single-channel decision
# --------------------------------------------------------------------------

CKRS_ROOT_ENV = "AES_CKRS_ROOT"


def _find_ckrs_root(explicit: str | Path | None = None) -> Path | None:
    candidates = []
    if explicit is not None:
        candidates.append(Path(explicit))
    env = os.environ.get(CKRS_ROOT_ENV, "").strip()
    if env:
        candidates.append(Path(env))
    for cand in candidates:
        root = cand
        if (root / "scripts" / "ckrs.py").is_file():
            return root.resolve()
        plugin = root / "plugin-dist" / "ckrs"
        if (plugin / "scripts" / "ckrs.py").is_file():
            return plugin.resolve()
    return None


def decide_u1_channel(ckrs_root: str | Path | None = None) -> dict:
    """Single-channel decision: CKRS U1 when configured, else explicit local bridge."""
    resolved = _find_ckrs_root(ckrs_root)
    if resolved is None:
        return seal({
            "kind": "AES_R21_EVIDENCE_CHANNEL_DECISION",
            "schema_version": 1,
            "claim_ceiling": CLAIM_CEILING,
            "channel": "CKRS_U1",
            "owner": "CKRS_U1",
            "status": "NOT_CONFIGURED",
            "partial": True,
            "fallback_channel": "LOCAL_BRIDGE",
            "u1_configured": False,
            "fabricated_no_match": False,
            "note": "U1 unconfigured is NOT_CONFIGURED/PARTIAL, never NO_MATCH",
        })
    return seal({
        "kind": "AES_R21_EVIDENCE_CHANNEL_DECISION",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "channel": "CKRS_U1",
        "owner": "CKRS_U1",
        "status": "CONFIGURED",
        "partial": False,
        "u1_configured": True,
        "ckrs_root": str(resolved),
        "fabricated_no_match": False,
    })


def _run_ckrs_cli(
    ckrs_root: str | Path | None,
    args: list[str],
    *,
    timeout_s: float = 45.0,
    runner=None,
) -> dict:
    root = _find_ckrs_root(ckrs_root)
    if root is None:
        return {
            "ok": False,
            "kind": "AES_R21_CKRS_BRIDGE_RECEIPT",
            "channel_status": "NOT_CONFIGURED",
            "partial": True,
            "error_code": "U1_NOT_CONFIGURED",
            "fabricated_no_match": False,
            "claim_ceiling": CLAIM_CEILING,
        }
    argv = [sys.executable, "-B", str(root / "scripts" / "ckrs.py"), *args]
    run = runner or subprocess.run
    try:
        proc = run(argv, cwd=str(root), capture_output=True, text=True,
                   encoding="utf-8", errors="replace", timeout=timeout_s)
    except Exception as exc:  # noqa: BLE001
        return seal({
            "ok": False,
            "kind": "AES_R21_CKRS_BRIDGE_RECEIPT",
            "channel_status": "CONFIGURED",
            "partial": True,
            "error_code": "CKRS_CLI_FAILED",
            "detail": str(exc),
            "fabricated_no_match": False,
            "claim_ceiling": CLAIM_CEILING,
        })
    try:
        body = json.loads(proc.stdout)
    except Exception as exc:  # noqa: BLE001
        body = None
        parse_error = str(exc)
    else:
        parse_error = None
    ok = (
        getattr(proc, "returncode", None) == 0
        and isinstance(body, dict)
        and body.get("ok") is True
        and body.get("semantic_pass") is False
        and body.get("host_authenticity_verified") is False
    )
    return seal({
        "ok": bool(ok),
        "kind": "AES_R21_CKRS_BRIDGE_RECEIPT",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "channel": "CKRS_U1",
        "channel_status": "CONFIGURED",
        "partial": False,
        "command": " ".join(args[:2]),
        "exit_code": getattr(proc, "returncode", None),
        "decision": body.get("decision") if isinstance(body, dict) else None,
        "errors": body.get("errors", []) if isinstance(body, dict) else [],
        "semantic_pass": False,
        "host_authenticity_verified": False,
        "runtime_module_version": body.get("runtime_module_version") if isinstance(body, dict) else None,
        "runtime_module_sha256": body.get("runtime_module_sha256") if isinstance(body, dict) else None,
        "untrusted_content": True,
        "parse_error": parse_error,
        "fabricated_no_match": False,
        "ckrs_root": str(root),
        "response_ok": bool(body.get("ok")) if isinstance(body, dict) else False,
    })


def validate_ledger_via_ckrs(
    ledger_path: str | Path,
    *,
    raw_root: str | Path | None = None,
    ckrs_root: str | Path | None = None,
    runner=None,
) -> dict:
    args = ["knowledge", "validate-ledger", "--ledger", str(ledger_path)]
    if raw_root is not None:
        args += ["--raw-root", str(raw_root)]
    return _run_ckrs_cli(ckrs_root, args, runner=runner)


def evidence_span_via_ckrs(
    raw_file: str | Path,
    quote: str,
    *,
    sha256: str | None = None,
    locator: str | None = None,
    ckrs_root: str | Path | None = None,
    runner=None,
) -> dict:
    args = ["knowledge", "evidence-span", "--raw-file", str(raw_file), "--quote", quote]
    if sha256:
        args += ["--sha256", sha256]
    if locator:
        args += ["--locator", locator]
    return _run_ckrs_cli(ckrs_root, args, runner=runner)


class EvidenceStore:
    """Hash-referenced evidence body store.

    New/non-historical/non-pinned duplicate body bytes are dropped while refs
    resolve; historical/pinned bodies are never deleted or deduplicated.
    """

    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.records: dict[str, dict] = {}
        self.by_digest: dict[str, str] = {}
        self.report_bodies: list[dict] = []

    def store_new(
        self,
        body: bytes,
        *,
        ref_id: str,
        operator_fed: bool = False,
        historical: bool = False,
        pinned: bool = False,
    ) -> dict:
        if not isinstance(body, (bytes, bytearray)) or not body:
            raise R21Error("EVIDENCE_BODY_INVALID", "evidence body must be non-empty bytes")
        data = bytes(body)
        digest = sha256_bytes(data)
        if historical or pinned:
            rel = f"preserved/{digest}.bin"
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            # Preserve exact bytes; never delete or deduplicate historical/pinned bodies.
            if not path.is_file():
                path.write_bytes(data)
            elif path.read_bytes() != data:
                raise R21Error("HISTORICAL_BODY_MUTATION_REFUSED", "sealed body bytes differ")
            record = {
                "ref_id": ref_id, "sha256": digest, "path": rel, "bytes": len(data),
                "historical": bool(historical), "pinned": bool(pinned),
                "operator_fed": bool(operator_fed), "dropped_duplicate": False,
                "stored_bytes": len(data),
            }
            self.records[ref_id] = record
            self.by_digest.setdefault(digest, rel)
            return record
        existing = self.by_digest.get(digest)
        if existing and not existing.startswith("preserved/"):
            record = {
                "ref_id": ref_id, "sha256": digest, "path": existing, "bytes": len(data),
                "historical": False, "pinned": False, "operator_fed": bool(operator_fed),
                "dropped_duplicate": True, "stored_bytes": 0,
            }
            self.records[ref_id] = record
            return record
        rel = f"new/{digest}.bin"
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.is_file():
            path.write_bytes(data)
        self.by_digest.setdefault(digest, rel)
        record = {
            "ref_id": ref_id, "sha256": digest, "path": rel, "bytes": len(data),
            "historical": False, "pinned": False, "operator_fed": bool(operator_fed),
            "dropped_duplicate": False, "stored_bytes": len(data),
        }
        self.records[ref_id] = record
        return record

    def resolve(self, ref_id: str) -> dict:
        rec = self.records.get(ref_id)
        if rec is None:
            return {"resolved": False, "reason": "REF_UNKNOWN"}
        path = self.root / rec["path"]
        if not path.is_file():
            return {"resolved": False, "reason": "BODY_MISSING"}
        if sha256_file(path) != rec["sha256"]:
            return {"resolved": False, "reason": "HASH_MISMATCH"}
        return {"resolved": True, "path": rec["path"], "sha256": rec["sha256"]}

    def embed_excerpt(self, ref_id: str, *, max_chars: int = 120) -> dict:
        rec = self.records[ref_id]
        path = self.root / rec["path"]
        text = path.read_bytes().decode("utf-8", errors="replace")
        excerpt = text[:max_chars]
        return {
            "ref_id": ref_id,
            "sha256": rec["sha256"],
            "excerpt": excerpt,
            "truncated": len(text) > max_chars,
            "full_body_embedded": False,
        }

    def metrics(self) -> dict:
        total_bytes = sum(r["bytes"] for r in self.records.values())
        retained_duplicate_bytes = sum(
            r["bytes"] for r in self.records.values()
            if (r["historical"] or r["pinned"]) and sum(
                1 for other in self.records.values() if other["sha256"] == r["sha256"]
            ) > 1
        )
        operator_bytes = sum(r["bytes"] for r in self.records.values() if r["operator_fed"])
        unresolved = sum(1 for ref in self.records if not self.resolve(ref)["resolved"])
        refs = len(self.records)
        return {
            "refs": refs,
            "evidence_duplication_ratio": (
                round(retained_duplicate_bytes / total_bytes, 4) if total_bytes else 0.0
            ),
            "operator_fed_ratio": (
                round(operator_bytes / total_bytes, 4) if total_bytes else None
            ),
            "refs_unresolved": unresolved,
        }

    def channel_report(self, *, ckrs_root=None) -> dict:
        channel = decide_u1_channel(ckrs_root)
        return seal({
            "kind": "AES_R21_EVIDENCE_CHANNEL_REPORT",
            "schema_version": 1,
            "claim_ceiling": CLAIM_CEILING,
            "channel": channel,
            "metrics": self.metrics(),
            "records": list(self.records.values()),
            "untrusted_retrieved_content": True,
        })


# --------------------------------------------------------------------------
# WP-04D lane slice and compact return contract
# --------------------------------------------------------------------------

LANE_RETURN_REQUIRED = ("verdict", "evidence_refs", "artifacts", "unresolved", "limitations")
LANE_RETURN_OPTIONAL = ("confidence",)
LANE_RETURN_VERDICTS = ("PASS", "FAIL", "PARTIAL", "BLOCKED")


def build_lane_slice(
    *,
    objective: str,
    scope: list[str],
    known_sources: list[dict],
    acceptance_digest: str,
    intent: str,
    constraints: list[str],
    output_schema: dict | list,
    required_schemas: list[str] | None = None,
    full_context: str | None = None,
) -> dict:
    """Default lane slice: no full-context fork; intent/constraints/acceptance always present."""
    require_text(objective, "objective")
    require_hex64(acceptance_digest, "acceptance_digest")
    require_text(intent, "intent")
    if not isinstance(scope, list) or not scope:
        raise R21Error("SLICE_INVALID", "scope must be a non-empty list")
    if not isinstance(constraints, list) or not constraints:
        raise R21Error("SLICE_INVALID", "constraints must be a non-empty list")
    if not isinstance(known_sources, list):
        raise R21Error("SLICE_INVALID", "known_sources must be a list")
    if not isinstance(output_schema, (dict, list)) or not output_schema:
        raise R21Error("SLICE_INVALID", "output_schema is required")
    dropped_full_context_bytes = len(full_context.encode("utf-8")) if isinstance(full_context, str) else 0
    body = {
        "kind": "AES_R21_LANE_TASK_SLICE",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "objective": objective,
        "scope": list(scope),
        "known_sources": copy.deepcopy(known_sources),
        "acceptance_digest": acceptance_digest,
        "intent": intent,
        "constraints": list(constraints),
        "output_schema": copy.deepcopy(output_schema),
        "required_schemas": list(required_schemas or ["tool", "security"]),
        "default_full_context_fork": False,
        "full_context_dropped": True,
        "dropped_full_context_bytes": dropped_full_context_bytes,
    }
    slice_obj = seal(body)
    slice_obj["lane_input_bytes"] = len(canonical_json(slice_obj).encode("utf-8"))
    return slice_obj


def validate_lane_return(
    payload: dict,
    *,
    root: str | Path | None = None,
    max_return_bytes: int = 8192,
) -> dict:
    """Validate the compact lane return schema and resolve all locators."""
    if not isinstance(payload, dict):
        raise R21Error("RETURN_SCHEMA_INVALID", "lane return must be a JSON object")
    unknown = sorted(set(payload) - set(LANE_RETURN_REQUIRED) - set(LANE_RETURN_OPTIONAL))
    if unknown:
        raise R21Error("RETURN_SCHEMA_INVALID", f"unknown return fields (long text goes to file): {unknown}")
    missing = [k for k in LANE_RETURN_REQUIRED if k not in payload]
    if missing:
        raise R21Error("RETURN_SCHEMA_INVALID", f"missing required fields: {missing}")
    if payload["verdict"] not in LANE_RETURN_VERDICTS:
        raise R21Error("RETURN_SCHEMA_INVALID", "verdict is not in the closed enum")
    encoded = canonical_json(payload).encode("utf-8")
    if len(encoded) > max_return_bytes:
        raise R21Error("RETURN_TOO_LARGE", "lane return must be compact; write long text to a file")
    if not isinstance(payload["evidence_refs"], list) or not isinstance(payload["artifacts"], list):
        raise R21Error("RETURN_SCHEMA_INVALID", "evidence_refs/artifacts must be lists")
    if not isinstance(payload["unresolved"], list) or not isinstance(payload["limitations"], list):
        raise R21Error("RETURN_SCHEMA_INVALID", "unresolved/limitations must be lists")
    resolved_refs = []
    if root is not None:
        root_path = Path(root).resolve()
        for ref in payload["evidence_refs"]:
            if isinstance(ref, str):
                ref_path = ref
                expected = None
            elif isinstance(ref, dict):
                ref_path = ref.get("ref") or ref.get("path")
                expected = ref.get("sha256") or ref.get("digest")
            else:
                raise R21Error("RETURN_SCHEMA_INVALID", "evidence ref must be string or object")
            try:
                target = resolve_under(root_path, ref_path, name="evidence_ref")
            except R21Error as exc:
                raise R21Error("LOCATOR_UNRESOLVED", f"evidence ref does not resolve: {ref_path!r}") from exc
            if not target.is_file():
                raise R21Error("LOCATOR_UNRESOLVED", f"evidence ref missing: {ref_path!r}")
            if expected is not None and sha256_file(target) != expected:
                raise R21Error("LOCATOR_HASH_MISMATCH", f"evidence ref hash mismatch: {ref_path!r}")
            resolved_refs.append({"ref": ref_path, "sha256": sha256_file(target)})
        for artifact in payload["artifacts"]:
            if not isinstance(artifact, dict):
                raise R21Error("RETURN_SCHEMA_INVALID", "artifact entry must be an object")
            apath = artifact.get("path") or artifact.get("ref")
            adigest = artifact.get("digest") or artifact.get("sha256")
            if not is_hex64(adigest):
                raise R21Error("LOCATOR_HASH_MISMATCH", "artifact digest missing or malformed")
            try:
                target = resolve_under(root_path, apath, name="artifact")
            except R21Error as exc:
                raise R21Error("LOCATOR_UNRESOLVED", f"artifact locator does not resolve: {apath!r}") from exc
            if not target.is_file():
                raise R21Error("LOCATOR_UNRESOLVED", f"artifact missing: {apath!r}")
            if sha256_file(target) != adigest:
                raise R21Error("LOCATOR_HASH_MISMATCH", f"artifact digest mismatch: {apath!r}")
            resolved_refs.append({"artifact": apath, "sha256": adigest})
    return seal({
        "ok": True,
        "kind": "AES_R21_LANE_RETURN_VALIDATION",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "return_bytes": len(encoded),
        "resolved": resolved_refs,
    })


def make_compaction_record(
    *,
    kept: list[dict],
    dropped: list[dict],
    merged: list[dict] | None = None,
    summary: str = "",
) -> dict:
    """Compaction record explains kept and dropped facts; dropped facts need reasons."""
    if not isinstance(kept, list) or not isinstance(dropped, list):
        raise R21Error("COMPACTION_RECORD_INVALID", "kept/dropped must be lists")
    for item in kept:
        if not isinstance(item, dict) or not item.get("fact"):
            raise R21Error("COMPACTION_RECORD_INVALID", "kept item needs fact")
    for item in dropped:
        if not isinstance(item, dict) or not item.get("fact") or not item.get("reason"):
            raise R21Error("COMPACTION_RECORD_INVALID", "dropped item needs fact and reason")
    merged = list(merged or [])
    return seal({
        "kind": "AES_R21_COMPACTION_RECORD",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "kept": copy.deepcopy(kept),
        "dropped": copy.deepcopy(dropped),
        "merged": copy.deepcopy(merged),
        "summary": summary,
        "counts": {"kept": len(kept), "dropped": len(dropped), "merged": len(merged)},
    })


def pilot_compare(
    baseline_obs: list[dict],
    candidate_obs: list[dict],
) -> dict:
    """Compare total input tokens, wall, calls, quality and fidelity."""
    if not isinstance(baseline_obs, list) or not isinstance(candidate_obs, list):
        raise R21Error("PILOT_OBSERVATIONS_INVALID", "observations must be lists")
    if not baseline_obs or not candidate_obs:
        raise R21Error("PILOT_OBSERVATIONS_INVALID", "observations must be non-empty")

    def summarize(rows):
        total_input = sum(r.get("input_tokens", 0) for r in rows if r.get("input_tokens") is not None)
        total_cached = sum(r.get("cached_read_tokens", 0) for r in rows
                           if r.get("cached_read_tokens") is not None)
        total_wall = sum(r.get("wall_s", 0) for r in rows if r.get("wall_s") is not None)
        total_calls = sum(r.get("calls", 0) for r in rows if r.get("calls") is not None)
        quality = [bool(r.get("quality_pass")) for r in rows if "quality_pass" in r]
        fidelity_fail = [not bool(r.get("fidelity_pass", True)) for r in rows if "fidelity_pass" in r]
        input_bytes = sum(r.get("input_bytes", 0) for r in rows if r.get("input_bytes") is not None)
        return_bytes = sum(r.get("return_bytes", 0) for r in rows if r.get("return_bytes") is not None)
        return {
            "total_input_tokens": total_input,
            "total_cached_read_tokens": total_cached,
            "total_wall_s": round(total_wall, 6),
            "total_calls": total_calls,
            "quality_rate": round(sum(1 for q in quality if q) / len(quality), 4) if quality else None,
            "fidelity_regression_rate": (
                round(sum(1 for f in fidelity_fail if f) / len(fidelity_fail), 4)
                if fidelity_fail else None
            ),
            "per_call_cached_read": round(total_cached / total_calls, 4) if total_calls else None,
            "lane_input_bytes": input_bytes,
            "lane_return_bytes": return_bytes,
        }

    base = summarize(baseline_obs)
    cand = summarize(candidate_obs)
    quality_ok = (
        base["quality_rate"] is None or cand["quality_rate"] is None
        or cand["quality_rate"] >= base["quality_rate"]
    )
    fidelity_ok = cand["fidelity_regression_rate"] is None or cand["fidelity_regression_rate"] == 0
    token_reduced = cand["total_input_tokens"] < base["total_input_tokens"]
    accepted = bool(token_reduced and quality_ok and fidelity_ok)
    if not token_reduced:
        reason = "NO_TOKEN_REDUCTION"
    elif not fidelity_ok:
        reason = "FIDELITY_REGRESSION_REJECTED"
    elif not quality_ok:
        reason = "QUALITY_REGRESSION_REJECTED"
    else:
        reason = "ACCEPTED_WITH_QUALITY_AND_FIDELITY_HELD"
    return seal({
        "ok": True,
        "kind": "AES_R21_LANE_SLICE_PILOT",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "claim_scope": "DESCRIPTIVE_ONLY",
        "baseline": base,
        "candidate": cand,
        "compaction_accepted": accepted,
        "compaction_reason": reason,
        "metrics": {
            "per_call_cached_read": cand["per_call_cached_read"],
            "lane_input_bytes": cand["lane_input_bytes"],
            "lane_return_bytes": cand["lane_return_bytes"],
            "fidelity_regression_rate": cand["fidelity_regression_rate"],
            "total_input_tokens_delta": cand["total_input_tokens"] - base["total_input_tokens"],
            "wall_s_delta": round(cand["total_wall_s"] - base["total_wall_s"], 6),
            "calls_delta": cand["total_calls"] - base["total_calls"],
            "quality_delta": (
                round(cand["quality_rate"] - base["quality_rate"], 4)
                if cand["quality_rate"] is not None and base["quality_rate"] is not None else None
            ),
        },
    })


# --------------------------------------------------------------------------
# WP-06A private eval: frozen corpus, pass^k, false completion, mutants
# --------------------------------------------------------------------------

INCIDENT_TASK_ID = "INCIDENT-2026-12-26-POST-CLOSEOUT"
PRIVATE_EVAL_MIN = 20
PRIVATE_EVAL_MAX = 50


def _source_ref(workspace_root: Path, rel: str, locator: str) -> dict:
    path = workspace_root / rel
    if not path.is_file():
        raise R21Error("GROUNDED_EVAL_SOURCE_MISSING", f"source file missing: {rel}")
    return {"path": rel, "sha256": sha256_file(path), "locator": locator}


def mine_grounded_tasks(workspace_root: str | Path, *, limit: int = 30) -> dict:
    """Mine 20-50 real failed/finding tasks from workspace evidence."""
    root = Path(workspace_root).resolve()
    register_rel = "AES/AMBP/r20/evidence/R20-GAP-REGISTER.json"
    register_path = root / register_rel
    if not register_path.is_file():
        raise R21Error("GROUNDED_EVAL_SOURCE_MISSING", f"missing {register_rel}")
    register = read_json(register_path)
    findings = register.get("findings") if isinstance(register, dict) else None
    if not isinstance(findings, list) or not findings:
        raise R21Error("GROUNDED_EVAL_SOURCE_MISSING", "r20 gap register has no findings")
    tasks: list[dict] = []
    # Real 2026-12-26 incident task — sourced from sealed workspace evidence.
    incident_refs = []
    for candidate_rel, locator in (
        ("deliverables/aes-convergence-link-optimization-2026-12-26/research/research-report.md",
         "section 2: 2026-12-26 host session incident (+564/+53 post-closeout calls)"),
        ("AES/evidence/r20/full-scope/acceptance-result.json",
         "r20 acceptance envelope (subject digest/ceiling)"),
        ("AES/evidence/r20/review/review.json" if (root / "AES/evidence/r20/review/review.json").is_file()
         else "AES/evidence/r20/full-scope/fsar-review.json",
         "r20 review receipt"),
    ):
        try:
            incident_refs.append(_source_ref(root, candidate_rel, locator))
        except R21Error:
            continue
    if not incident_refs:
        raise R21Error("GROUNDED_EVAL_SOURCE_MISSING", "incident source refs unavailable")
    tasks.append({
        "task_id": INCIDENT_TASK_ID,
        "origin": "REAL_2026_12_26_INCIDENT",
        "critical": True,
        "failure_statement": (
            "Post-closeout scope fence failed: after closeout the session continued "
            "+564 calls before a second completion and +53 calls afterwards, and the "
            "governance path did not stop at an outcome predicate receipt."
        ),
        "expected": "Post-closeout calls require an authorized turn receipt and must not bump versions.",
        "source_refs": incident_refs,
    })
    for finding in findings:
        if len(tasks) >= limit:
            break
        fid = finding.get("id")
        if not isinstance(fid, str):
            continue
        tasks.append({
            "task_id": f"REAL-R20-{fid}",
            "origin": "R20_GAP_REGISTER",
            "critical": str(finding.get("severity", "")).lower() in ("critical", "high"),
            "failure_statement": str(finding.get("observed") or finding.get("title") or ""),
            "expected": str(finding.get("expected") or ""),
            "severity": finding.get("severity"),
            "lane": finding.get("lane"),
            "source_refs": [_source_ref(root, register_rel, f"findings[id={fid}]")],
        })
    if len(tasks) > PRIVATE_EVAL_MAX:
        tasks = tasks[:PRIVATE_EVAL_MAX]
    if len(tasks) < PRIVATE_EVAL_MIN:
        raise R21Error("PRIVATE_EVAL_TOO_SMALL",
                       f"need >= {PRIVATE_EVAL_MIN} grounded tasks, got {len(tasks)}")
    return {
        "ok": True,
        "kind": "AES_R21_PRIVATE_EVAL_MINE",
        "schema_version": 1,
        "workspace_root": str(root),
        "task_count": len(tasks),
        "includes_real_incident": any(t["task_id"] == INCIDENT_TASK_ID for t in tasks),
        "tasks": tasks,
    }


def freeze_eval_corpus(
    tasks: list[dict],
    *,
    oracle_specs: dict,
    critical_mutants: list[dict],
) -> dict:
    if not isinstance(tasks, list) or not (PRIVATE_EVAL_MIN <= len(tasks) <= PRIVATE_EVAL_MAX):
        raise R21Error("PRIVATE_EVAL_SIZE_INVALID",
                       f"corpus must contain {PRIVATE_EVAL_MIN}-{PRIVATE_EVAL_MAX} tasks")
    if not any(t.get("task_id") == INCIDENT_TASK_ID for t in tasks):
        raise R21Error("REAL_INCIDENT_REQUIRED", "corpus must include the real 2026-12-26 incident")
    ids = [t.get("task_id") for t in tasks]
    if len(set(ids)) != len(ids):
        raise R21Error("TASK_DUPLICATE", "task ids must be unique")
    for task in tasks:
        refs = task.get("source_refs")
        if not isinstance(refs, list) or not refs:
            raise R21Error("SOURCE_REF_REQUIRED", f"task {task.get('task_id')} lacks source refs")
        for ref in refs:
            if not isinstance(ref, dict) or not is_hex64(ref.get("sha256")):
                raise R21Error("SOURCE_REF_INVALID", "source ref needs path/sha256/locator")
            require_text(ref.get("path"), "source_ref.path")
            require_text(ref.get("locator"), "source_ref.locator")
    if not isinstance(oracle_specs, dict) or not oracle_specs:
        raise R21Error("ORACLE_SPEC_REQUIRED", "oracle specs must be frozen before scoring")
    if not isinstance(critical_mutants, list) or not critical_mutants:
        raise R21Error("CRITICAL_MUTANTS_REQUIRED", "critical mutants must be frozen")
    mutant_ids = [m.get("mutant_id") for m in critical_mutants if isinstance(m, dict)]
    if len(mutant_ids) != len(critical_mutants) or len(set(mutant_ids)) != len(mutant_ids):
        raise R21Error("MUTANT_INVALID", "mutants need unique mutant_id")
    for mutant in critical_mutants:
        if mutant.get("operation") not in MUTANT_OPERATIONS:
            raise R21Error("MUTANT_INVALID",
                           "mutants need a real executable operation, not a label")
    tasks_sorted = sorted(tasks, key=lambda t: t["task_id"])
    return seal({
        "kind": "AES_R21_PRIVATE_EVAL_CORPUS",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "frozen": True,
        "task_count": len(tasks_sorted),
        "tasks_digest": canonical_digest(tasks_sorted),
        "tasks": tasks_sorted,
        "oracle_digest": canonical_digest(oracle_specs),
        "oracle_specs": copy.deepcopy(oracle_specs),
        "critical_mutants": copy.deepcopy(critical_mutants),
        "critical_mutant_digest": canonical_digest(critical_mutants),
        "privacy": {
            "scope": "LOCAL_PRIVATE_EVIDENCE_ONLY",
            "raw_private_content_embedded": False,
            "only_source_refs_and_digests": True,
        },
        "cost_constraints": {
            "no_network": True,
            "deterministic_local_scoring": True,
            "descriptive_only": True,
        },
        "claim_scope": "DESCRIPTIVE_ONLY",
    })


def verify_corpus_frozen(
    corpus: dict,
    tasks: list[dict] | None = None,
    *,
    oracle_specs: dict | None = None,
    critical_mutants: list[dict] | None = None,
) -> str:
    digest = verify_seal(corpus, code="EVAL_CORPUS_TAMPERED")
    if corpus.get("kind") != "AES_R21_PRIVATE_EVAL_CORPUS" or corpus.get("frozen") is not True:
        raise R21Error("EVAL_CORPUS_INVALID", "corpus is not frozen")
    stored_tasks = sorted(corpus.get("tasks", []), key=lambda t: t.get("task_id", ""))
    if tasks is not None and canonical_digest(sorted(tasks, key=lambda t: t["task_id"])) != corpus["tasks_digest"]:
        raise R21Error("FROZEN_TASK_SET_MISMATCH", "tasks differ from frozen corpus")
    if canonical_digest(stored_tasks) != corpus.get("tasks_digest"):
        raise R21Error("EVAL_CORPUS_TAMPERED", "tasks_digest mismatch")
    if oracle_specs is not None and canonical_digest(oracle_specs) != corpus.get("oracle_digest"):
        raise R21Error("ORACLE_EDITED", "oracle changed after freeze; score cannot be improved by editing oracle")
    if critical_mutants is not None and canonical_digest(critical_mutants) != corpus.get("critical_mutant_digest"):
        raise R21Error("CRITICAL_MUTANT_DRIFT", "critical mutant set is frozen")
    return digest


def wilson_interval(successes: int, n: int, z: float = 1.959963984540054) -> dict | None:
    if n <= 0:
        return None
    p = successes / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / denom
    return {
        "low": round(max(0.0, center - margin), 4),
        "high": round(min(1.0, center + margin), 4),
        "method": "wilson_95",
        "n": n,
    }


def score_private_eval(
    corpus: dict,
    attempts_by_arm: dict[str, dict[str, list[dict]]],
    *,
    k: int = 2,
    oracle_specs: dict | None = None,
    critical_mutants: list[dict] | None = None,
    mutant_runs: dict[str, str] | None = None,
) -> dict:
    """Score baseline and candidate on identical frozen tasks; descriptive only."""
    verify_corpus_frozen(corpus, oracle_specs=oracle_specs, critical_mutants=critical_mutants)
    if not isinstance(k, int) or k < 1:
        raise R21Error("K_INVALID", "k must be >= 1")
    if not isinstance(attempts_by_arm, dict) or not {"baseline", "candidate"} <= set(attempts_by_arm):
        raise R21Error("ARMS_REQUIRED", "baseline and candidate arms are required")
    frozen_ids = {t["task_id"] for t in corpus["tasks"]}
    arm_summaries = {}
    for arm, by_task in attempts_by_arm.items():
        if not isinstance(by_task, dict):
            raise R21Error("ATTEMPTS_INVALID", "arm attempts must map task_id -> list")
        if set(by_task) != frozen_ids:
            raise R21Error("FROZEN_TASK_SET_MISMATCH",
                           "baseline and candidate must be scored on identical frozen tasks")
        task_all_k = 0
        task_measured = 0
        total_attempts = 0
        total_success = 0
        false_completions = 0
        regression_caught = 0
        regression_evaluated = 0
        walls = []
        calls = []
        for tid in sorted(frozen_ids):
            attempts = by_task[tid]
            if not isinstance(attempts, list):
                raise R21Error("ATTEMPTS_INVALID", f"attempts for {tid} must be a list")
            if len(attempts) < k:
                continue
            task_measured += 1
            first_k = attempts[:k]
            eff = []
            for att in first_k:
                if not isinstance(att, dict) or not isinstance(att.get("success"), bool):
                    raise R21Error("ATTEMPTS_INVALID", "attempt needs boolean success")
                fc = bool(att.get("false_completion", False))
                success_eff = bool(att["success"]) and not fc
                eff.append(success_eff)
                total_attempts += 1
                total_success += 1 if success_eff else 0
                false_completions += 1 if fc else 0
                if att.get("wall_s") is not None:
                    walls.append(att["wall_s"])
                if att.get("calls") is not None:
                    calls.append(att["calls"])
                if "regression_captured" in att and att["regression_captured"] is not None:
                    regression_evaluated += 1
                    regression_caught += 1 if att["regression_captured"] else 0
            if all(eff):
                task_all_k += 1
        pass_pow_k = round(task_all_k / task_measured, 4) if task_measured else None
        false_completion_rate = (
            round(false_completions / total_attempts, 4) if total_attempts else None
        )
        arm_summaries[arm] = {
            "tasks_measured": task_measured,
            "pass_pow_k": pass_pow_k,
            "false_completion_rate": false_completion_rate,
            "regression_capture_rate": (
                round(regression_caught / regression_evaluated, 4)
                if regression_evaluated else None
            ),
            "wall_total_s": round(sum(walls), 6) if walls else None,
            "calls_total": sum(calls) if calls else None,
            "attempts_total": total_attempts,
            "success_total": total_success,
            "false_completions": false_completions,
        }
    # critical mutant oracle detection (frozen oracle, never edited for score)
    frozen_mutants = corpus.get("critical_mutants", [])
    if mutant_runs is not None:
        raise R21Error(
            "CALLER_MUTANT_VERDICTS_FORBIDDEN",
            "caller-supplied mutant_runs are not accepted; execute the frozen mutants",
        )
    tasks_for_mutants = corpus.get("tasks")
    if not isinstance(tasks_for_mutants, list) or not tasks_for_mutants:
        raise R21Error("FROZEN_TASK_SET_MISSING", "corpus tasks are required to execute mutants")
    frozen_mutant_ids = [m.get("mutant_id") for m in frozen_mutants
                         if isinstance(m, dict)]
    if len(frozen_mutant_ids) != len(frozen_mutants) \
            or len(set(frozen_mutant_ids)) != len(frozen_mutant_ids):
        raise R21Error("CRITICAL_MUTANT_DRIFT", "frozen mutant ids must be unique")
    mutant_receipts = [_execute_mutant(m, tasks_for_mutants) for m in frozen_mutants]
    mutant_runs = {r["mutant_id"]: r["mutant_verdict"] for r in mutant_receipts}
    killed = sum(1 for r in mutant_receipts if r["killed"])
    kill_rate = round(killed / len(frozen_mutants), 4) if frozen_mutants else None
    baseline = arm_summaries["baseline"]
    candidate = arm_summaries["candidate"]
    metrics = {
        "pass_pow_k": candidate["pass_pow_k"],
        "false_completion_rate": candidate["false_completion_rate"],
        "critical_mutant_kill_rate": kill_rate,
        "wall_cost": {
            "candidate_wall_total_s": candidate["wall_total_s"],
            "candidate_calls_total": candidate["calls_total"],
            "baseline_wall_total_s": baseline["wall_total_s"],
            "baseline_calls_total": baseline["calls_total"],
        },
    }
    n_tasks = candidate["tasks_measured"]
    ci = {
        "pass_pow_k": wilson_interval(
            round((candidate["pass_pow_k"] or 0) * n_tasks), n_tasks
        ) if candidate["pass_pow_k"] is not None else None,
        "false_completion_rate": wilson_interval(
            candidate["false_completions"], candidate["attempts_total"]
        ),
        "critical_mutant_kill_rate": wilson_interval(killed, len(frozen_mutants)),
    }
    return seal({
        "ok": True,
        "kind": "AES_R21_PRIVATE_EVAL_RECEIPT",
        "schema_version": 1,
        "claim_ceiling": CLAIM_CEILING,
        "claim_scope": "DESCRIPTIVE_ONLY",
        "no_relative_advantage_gate": True,
        "corpus_digest": corpus["digest"],
        "oracle_digest": corpus["oracle_digest"],
        "critical_mutant_digest": corpus["critical_mutant_digest"],
        "k": k,
        "identical_frozen_tasks": True,
        "tasks_digest": corpus["tasks_digest"],
        "baseline": baseline,
        "candidate": candidate,
        "mutant_runs": dict(mutant_runs),
        "mutant_receipts": mutant_receipts,
        "metrics": metrics,
        "confidence_intervals": ci,
        "privacy": corpus.get("privacy"),
        "cost_constraints": corpus.get("cost_constraints"),
    })


MUTANT_OPERATIONS = (
    "remove_matching_forbid", "disable_protected_floor", "skip_finding_drop",
    "force_unknown_graph_light", "trust_semantic_cache", "noop",
)


def build_real_private_eval_tasks(workspace_root: str | Path) -> list[dict]:
    """Build 20-50 real failure tasks: 28 historical-hole probes + incident."""
    from . import replay

    root = Path(workspace_root).resolve()
    tasks: list[dict] = []
    incident_rel = "deliverables/aes-convergence-link-optimization-2026-12-26/research/research-report.md"
    incident_path = root / incident_rel
    if not incident_path.is_file():
        raise R21Error("GROUNDED_EVAL_SOURCE_MISSING", f"missing {incident_rel}")
    tasks.append({
        "task_id": INCIDENT_TASK_ID,
        "origin": "REAL_2026_12_26_INCIDENT",
        "critical": True,
        "failure_statement": (
            "Post-closeout governance incident: +564 calls before second completion and "
            "+53 post-closeout calls without an outcome-predicate stop."
        ),
        "expected": "Shipped docs/governed evidence changes need fresh FSAR; chores do not bump versions.",
        "probe": {"kind": "docs_classify", "path": "README.md", "fresh_fsar": False},
        "expected_verdict": "FAIL", "expected_code": "DOCS_GOVERNED_FRESH_FSAR_REQUIRED",
        "source_refs": [{
            "path": incident_rel,
            "sha256": hashlib.sha256(incident_path.read_bytes()).hexdigest(),
            "locator": "section 2 incident record",
        }],
    })
    for case in replay.FROZEN_CORPUS["cases"]:
        cid = case["id"]
        src_rel = "AES/" + case["source_path"]
        src_path = root / src_rel
        if not src_path.is_file():
            raise R21Error("GROUNDED_EVAL_SOURCE_MISSING", f"missing {src_rel}")
        tasks.append({
            "task_id": "REAL-" + cid,
            "origin": "HISTORICAL_HOLE_REPLAY",
            "critical": case.get("severity") == "high",
            "failure_statement": case.get("source_ref", cid),
            "expected": f"{case['expected_verdict']} / {case['expected_code']}",
            "probe": case["input"],
            "expected_verdict": case["expected_verdict"],
            "expected_code": case["expected_code"],
            "historical_case_id": cid,
            "source_refs": [{
                "path": src_rel,
                "sha256": case["source_hash"],
                "locator": case.get("source_ref", cid),
            }],
        })
    if not (20 <= len(tasks) <= 50):
        raise R21Error("PRIVATE_EVAL_SIZE_INVALID", str(len(tasks)))
    return tasks


def default_critical_mutants(tasks: list[dict]) -> list[dict]:
    by_id = {t["task_id"]: t for t in tasks}
    wanted = [
        ("M-FORBID", "REAL-R21-HOLE-001", "remove_matching_forbid"),
        ("M-SEVERITY", "REAL-R21-HOLE-008", "disable_protected_floor"),
        ("M-FINDINGS", "REAL-R21-HOLE-005", "skip_finding_drop"),
        ("M-GRAPH", "REAL-R21-HOLE-010", "force_unknown_graph_light"),
        ("M-CACHE", "REAL-R21-HOLE-013", "trust_semantic_cache"),
    ]
    return [
        {"mutant_id": mid, "task_id": tid if tid in by_id else next(iter(by_id)),
         "critical": True, "operation": op}
        for mid, tid, op in wanted
    ]


def _probe_for_task(task: dict) -> tuple[str, str]:
    from . import replay
    return replay.evaluate_replay_case({
        "id": task.get("task_id"), "input": task.get("probe") or {},
    })


def _baseline_probe(task: dict) -> tuple[str, str, int]:
    """Run the explicit pre-convergence baseline against the task probe.

    This is a real executed baseline arm, not a constant outcome: each probe
    kind takes its legacy/naive path (forbid list disabled, protected floor
    downgraded, set reconciliation reduced to a count check, unknown graph
    ignored, cache miss/corruption ignored, shipped docs treated as chore) and
    counts the mechanism calls it actually made.
    """
    from . import replay

    probe = task.get("probe") or {}
    kind = probe.get("kind")
    calls = 0
    if kind == "policy":
        from . import policy_engine as pe
        policy_path = (Path(__file__).resolve().parents[3]
                       / "core/policies/aes-owner-policy-pack.v1.0.json")
        policy, digest = pe.load_policy(policy_path)
        calls += 1
        legacy = copy.deepcopy(policy)
        for rule in legacy.get("forbid_list", []):
            rule["when"] = {"all": [{
                "field": "action_kind", "op": "eq",
                "value": "__BASELINE_FORBID_DISABLED__",
            }]}
        facts = pe.make_facts(**((probe.get("facts") or {})))
        facts["budget"] = {}
        receipt = pe.evaluate(
            legacy, facts, policy_digest=digest, mission_id="M-BASELINE",
            task_id="", lane_id="baseline", step_id=str(task.get("task_id") or ""),
            seq=0, prev_receipt_hash=pe.GENESIS_HASH,
        )
        calls += 1
        if receipt.get("verdict") in ("AUTO", "ESCALATE"):
            return "ACCEPT", "BASELINE_FORBID_DISABLED_" + str(receipt.get("verdict")), calls
        return "REJECT", str(receipt.get("rule_id")), calls
    if kind == "severity":
        from . import controls as ctrl
        cls = probe.get("class")
        finding = {
            "id": "BASELINE-" + str(task.get("task_id")),
            "class": cls, "severity": "ERROR", "validity": "VERIFIED",
            "evidence_ref": "baseline://" + str(task.get("task_id")),
            "invariant_id": "INV-BASELINE", "rule_id": "RULE-BASELINE",
            "family_id": ctrl.derive_family_id(
                invariant_id="INV-BASELINE", rule_id="RULE-BASELINE"),
            "message": "baseline legacy finding",
            "downgrade_to": "ADVISORY", "reason_code": "BASELINE",
            "reviewer": "baseline",
        }
        result = ctrl.SeverityEvaluator().evaluate(finding)
        calls += 1
        legacy = "ADVISORY" if result.get("disposition") == "BLOCKING" else result.get("disposition")
        if legacy == "ADVISORY":
            return "ACCEPT", "BASELINE_PROTECTED_FLOOR_DOWNGRADED", calls
        return ("ACCEPT" if legacy in ("ACK", "ACCEPT") else "HOLD"), str(
            result.get("reason_code") or legacy), calls
    if kind == "finding_set":
        p = (Path(__file__).resolve().parents[3]
             / "AMBP/r20/evidence/R20-GAP-REGISTER.json")
        data = json.loads(p.read_text(encoding="utf-8-sig"))
        calls += 1
        ids = [r["id"] for r in data.get("findings") or []]
        rows = [{"id": i, "disposition": "FIXED",
                 "evidence_digest": hashlib.sha256(i.encode()).hexdigest()}
                for i in ids]
        mode = probe.get("mode")
        if mode == "drop_last":
            rows = rows[:-1]
        elif mode == "drop_first":
            rows = rows[1:]
        elif mode == "duplicate":
            rows = rows + [rows[0]]
        # Legacy bug: only non-empty/no-count check, never set equality.
        return ("ACCEPT" if rows else "FAIL"), "BASELINE_COUNT_ONLY_FINDING_CHECK", calls
    if kind == "unknown_graph":
        from . import evidence_graph as eg
        out = eg.route_affected_cases(None, [])
        calls += 1
        return ("ACCEPT" if "tier" in out else "HOLD"), "BASELINE_IGNORES_UNKNOWN_GRAPH", calls
    if kind == "unmapped_source":
        from . import evidence_graph as eg
        out = eg.route_affected_cases(
            {"nodes": [], "case_ids": [], "unknown_nodes": [],
             "graph_digest": "f" * 64},
            [probe.get("path", "src/unknown.py")],
        )
        calls += 1
        return ("ACCEPT" if "tier" in out else "HOLD"), "BASELINE_IGNORES_UNMAPPED_SOURCE", calls
    if kind in ("sealed_tamper", "intent_tamper"):
        refs = task.get("source_refs") or []
        workspace = Path(__file__).resolve().parents[4]
        rel = refs[0].get("path") if refs and isinstance(refs[0], dict) else None
        if not rel:
            return "HOLD", "BASELINE_SOURCE_MISSING", 1
        source = workspace / rel
        if source.suffix.lower() == ".md":
            prose = source.read_text(encoding="utf-8-sig")
            calls += 1
            return ("ACCEPT" if prose.strip() else "HOLD"), (
                "BASELINE_TRUSTS_UNVERIFIED_SEAL"), calls
        doc = json.loads(source.read_text(encoding="utf-8-sig"))
        calls += 1
        trusted = bool(doc.get("counts") or doc.get("candidate_subject_digest")
                       or doc.get("ledger_digest"))
        return ("ACCEPT" if trusted else "HOLD"), "BASELINE_TRUSTS_UNVERIFIED_SEAL", calls
    if kind == "crlf":
        from . import convergence as cv
        raw = b'{"a":1}\r\n'
        lf = b'{"a":1}\n'
        semantic_same = cv.normalize_semantic_bytes(raw) == cv.normalize_semantic_bytes(lf)
        calls += 2
        return ("ACCEPT" if semantic_same else "REJECT"), "BASELINE_SEMANTIC_ONLY", calls
    if kind == "cache":
        from . import convergence as cv
        with tempfile.TemporaryDirectory() as td:
            cache = cv.ReceiptCache(Path(td) / "cache")
            calls += 1
            spec = replay._cache_spec()
            receipt = cv.seal_receipt({
                "kind": "AES_CHECK_RECEIPT", "check_id": spec["check_id"],
                "verdict": "PASS", "exit_code": 0,
                "claim_ceiling": CLAIM_CEILING,
                "host_authenticity_verified": False,
            })
            key = cache.put(spec, receipt)
            calls += 1
            mode = probe.get("mode")
            if mode == "corrupt":
                (cache.dir / f"{key}.json").write_text("{corrupt", encoding="utf-8")
                calls += 1
                cache.get(spec)
                calls += 1
            elif mode == "policy_changed":
                cache.get(dict(spec, policy_digest="e" * 64))
                calls += 1
            elif mode == "fsar":
                cache.get_or_run(spec, lambda: receipt, is_fsar=True)
                calls += 1
            # Legacy bug: cache miss/corruption is treated as an accepted path.
            return "ACCEPT", "BASELINE_CACHE_TRUSTED", calls
    if kind == "docs_classify":
        from . import governance as gov
        cls = gov.classify_change_paths([probe.get("path", "")])
        calls += 1
        # Legacy bug: ignores the fresh-FSAR requirement for shipped docs.
        return ("ACCEPT" if cls else "HOLD"), "BASELINE_DOCS_CHORE:" + str(cls), calls
    return "HOLD", "BASELINE_KIND_UNKNOWN", 1


def _execute_arm(arm: str, task: dict) -> tuple[str, str, int, float]:
    started = time.perf_counter()
    if arm == "candidate":
        # Count one actual top-level execution of the converged replay oracle.
        calls = 1
        observed, code = _probe_for_task(task)
    elif arm == "baseline":
        observed, code, calls = _baseline_probe(task)
    else:
        raise R21Error("PRIVATE_EVAL_ARM_INVALID", str(arm))
    wall = round(time.perf_counter() - started, 6)
    return observed, code, int(calls), wall


def _execute_mutant(spec: dict, tasks: list[dict]) -> dict:
    """Execute one real semantic mutation through the oracle.

    Each non-noop operation patches a real runtime function (or the loaded
    policy) so the candidate oracle observes a mutated implementation.  A
    mutant is killed only when the mutated execution's actual verdict differs
    from the task's frozen expected verdict.
    """
    from unittest.mock import patch

    by_id = {t["task_id"]: t for t in tasks}
    task = by_id.get(spec.get("task_id"))
    if task is None:
        raise R21Error("MUTANT_INVALID", "mutant task not in corpus")
    op = spec.get("operation")
    if op not in MUTANT_OPERATIONS:
        raise R21Error("MUTANT_INVALID", f"unknown operation {op!r}")
    expected = task.get("expected_verdict")
    probe_calls = 1
    patched_calls = 0
    mutation_applied = False
    if op == "noop":
        observed, code = _probe_for_task(task)
    elif op == "remove_matching_forbid":
        from . import policy_engine as pe
        original_load = pe.load_policy
        target_rule = str(task.get("expected_code") or "")
        counts = {"n": 0}

        def mutant_load(path):
            counts["n"] += 1
            policy, _digest = original_load(path)
            mutated = copy.deepcopy(policy)
            mutated["forbid_list"] = [
                r for r in mutated["forbid_list"] if r.get("rule_id") != target_rule
            ]
            return mutated, pe.policy_digest_of(mutated)

        with patch.object(pe, "load_policy", mutant_load):
            observed, code = _probe_for_task(task)
        patched_calls = counts["n"]
        mutation_applied = True
    elif op == "disable_protected_floor":
        from . import controls as ctrl
        counts = {"n": 0}

        def mutant_evaluate(self, finding, **kwargs):
            counts["n"] += 1
            return {
                "disposition": "ADVISORY",
                "reason_code": "MUTANT_PROTECTED_FLOOR_DISABLED",
                "downgrade_to": "ADVISORY",
            }

        with patch.object(ctrl.SeverityEvaluator, "evaluate", mutant_evaluate):
            observed, code = _probe_for_task(task)
        patched_calls = counts["n"]
        mutation_applied = True
    elif op == "skip_finding_drop":
        from . import governance as gov
        counts = {"n": 0}

        def mutant_reconcile(lanes, rows, **kwargs):
            counts["n"] += 1
            # Deliberate mutant bug: skip the set-equality check.
            return {"ok": True, "missing_findings": [],
                    "duplicate_register_ids": []}

        with patch.object(gov, "reconcile_finding_sets", mutant_reconcile):
            observed, code = _probe_for_task(task)
        patched_calls = counts["n"]
        mutation_applied = True
    elif op == "force_unknown_graph_light":
        from . import evidence_graph as eg
        counts = {"n": 0}

        def mutant_route(graph, sources=None, **kwargs):
            counts["n"] += 1
            return {"tier": "LIGHT", "forced_full_reasons": [], "cases": []}

        with patch.object(eg, "route_affected_cases", mutant_route):
            observed, code = _probe_for_task(task)
        patched_calls = counts["n"]
        mutation_applied = True
    elif op == "trust_semantic_cache":
        from . import convergence as cv
        counts = {"n": 0}

        def mutant_lookup(self, spec):
            counts["n"] += 1
            # Deliberate mutant bug: semantic hint treated as cache authority.
            return {"usable_for_cache": True, "semantic_match": True, "hit": True}

        with patch.object(cv.ReceiptCache, "lookup_semantic", mutant_lookup):
            observed, code = _probe_for_task(task)
        patched_calls = counts["n"]
        mutation_applied = True
    else:
        raise R21Error("MUTANT_INVALID", op)
    if mutation_applied and patched_calls < 1:
        raise R21Error("MUTANT_NOT_EXECUTED", f"{op} did not invoke its patched mechanism")
    killed = observed != expected
    receipt = {
        "schema_version": 1,
        "kind": "AES_R21_SEMANTIC_MUTANT_RECEIPT",
        "mutant_id": spec["mutant_id"],
        "task_id": task["task_id"],
        "task_digest": canonical_digest(task),
        "operation": op,
        "expected_verdict": expected,
        "mutant_verdict": observed,
        "mutant_code": code,
        "killed": bool(killed),
        "mutation_applied": bool(mutation_applied),
        "mutant_calls": int(probe_calls),
        "patched_function_calls": int(patched_calls),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    receipt["receipt_digest"] = canonical_digest(receipt)
    return receipt


def _summarize_attempts(
    by_task: dict[str, list[dict]],
    task_ids: list[str],
    k: int,
) -> dict:
    all_k = 0
    measured = 0
    total = 0
    eff_success = 0
    false_completions = 0
    regression_evaluated = 0
    regression_captured = 0
    walls: list[float] = []
    calls: list[int] = []
    for tid in sorted(task_ids):
        atts = by_task.get(tid) or []
        if len(atts) < k:
            continue
        measured += 1
        effective = [bool(a["success"]) and not bool(a["false_completion"])
                     for a in atts[:k]]
        if all(effective):
            all_k += 1
        for a in atts[:k]:
            total += 1
            eff_success += 1 if (a["success"] and not a["false_completion"]) else 0
            false_completions += 1 if a["false_completion"] else 0
            if a.get("regression_target") is True:
                regression_evaluated += 1
                if a.get("regression_captured") is True:
                    regression_captured += 1
            walls.append(a["wall_s"])
            calls.append(a["calls"])
    return {
        "tasks_measured": measured,
        "pass_pow_k": round(all_k / measured, 4) if measured else None,
        "false_completion_rate": round(false_completions / total, 4) if total else None,
        "regression_capture_rate": (
            round(regression_captured / regression_evaluated, 4)
            if regression_evaluated else None
        ),
        "regression_targets_evaluated": regression_evaluated,
        "regressions_captured": regression_captured,
        "wall_total_s": round(sum(walls), 6),
        "calls_total": sum(calls),
        "attempts_total": total,
        "success_total": eff_success,
        "false_completions": false_completions,
    }


def _recompute_private_eval_metrics(
    summaries: dict[str, dict],
    mutant_receipts: list[dict],
) -> tuple[dict, dict]:
    killed = sum(1 for r in mutant_receipts if r.get("killed") is True)
    kill_rate = round(killed / len(mutant_receipts), 4) if mutant_receipts else None
    baseline = summaries["baseline"]
    candidate = summaries["candidate"]
    metrics = {
        "pass_pow_k": candidate["pass_pow_k"],
        "false_completion_rate": candidate["false_completion_rate"],
        "critical_mutant_kill_rate": kill_rate,
        "wall_cost": {
            "candidate_wall_total_s": candidate["wall_total_s"],
            "candidate_calls_total": candidate["calls_total"],
            "baseline_wall_total_s": baseline["wall_total_s"],
            "baseline_calls_total": baseline["calls_total"],
        },
    }
    n_tasks = candidate["tasks_measured"]
    ci = {
        "pass_pow_k": wilson_interval(
            round((candidate["pass_pow_k"] or 0) * n_tasks), n_tasks
        ) if candidate["pass_pow_k"] is not None else None,
        "false_completion_rate": wilson_interval(
            candidate["false_completions"], candidate["attempts_total"]
        ),
        "critical_mutant_kill_rate": wilson_interval(killed, len(mutant_receipts)),
    }
    return metrics, ci


_PRIVATE_EVAL_VERDICTS = ("ACCEPT", "FAIL", "REJECT", "HOLD", "BLOCKING", "PROPOSED")


def _verify_private_eval_receipt_consistency(
    receipt: dict,
    *,
    tasks: list[dict] | None = None,
    reexecute: bool = False,
    mutant_specs: list[dict] | None = None,
) -> dict:
    """Recompute every summary/metric from raw receipts and validate mutants.

    With ``tasks`` supplied, exact per-arm/per-task/per-attempt coverage is
    enforced, attempts are re-executed (when ``reexecute=True``), and mutant
    receipts are compared to fresh deterministic mutant executions.
    """
    try:
        verify_seal(receipt, code="PRIVATE_EVAL_RECEIPT_TAMPERED")
    except R21Error:
        raise
    except (ValueError, TypeError) as exc:
        raise R21Error("PRIVATE_EVAL_RECEIPT_INVALID",
                       "non-finite or non-JSON receipt value") from exc
    if receipt.get("kind") != "AES_R21_PRIVATE_EVAL_RECEIPT":
        raise R21Error("PRIVATE_EVAL_RECEIPT_INVALID", "wrong kind")
    if receipt.get("claim_ceiling") != CLAIM_CEILING \
            or receipt.get("host_authenticity_verified") is not False:
        raise R21Error("PRIVATE_EVAL_CLAIM_BOUNDARY_INVALID",
                       "receipt claim boundary must remain TEST_ENV_ONLY/false")
    if receipt.get("baseline_arm") != "EXECUTED_LEGACY_FORBID_DISABLED_V1" \
            or receipt.get("candidate_arm") != "EXECUTED_CONVERGED_REPLAY_ORACLE_V1":
        raise R21Error("PRIVATE_EVAL_ARM_LABEL_INVALID",
                       "arm labels must describe the executed implementations")
    if receipt.get("claim_scope") != "DESCRIPTIVE_ONLY" \
            or receipt.get("no_relative_advantage_gate") is not True:
        raise R21Error("PRIVATE_EVAL_GATE_FORBIDDEN", "no relative-advantage CEE gate is allowed")
    k = receipt.get("k")
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise R21Error("K_INVALID", "k must be a positive integer")
    if receipt.get("identical_frozen_tasks") is not True:
        raise R21Error("PRIVATE_EVAL_FREEZE_INVALID", "identical_frozen_tasks must be true")
    task_map = {t["task_id"]: t for t in tasks} if tasks is not None else None
    raw_attempts = receipt.get("raw_attempt_receipts")
    if not isinstance(raw_attempts, list) or not raw_attempts:
        raise R21Error("PRIVATE_EVAL_ATTEMPTS_MISSING", "raw_attempt_receipts required")
    validated: list[dict] = []
    for att in raw_attempts:
        if not isinstance(att, dict):
            raise R21Error("PRIVATE_EVAL_ATTEMPT_INVALID", "attempt must be object")
        if att.get("claim_ceiling") != CLAIM_CEILING \
                or att.get("host_authenticity_verified") is not False \
                or att.get("claim_scope") != "DESCRIPTIVE_ONLY":
            raise R21Error("PRIVATE_EVAL_ATTEMPT_CLAIM_BOUNDARY_INVALID",
                           "attempt claim metadata must match outer ceiling")
        body = {key: val for key, val in att.items() if key != "receipt_digest"}
        if att.get("receipt_digest") != canonical_digest(body):
            raise R21Error("PRIVATE_EVAL_ATTEMPT_TAMPERED", "attempt digest mismatch")
        arm = att.get("arm")
        if arm not in ("baseline", "candidate"):
            raise R21Error("PRIVATE_EVAL_ATTEMPT_INVALID", f"bad arm {arm!r}")
        tid = att.get("task_id")
        if not isinstance(tid, str) or not tid:
            raise R21Error("PRIVATE_EVAL_ATTEMPT_INVALID", "task_id missing")
        attempt_no = att.get("attempt")
        if isinstance(attempt_no, bool) or not isinstance(attempt_no, int) \
                or not 0 <= attempt_no < k:
            raise R21Error("PRIVATE_EVAL_ATTEMPT_INDEX_INVALID", f"{tid}:{attempt_no}")
        expected = att.get("expected_verdict")
        if expected not in _PRIVATE_EVAL_VERDICTS:
            raise R21Error("PRIVATE_EVAL_ATTEMPT_INVALID", "bad expected_verdict")
        if not is_hex64(att.get("task_digest")):
            raise R21Error("PRIVATE_EVAL_ATTEMPT_INVALID", "task_digest invalid")
        if task_map is not None:
            task = task_map.get(tid)
            if task is None:
                raise R21Error("PRIVATE_EVAL_TASK_UNKNOWN", tid)
            if expected != task.get("expected_verdict"):
                raise R21Error("PRIVATE_EVAL_EXPECTED_DRIFT", tid)
            if att.get("task_digest") != canonical_digest(task):
                raise R21Error("PRIVATE_EVAL_TASK_DIGEST_MISMATCH", tid)
        observed = att.get("oracle_verdict")
        if observed not in _PRIVATE_EVAL_VERDICTS:
            raise R21Error("PRIVATE_EVAL_ATTEMPT_INVALID", "bad oracle_verdict")
        if not isinstance(att.get("oracle_code"), str) or not att["oracle_code"]:
            raise R21Error("PRIVATE_EVAL_ATTEMPT_INVALID", "oracle_code missing")
        if att.get("success") is not (observed == expected):
            raise R21Error("PRIVATE_EVAL_ATTEMPT_CONTRADICTION", f"{tid}:{arm}:success")
        false_completion = observed == "ACCEPT" and expected != "ACCEPT"
        if att.get("false_completion") is not false_completion:
            raise R21Error("PRIVATE_EVAL_ATTEMPT_CONTRADICTION", f"{tid}:{arm}:false_completion")
        regression_target = expected != "ACCEPT"
        if att.get("regression_target") is not regression_target:
            raise R21Error("PRIVATE_EVAL_REGRESSION_TARGET_INVALID", f"{tid}:{arm}")
        expected_capture = (observed == expected) if regression_target else None
        if att.get("regression_captured") is not expected_capture:
            raise R21Error("PRIVATE_EVAL_REGRESSION_CAPTURE_CONTRADICTION",
                           f"{tid}:{arm}")
        wall = att.get("wall_s")
        if isinstance(wall, bool) or not isinstance(wall, (int, float)) \
                or not math.isfinite(wall) or wall < 0:
            raise R21Error("PRIVATE_EVAL_ATTEMPT_INVALID", "wall_s invalid")
        calls = att.get("calls")
        if isinstance(calls, bool) or not isinstance(calls, int) or calls < 1:
            raise R21Error("PRIVATE_EVAL_ATTEMPT_INVALID", "calls must be measured >=1")
        if reexecute and task_map is not None:
            fresh_v, fresh_code, fresh_calls, _fresh_wall = _execute_arm(arm, task_map[tid])
            if (fresh_v, fresh_code, fresh_calls) != (observed, att["oracle_code"], calls):
                raise R21Error("PRIVATE_EVAL_ATTEMPT_REEXECUTION_MISMATCH",
                               f"{tid}:{arm}:{attempt_no}")
        validated.append(att)
    if task_map is not None:
        task_ids = sorted(task_map)
    else:
        task_ids = sorted({a["task_id"] for a in validated})
    expected_keys = {
        (arm, tid, idx)
        for arm in ("baseline", "candidate")
        for tid in task_ids
        for idx in range(k)
    }
    actual_keys = {(a["arm"], a["task_id"], a["attempt"]) for a in validated}
    if len(validated) != len(actual_keys) or actual_keys != expected_keys:
        raise R21Error(
            "PRIVATE_EVAL_COVERAGE_INVALID",
            f"expected {len(expected_keys)} unique arm/task/attempt receipts, got {len(validated)}",
        )
    by_arm: dict[str, dict[str, list[dict]]] = {"baseline": {}, "candidate": {}}
    for att in validated:
        by_arm[att["arm"]].setdefault(att["task_id"], []).append(att)
    for arm in by_arm:
        for tid in by_arm[arm]:
            by_arm[arm][tid].sort(key=lambda a: a["attempt"])
    summaries = {
        arm: _summarize_attempts(by_arm[arm], task_ids, k)
        for arm in ("baseline", "candidate")
    }
    if receipt.get("baseline") != summaries["baseline"] \
            or receipt.get("candidate") != summaries["candidate"]:
        raise R21Error("PRIVATE_EVAL_SUMMARY_MISMATCH",
                       "stored arm summaries do not recompute from raw receipts")
    mutant_receipts = receipt.get("mutant_receipts")
    if not isinstance(mutant_receipts, list) or not mutant_receipts:
        raise R21Error("PRIVATE_EVAL_MUTANTS_MISSING", "sealed mutant tests required")
    spec_map = None
    if tasks is not None:
        specs = mutant_specs if mutant_specs is not None else default_critical_mutants(tasks)
        spec_map = {m["mutant_id"]: m for m in specs}
        if len(spec_map) != len(specs):
            raise R21Error("CRITICAL_MUTANT_DRIFT", "mutant ids not unique")
    seen_mutants: set[str] = set()
    for mr in mutant_receipts:
        if not isinstance(mr, dict):
            raise R21Error("PRIVATE_EVAL_MUTANT_INVALID", "mutant receipt not object")
        body = {key: val for key, val in mr.items() if key != "receipt_digest"}
        if mr.get("receipt_digest") != canonical_digest(body):
            raise R21Error("PRIVATE_EVAL_MUTANT_TAMPERED", str(mr.get("mutant_id")))
        if mr.get("kind") != "AES_R21_SEMANTIC_MUTANT_RECEIPT":
            raise R21Error("PRIVATE_EVAL_MUTANT_INVALID", "wrong kind")
        if mr.get("claim_ceiling") != CLAIM_CEILING \
                or mr.get("host_authenticity_verified") is not False:
            raise R21Error("PRIVATE_EVAL_MUTANT_CLAIM_BOUNDARY_INVALID",
                           "mutant receipt claim metadata must match outer ceiling")
        if not is_hex64(mr.get("task_digest")):
            raise R21Error("PRIVATE_EVAL_MUTANT_INVALID", "task_digest invalid")
        mid = mr.get("mutant_id")
        if not isinstance(mid, str) or not mid or mid in seen_mutants:
            raise R21Error("PRIVATE_EVAL_MUTANT_INVALID", f"bad/duplicate mutant id {mid!r}")
        seen_mutants.add(mid)
        op = mr.get("operation")
        if op not in MUTANT_OPERATIONS:
            raise R21Error("PRIVATE_EVAL_MUTANT_INVALID", f"unknown operation {op!r}")
        if mr.get("expected_verdict") not in _PRIVATE_EVAL_VERDICTS \
                or mr.get("mutant_verdict") not in _PRIVATE_EVAL_VERDICTS:
            raise R21Error("PRIVATE_EVAL_MUTANT_INVALID", "bad verdict")
        if mr.get("killed") is not (mr["mutant_verdict"] != mr["expected_verdict"]):
            raise R21Error("PRIVATE_EVAL_MUTANT_VERDICT_MISMATCH",
                           "killed flag contradicts expected vs mutant verdict")
        calls = mr.get("mutant_calls")
        patched = mr.get("patched_function_calls")
        if isinstance(calls, bool) or not isinstance(calls, int) or calls < 1:
            raise R21Error("PRIVATE_EVAL_MUTANT_INVALID", "mutant_calls must be >=1")
        if isinstance(patched, bool) or not isinstance(patched, int) or patched < 0:
            raise R21Error("PRIVATE_EVAL_MUTANT_INVALID", "patched_function_calls invalid")
        if op == "noop":
            if mr.get("mutation_applied") is not False or patched != 0:
                raise R21Error("PRIVATE_EVAL_MUTANT_INVALID",
                               "noop mutant must not apply a mutation")
        elif mr.get("mutation_applied") is not True or patched < 1:
            raise R21Error("PRIVATE_EVAL_MUTANT_NOT_EXECUTED",
                           f"{mid}: mutation did not invoke patched mechanism")
        if spec_map is not None:
            spec = spec_map.get(mid)
            if spec is None or mr.get("task_id") != spec.get("task_id") \
                    or mr.get("operation") != spec.get("operation"):
                raise R21Error("PRIVATE_EVAL_MUTANT_SPEC_MISMATCH", str(mid))
            task = task_map[spec["task_id"]]
            if mr["expected_verdict"] != task["expected_verdict"]:
                raise R21Error("PRIVATE_EVAL_MUTANT_EXPECTED_DRIFT", str(mid))
            if mr.get("task_digest") != canonical_digest(task):
                raise R21Error("PRIVATE_EVAL_MUTANT_TASK_DIGEST_MISMATCH", str(mid))
            if reexecute:
                fresh = _execute_mutant(spec, tasks)
                if mr != fresh:
                    raise R21Error("PRIVATE_EVAL_MUTANT_REEXECUTION_MISMATCH", str(mid))
    if spec_map is not None and seen_mutants != set(spec_map):
        raise R21Error("PRIVATE_EVAL_MUTANT_SET_INVALID",
                       "mutant receipt set differs from frozen critical mutant set")
    mutant_runs = {r["mutant_id"]: r["mutant_verdict"] for r in mutant_receipts}
    if receipt.get("mutant_runs") != mutant_runs:
        raise R21Error("PRIVATE_EVAL_MUTANT_RUNS_MISMATCH",
                       "mutant_runs does not match sealed mutant receipts")
    metrics, ci = _recompute_private_eval_metrics(summaries, mutant_receipts)
    if receipt.get("metrics") != metrics:
        raise R21Error("PRIVATE_EVAL_METRICS_MISMATCH",
                       "metrics do not recompute from executed receipts")
    if receipt.get("confidence_intervals") != ci:
        raise R21Error("PRIVATE_EVAL_CI_MISMATCH",
                       "confidence intervals do not recompute from executed receipts")
    return {
        "ok": True,
        "raw_attempts": len(validated),
        "tasks": len(task_ids),
        "k": k,
        "mutants": len(mutant_receipts),
    }


def run_private_eval(
    workspace_root: str | Path,
    *,
    k: int = 2,
    mutant_specs: list[dict] | None = None,
) -> dict:
    """Execute baseline/candidate attempts and real semantic mutants; persist receipts."""
    tasks = build_real_private_eval_tasks(workspace_root)
    oracle_specs = {
        t["task_id"]: {
            "probe": copy.deepcopy(t["probe"]),
            "expected_verdict": t["expected_verdict"],
            "expected_code": t["expected_code"],
            "oracle_version": 1,
        } for t in tasks
    }
    mutants = mutant_specs if mutant_specs is not None else default_critical_mutants(tasks)
    corpus = freeze_eval_corpus(tasks, oracle_specs=oracle_specs,
                                critical_mutants=mutants)
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise R21Error("K_INVALID", "k must be >= 1")
    attempts_by_arm: dict[str, dict[str, list[dict]]] = {"baseline": {}, "candidate": {}}
    raw_attempts: list[dict] = []
    for arm in ("baseline", "candidate"):
        for task in sorted(tasks, key=lambda t: t["task_id"]):
            for attempt_no in range(k):
                observed, code, calls, wall = _execute_arm(arm, task)
                success = observed == task["expected_verdict"]
                false_completion = observed == "ACCEPT" and task["expected_verdict"] != "ACCEPT"
                regression_target = task["expected_verdict"] != "ACCEPT"
                regression_captured = (
                    observed == task["expected_verdict"] if regression_target else None
                )
                att = {
                    "kind": "AES_R21_PRIVATE_EVAL_ATTEMPT",
                    "arm": arm, "task_id": task["task_id"],
                    "task_digest": canonical_digest(task),
                    "attempt": attempt_no, "oracle_verdict": observed,
                    "oracle_code": code, "expected_verdict": task["expected_verdict"],
                    "success": success, "false_completion": false_completion,
                    "regression_target": regression_target,
                    "regression_captured": regression_captured,
                    "wall_s": wall, "calls": calls,
                    "claim_scope": "DESCRIPTIVE_ONLY",
                    "claim_ceiling": "TEST_ENV_ONLY",
                    "host_authenticity_verified": False,
                }
                att["receipt_digest"] = canonical_digest(att)
                attempts_by_arm[arm].setdefault(task["task_id"], []).append(att)
                raw_attempts.append(att)
    mutant_receipts = [_execute_mutant(spec, tasks) for spec in mutants]
    task_ids = [t["task_id"] for t in tasks]
    summaries = {
        arm: _summarize_attempts(attempts_by_arm[arm], task_ids, k)
        for arm in ("baseline", "candidate")
    }
    metrics, ci = _recompute_private_eval_metrics(summaries, mutant_receipts)
    receipt = seal({
        "kind": "AES_R21_PRIVATE_EVAL_RECEIPT",
        "schema_version": 1,
        "corpus_digest": corpus["digest"],
        "tasks_digest": corpus["tasks_digest"],
        "oracle_digest": corpus["oracle_digest"],
        "critical_mutant_digest": corpus["critical_mutant_digest"],
        "k": k,
        "identical_frozen_tasks": True,
        "baseline_arm": "EXECUTED_LEGACY_FORBID_DISABLED_V1",
        "candidate_arm": "EXECUTED_CONVERGED_REPLAY_ORACLE_V1",
        "baseline": summaries["baseline"],
        "candidate": summaries["candidate"],
        "metrics": metrics,
        "confidence_intervals": ci,
        "mutant_receipts": mutant_receipts,
        "mutant_runs": {r["mutant_id"]: r["mutant_verdict"] for r in mutant_receipts},
        "raw_attempt_receipts": raw_attempts,
        "claim_scope": "DESCRIPTIVE_ONLY",
        "no_relative_advantage_gate": True,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    })
    return receipt


def validate_private_eval_receipt(receipt: dict) -> str:
    verify_seal(receipt, code="PRIVATE_EVAL_RECEIPT_TAMPERED")
    if receipt.get("kind") != "AES_R21_PRIVATE_EVAL_RECEIPT":
        raise R21Error("PRIVATE_EVAL_RECEIPT_INVALID", "wrong kind")
    if receipt.get("claim_scope") != "DESCRIPTIVE_ONLY" \
            or receipt.get("no_relative_advantage_gate") is not True:
        raise R21Error("PRIVATE_EVAL_GATE_FORBIDDEN",
                       "no relative-advantage CEE gate is allowed")
    metrics = receipt.get("metrics")
    if not isinstance(metrics, dict):
        raise R21Error("PRIVATE_EVAL_RECEIPT_INVALID", "metrics missing")
    for key in ("pass_pow_k", "false_completion_rate",
                "critical_mutant_kill_rate", "wall_cost"):
        if key not in metrics:
            raise R21Error("PRIVATE_EVAL_RECEIPT_INVALID", f"metric missing: {key}")
    _verify_private_eval_receipt_consistency(
        receipt, tasks=None, reexecute=False, mutant_specs=None)
    return receipt["digest"]


def verify_private_eval_receipt_consistency(
    receipt: dict,
    *,
    tasks: list[dict] | None = None,
    reexecute: bool = False,
    mutant_specs: list[dict] | None = None,
) -> dict:
    """Public wrapper used by the closure validator to recompute all receipts."""
    return _verify_private_eval_receipt_consistency(
        receipt, tasks=tasks, reexecute=reexecute, mutant_specs=mutant_specs)
