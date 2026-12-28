"""JIT capability routing governance (AMBP r9, REQ-AES-054).

Every capability is *considered* for every task; only triggered ones are
invoked.  Decisions must be explicit: INVOKED, NOT_TRIGGERED, BLOCKED or
SKIPPED_BY_POLICY.  A triggered+authorized capability that is not invoked is
a routing violation, and an INVOKED output without a real consumer is an
orphan and is not counted as value.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

STATUSES = ("INVOKED", "NOT_TRIGGERED", "BLOCKED", "SKIPPED_BY_POLICY")

CAPABILITIES: dict[str, dict] = {
    "ckrs_knowledge_search": {"owner": "AES-CKRS", "trigger": "corpus/repo locators needed",
                              "producer": "locator/hash", "consumer": "ckrs_research/pa_oirp"},
    "ckrs_research": {"owner": "AES-CKRS", "trigger": "multi-source selection/architecture",
                      "producer": "evidence/counterevidence", "consumer": "pa_sbb/pa_compiler"},
    "ckrs_aikd": {"owner": "AES-CKRS",
                  "trigger": "full heterogeneous body compilation or replacement claim",
                  "producer": "body/trace/coverage",
                  "consumer": "aes.capability_routing.consume_aikd_result"},
    "ckrs_technical_investigation": {"owner": "AES-CKRS", "trigger": "version/engineering fault",
                                     "producer": "facts/hypotheses", "consumer": "pa_rca_specialist"},
    "ckrs_evidence_verification": {"owner": "AES-CKRS", "trigger": "substantive claim/conflict/high risk",
                                   "producer": "four-axis verdict", "consumer": "main/fde_assure"},
    "ckrs_rca_research": {"owner": "AES-CKRS", "trigger": "unknown root cause",
                          "producer": "discriminating experiments", "consumer": "pa_rca_specialist"},
    "pa_oirp": {"owner": "AES-PA-ASES", "trigger": "multi-turn/noisy/conflicting intent",
                "producer": "source atoms/authority", "consumer": "pa_compiler"},
    "pa_sbb": {"owner": "AES-PA-ASES", "trigger": "new build/replacement/dependency",
               "producer": "reuse-adapt-build + TRC", "consumer": "fde_execute"},
    "aes_cee": {"owner": "AES", "trigger": "feature/version/routing change diagnostic",
                "producer": "diagnostic metrics", "consumer": "main"},
    "pa_compiler": {"owner": "AES-PA-ASES", "trigger": "formal spec/root-cause revision",
                    "producer": "4 PACK/OpenSpec/DAG/AC", "consumer": "plan/assure"},
    "pa_rca_specialist": {"owner": "AES-PA-ASES", "trigger": "real failure",
                          "producer": "cause route/repair", "consumer": "fde_execute/revise"},
    "fde_execute": {"owner": "AES-PA-ASES", "trigger": "ready task with valid grant",
                    "producer": "code/install/effect raw", "consumer": "fde_assure"},
    "fde_assure": {"owner": "AES-PA-ASES", "trigger": "behavior change/repair",
                   "producer": "exact-case/fresh review", "consumer": "main"},
    "fde_deliver": {"owner": "AES-PA-ASES", "trigger": "accepted/blocked disposition",
                    "producer": "manifest/package/install/LKG", "consumer": "owner"},
}

FEATURE_TRIGGERS: dict[str, set[str]] = {
    "new_capability": {"ckrs_research", "pa_oirp", "pa_sbb", "pa_compiler",
                       "fde_execute", "fde_assure"},
    "architecture_change": {"ckrs_research", "pa_sbb", "pa_compiler"},
    "external_dependency": {"ckrs_research", "pa_sbb"},
    "tool_replacement": {"ckrs_research", "pa_sbb"},
    "large_corpus": {"ckrs_knowledge_search", "ckrs_aikd"},
    "full_heterogeneous_body_compilation": {"ckrs_aikd"},
    "replacement_claim": {"ckrs_aikd"},
    "explicit_aikd_request": {"ckrs_aikd"},
    "locator_needed": {"ckrs_knowledge_search"},
    "engineering_fault": {"ckrs_technical_investigation", "pa_rca_specialist",
                          "ckrs_rca_research"},
    "substantive_claim": {"ckrs_evidence_verification"},
    "intent_conflict": {"pa_oirp", "pa_compiler"},
    "feature_change": {"aes_cee", "fde_execute", "fde_assure"},
    "delivery": {"fde_deliver"},
}


def derive_trigger_basis(task_features) -> dict[str, list[str]]:
    """Derive capability triggers from structured task features, not caller booleans."""
    out: dict[str, list[str]] = {}
    if not isinstance(task_features, (list, tuple, set)):
        task_features = []
    for feature in task_features:
        for cap in FEATURE_TRIGGERS.get(str(feature), set()):
            out.setdefault(cap, []).append(str(feature))
    return {k: sorted(set(v)) for k, v in out.items()}


def registry() -> dict:
    owners: dict[str, int] = {}
    for spec in CAPABILITIES.values():
        owners[spec["owner"]] = owners.get(spec["owner"], 0) + 1
    return {"schema_version": 1, "kind": "AES_CAPABILITY_REGISTRY",
            "capabilities": {k: dict(v) for k, v in CAPABILITIES.items()},
            "composition": owners, "total": len(CAPABILITIES),
            "status_values": list(STATUSES), "claim_ceiling": "TEST_ENV_ONLY"}


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _json_bytes(obj) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _write_json(path: Path, obj) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(_json_bytes(obj))
    os.replace(tmp, path)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _sha_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _rel_ref(path: str | Path, base_dir: str | Path | None) -> str:
    p = Path(path).resolve()
    if base_dir is not None:
        try:
            return p.relative_to(Path(base_dir).resolve()).as_posix()
        except ValueError:
            pass
    return str(p).replace("\\", "/")


def _canonical_receipt_digest(obj: dict, digest_key: str = "receipt_digest") -> str:
    body = {k: v for k, v in obj.items() if k != digest_key}
    return hashlib.sha256(
        json.dumps(body, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def consume_aikd_result(raw_stdout: bytes, *, task_id: str,
                        trigger_basis: list[str]) -> tuple[dict, dict]:
    """Consume a CKRS AIKD CLI receipt and derive the PA handoff summary.

    The consumer validates the real CLI return shape and keeps the claim at
    structural-contract level.  It never upgrades structural checks into a
    formal replacement or qualification claim.
    """
    try:
        body = json.loads(raw_stdout.decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"AIKD_CLI_STDOUT_NOT_JSON:{type(exc).__name__}") from exc
    if not isinstance(body, dict) or body.get("ok") is not True:
        raise ValueError("AIKD_CLI_RECEIPT_NOT_OK")
    result = body.get("result")
    if not isinstance(result, dict):
        raise ValueError("AIKD_CLI_RESULT_MISSING")
    if result.get("status") != "PASS_STRUCTURAL_CONTRACT":
        raise ValueError(f"AIKD_STATUS_NOT_STRUCTURAL_PASS:{result.get('status')}")
    if result.get("replacement_claim_allowed") is not False:
        raise ValueError("AIKD_REPLACEMENT_CLAIM_MUST_BE_FALSE")
    cov = result.get("coverage") or {}
    if not isinstance(cov, dict):
        raise ValueError("AIKD_COVERAGE_MISSING")
    for axis in ("source", "semantic", "body"):
        row = cov.get(axis)
        if not isinstance(row, dict) or row.get("denominator", 0) <= 0 \
                or row.get("complete") is not True:
            raise ValueError(f"AIKD_COVERAGE_AXIS_INCOMPLETE:{axis}")
    capsules = result.get("capsules_and_prose") or []
    all_12 = bool(capsules) and all(
        len(c.get("prose_slots") or []) == 12
        for c in capsules if isinstance(c, dict)
    )
    if not all_12:
        raise ValueError("AIKD_12_SLOT_INCOMPLETE")
    handoff = {
        "schema_version": 1,
        "kind": "AES_AIKD_CONSUMER_HANDOFF",
        "created_at": _utcnow(),
        "task_id": task_id,
        "status": result.get("status"),
        "replacement_claim_allowed": False,
        "semantic_pass": False,
        "trigger_basis": sorted(set(trigger_basis)),
        "coverage": {
            axis: {
                "numerator": cov[axis].get("numerator"),
                "denominator": cov[axis].get("denominator"),
                "ratio": cov[axis].get("ratio"),
                "complete": cov[axis].get("complete"),
            }
            for axis in ("source", "semantic", "body")
        },
        "denominator_manifest_digest": result.get("denominator_manifest_digest"),
        "denominator_locked": result.get("denominator_locked"),
        "doc00_status": (result.get("doc00") or {}).get("status"),
        "eee_boundary_status": (result.get("eee_boundary") or {}).get("status"),
        "all_12_slots": all_12,
        "claim_ceiling": (
            "LOCAL_STRUCTURAL_CONTRACT_ONLY_NOT_REPLACEMENT_OR_QUALIFICATION"
        ),
        "host_authenticity_verified": False,
    }
    handoff["handoff_digest"] = _canonical_receipt_digest(
        handoff, "handoff_digest")
    return result, handoff


def invoke_and_consume_ckrs_aikd(
    *,
    workspace: str | Path,
    task_id: str,
    task_features: list[str],
    corpus_path: str | Path,
    ckrs_plugin_root: str | Path,
    output_dir: str | Path,
    base_dir: str | Path | None = None,
    denominator_manifest_path: str | Path | None = None,
    nrtv_verdict_path: str | Path | None = None,
    nrtv_signature_path: str | Path | None = None,
    skill_name: str = "research",
    skill_path: str | Path | None = None,
    timeout: int = 180,
) -> dict:
    """Trigger, invoke and consume CKRS AIKD from AES production code.

    A trigger receipt and CLI/consumer receipts are written only when the
    structured feature set actually derives the ``ckrs_aikd`` trigger.
    """
    derived = derive_trigger_basis(task_features)
    trigger_basis = derived.get("ckrs_aikd") or []
    if not trigger_basis:
        return {
            "ok": True,
            "triggered": False,
            "status": "NOT_TRIGGERED",
            "sidecar_created": False,
            "trigger_basis": [],
            "claim_ceiling": "TEST_ENV_ONLY",
        }
    if not isinstance(task_id, str) or not task_id.strip():
        raise ValueError("AIKD_TASK_ID_REQUIRED")
    out_dir = Path(output_dir).resolve()
    ws = Path(workspace).resolve()
    cli = Path(ckrs_plugin_root).resolve() / "scripts/ckrs.py"
    if not cli.is_file():
        raise ValueError(f"AIKD_CKRS_CLI_MISSING:{cli}")
    corpus = Path(corpus_path).resolve()
    if not corpus.is_file():
        raise ValueError(f"AIKD_CORPUS_MISSING:{corpus}")
    out_dir.mkdir(parents=True, exist_ok=True)
    for stale in ("AIKD-TRIGGER.json", "AIKD-CLI-RECEIPT.json",
                  "AIKD-CLI-STDERR.txt",
                  "AIKD-CAPABILITY-INVOCATION.json",
                  "AIKD-CONSUMER-HANDOFF.json",
                  "AIKD-CAPABILITY-CONSUMPTION.json",
                  "AIKD-CAPABILITY-ROUTING.json"):
        p = out_dir / stale
        if p.is_file():
            p.unlink()
    e2e_dir = out_dir / "aikd-e2e"
    for stale in ("AIKD-RESULT.json", "AIKD-COVERAGE.json", "AIKD-OPEN.md"):
        p = e2e_dir / stale
        if p.is_file():
            p.unlink()
    cmd = [
        sys.executable, "-B", str(cli), "aikd-preview",
        "--input", str(corpus),
    ]
    if denominator_manifest_path:
        cmd += ["--denominator-manifest", str(Path(denominator_manifest_path).resolve())]
    if nrtv_verdict_path:
        cmd += ["--nrtv-verdict", str(Path(nrtv_verdict_path).resolve())]
    if nrtv_signature_path:
        cmd += ["--nrtv-signature", str(Path(nrtv_signature_path).resolve())]
    cmd += ["--out", str(e2e_dir)]
    env = os.environ.copy()
    env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"})
    proc = subprocess.run(
        cmd, cwd=str(ws), env=env, capture_output=True, timeout=timeout,
        stdin=subprocess.DEVNULL,
    )
    raw_out = proc.stdout or b""
    raw_err = proc.stderr or b""
    cli_path = out_dir / "AIKD-CLI-RECEIPT.json"
    cli_path.write_bytes(raw_out)
    err_path = out_dir / "AIKD-CLI-STDERR.txt"
    err_path.write_bytes(raw_err)
    if proc.returncode != 0:
        raise ValueError(f"AIKD_CLI_EXIT_NONZERO:{proc.returncode}")
    try:
        result, handoff = consume_aikd_result(
            raw_out, task_id=task_id, trigger_basis=trigger_basis)
    except ValueError as exc:
        raise ValueError(f"AIKD_CONSUMER_REJECTED:{exc}") from exc
    cli_digest = hashlib.sha256(raw_out).hexdigest()
    result_path = e2e_dir / "AIKD-RESULT.json"
    coverage_path = e2e_dir / "AIKD-COVERAGE.json"
    open_path = e2e_dir / "AIKD-OPEN.md"
    for p in (result_path, coverage_path, open_path):
        if not p.is_file():
            raise ValueError(f"AIKD_ARTIFACT_MISSING:{p.name}")
    artifact_rows = []
    for listed in (body_artifacts := json.loads(raw_out.decode("utf-8")).get("artifacts") or []):
        if not isinstance(listed, dict) or not listed.get("name"):
            raise ValueError("AIKD_CLI_ARTIFACT_ROW_INVALID")
        p = e2e_dir / str(listed["name"])
        actual = _sha_file(p) if p.is_file() else None
        if actual != listed.get("sha256"):
            raise ValueError(f"AIKD_CLI_ARTIFACT_DIGEST_MISMATCH:{listed['name']}")
        artifact_rows.append({
            "ref": _rel_ref(p, base_dir),
            "name": str(listed["name"]),
            "sha256": actual,
            "bytes": p.stat().st_size,
        })
    result_digest = _sha_file(result_path)
    skill_file = (Path(skill_path).resolve() if skill_path else
                  Path(ckrs_plugin_root).resolve() / "skills" / skill_name / "SKILL.md")
    if not skill_file.is_file():
        raise ValueError(f"AIKD_SKILL_MISSING:{skill_file}")
    trigger_doc = {
        "schema_version": 1,
        "kind": "AIKD_TRIGGER_RECEIPT",
        "created_at": _utcnow(),
        "status": "INVOKED",
        "task_id": task_id,
        "trigger_condition": "full_heterogeneous_corpus_body_compilation",
        "trigger_basis": sorted(set(trigger_basis)),
        "skill": {
            "name": skill_name,
            "path": str(skill_file),
            "sha256": _sha_file(skill_file),
        },
        "command": cmd,
        "exit_code": proc.returncode,
        "consumed_cli_receipt_ref": _rel_ref(cli_path, base_dir),
        "consumed_cli_receipt_digest": cli_digest,
        "input_digest": result.get("input_digest"),
        "denominator_manifest_digest": result.get("denominator_manifest_digest"),
        "denominator_locked": result.get("denominator_locked"),
        "result_ref": _rel_ref(result_path, base_dir),
        "result_sha256": result_digest,
        "result_status": result.get("status"),
        "replacement_claim_allowed": False,
        "artifacts": artifact_rows,
        "semantic_pass": False,
        "claim_ceiling": (
            "LOCAL_STRUCTURAL_CONTRACT_ONLY_NOT_REPLACEMENT_OR_QUALIFICATION"
        ),
        "host_authenticity_verified": False,
    }
    trigger_doc["receipt_digest"] = _canonical_receipt_digest(trigger_doc)
    trigger_path = out_dir / "AIKD-TRIGGER.json"
    _write_json(trigger_path, trigger_doc)
    trigger_sha = _sha_file(trigger_path)
    invocation_doc = {
        "schema_version": 1,
        "kind": "AES_CAPABILITY_INVOCATION_RECEIPT",
        "created_at": _utcnow(),
        "capability": "ckrs_aikd",
        "producer": "ckrs_aikd",
        "task_id": task_id,
        "output_artifact_ref": _rel_ref(result_path, base_dir),
        "output_digest": result_digest,
        "trigger_ref": _rel_ref(trigger_path, base_dir),
        "trigger_sha256": trigger_sha,
        "cli_receipt_ref": _rel_ref(cli_path, base_dir),
        "cli_receipt_digest": cli_digest,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    invocation_doc["receipt_digest"] = _canonical_receipt_digest(invocation_doc)
    invocation_path = out_dir / "AIKD-CAPABILITY-INVOCATION.json"
    _write_json(invocation_path, invocation_doc)
    handoff_path = out_dir / "AIKD-CONSUMER-HANDOFF.json"
    _write_json(handoff_path, handoff)
    handoff_sha = _sha_file(handoff_path)
    consumer_name = CAPABILITIES["ckrs_aikd"]["consumer"]
    consumption_doc = {
        "schema_version": 1,
        "kind": "AES_CAPABILITY_CONSUMPTION_RECEIPT",
        "created_at": _utcnow(),
        "capability": "ckrs_aikd",
        "consumer": consumer_name,
        "task_id": task_id,
        "input_artifact_ref": _rel_ref(result_path, base_dir),
        "input_digest": result_digest,
        "trigger_ref": _rel_ref(trigger_path, base_dir),
        "trigger_sha256": trigger_sha,
        "cli_receipt_digest": cli_digest,
        "consumer_output_ref": _rel_ref(handoff_path, base_dir),
        "consumer_output_digest": handoff_sha,
        "effect": (
            "AES validated PASS_STRUCTURAL_CONTRACT, kept "
            "replacement_claim_allowed=false, read all three coverage "
            "denominators and emitted the PA handoff summary"
        ),
        "semantic_pass": False,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    consumption_doc["receipt_digest"] = _canonical_receipt_digest(consumption_doc)
    consumption_path = out_dir / "AIKD-CAPABILITY-CONSUMPTION.json"
    _write_json(consumption_path, consumption_doc)
    decisions = []
    for cap in CAPABILITIES:
        if cap == "ckrs_aikd":
            decisions.append({
                "capability": cap,
                "status": "INVOKED",
                "trigger": True,
                "authorized": True,
                "trigger_basis": ",".join(sorted(set(trigger_basis))),
                "reason": "structured task feature matched AIKD trigger rule",
                "raw_ref": _rel_ref(invocation_path, base_dir),
                "producer": "ckrs_aikd",
                "consumer": consumer_name,
                "consumption_ref": _rel_ref(consumption_path, base_dir),
            })
        else:
            decisions.append({
                "capability": cap,
                "status": "NOT_TRIGGERED",
                "trigger": False,
                "authorized": False,
                "trigger_basis": "none",
                "reason": "structured task features do not trigger this capability",
            })
    routing_validation = evaluate_task_routing(
        {task_id: decisions}, base_dir=base_dir, strict=True,
        task_features_by_task={task_id: list(task_features)},
    )
    routing_doc = {
        "schema_version": 1,
        "kind": "AES_CAPABILITY_ROUTING_DECISIONS",
        "created_at": _utcnow(),
        "task_id": task_id,
        "task_features": sorted(set(task_features)),
        "decisions": decisions,
        "validation": routing_validation,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    _write_json(out_dir / "AIKD-CAPABILITY-ROUTING.json", routing_doc)
    if not routing_validation.get("ok"):
        raise ValueError(f"AIKD_ROUTING_INVALID:{routing_validation.get('errors')}")
    return {
        "ok": True,
        "triggered": True,
        "status": "INVOKED_AND_CONSUMED",
        "sidecar_created": True,
        "trigger": trigger_doc,
        "invocation": invocation_doc,
        "consumption": consumption_doc,
        "handoff": handoff,
        "routing": routing_doc,
        "artifact_rows": artifact_rows,
        "result_digest": result_digest,
        "cli_receipt_digest": cli_digest,
        "trigger_sha256": trigger_sha,
        "consumer_output_sha256": handoff_sha,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }


def verify_aikd_receipts(output_dir: str | Path, *, base_dir: str | Path,
                         task_id: str | None = None) -> dict:
    """Verify generated AIKD trigger + CLI + invocation + consumption chain."""
    out = Path(output_dir).resolve()
    root = Path(base_dir).resolve()
    errors: list[str] = []
    try:
        trigger_p = out / "AIKD-TRIGGER.json"
        cli_p = out / "AIKD-CLI-RECEIPT.json"
        inv_p = out / "AIKD-CAPABILITY-INVOCATION.json"
        hand_p = out / "AIKD-CONSUMER-HANDOFF.json"
        cons_p = out / "AIKD-CAPABILITY-CONSUMPTION.json"
        route_p = out / "AIKD-CAPABILITY-ROUTING.json"
        required = [trigger_p, cli_p, inv_p, hand_p, cons_p, route_p,
                    out / "aikd-e2e/AIKD-RESULT.json",
                    out / "aikd-e2e/AIKD-COVERAGE.json",
                    out / "aikd-e2e/AIKD-OPEN.md"]
        for p in required:
            if not p.is_file():
                errors.append(f"AIKD_EVIDENCE_MISSING:{p.name}")
        if errors:
            return {"ok": False, "errors": sorted(set(errors))}
        trigger = json.loads(trigger_p.read_text(encoding="utf-8"))
        inv = json.loads(inv_p.read_text(encoding="utf-8"))
        cons = json.loads(cons_p.read_text(encoding="utf-8"))
        route = json.loads(route_p.read_text(encoding="utf-8"))
        if trigger.get("kind") != "AIKD_TRIGGER_RECEIPT":
            errors.append("AIKD_TRIGGER_KIND_INVALID")
        if trigger.get("status") != "INVOKED":
            errors.append("AIKD_TRIGGER_NOT_INVOKED")
        if trigger.get("semantic_pass") is not False:
            errors.append("AIKD_SEMANTIC_PASS_MUST_BE_FALSE")
        if trigger.get("replacement_claim_allowed") is not False:
            errors.append("AIKD_REPLACEMENT_CLAIM_MUST_BE_FALSE")
        if trigger.get("receipt_digest") != _canonical_receipt_digest(trigger):
            errors.append("AIKD_TRIGGER_DIGEST_MISMATCH")
        cli_sha = _sha_file(cli_p)
        if trigger.get("consumed_cli_receipt_digest") != cli_sha:
            errors.append("AIKD_CLI_RECEIPT_DIGEST_MISMATCH")
        try:
            result_from_cli, expected_handoff = consume_aikd_result(
                cli_p.read_bytes(), task_id=str(trigger.get("task_id") or ""),
                trigger_basis=list(trigger.get("trigger_basis") or []))
        except ValueError as exc:
            errors.append(str(exc))
            result_from_cli, expected_handoff = {}, {}
        result_path = out / "aikd-e2e/AIKD-RESULT.json"
        if trigger.get("result_sha256") != _sha_file(result_path):
            errors.append("AIKD_RESULT_SHA_MISMATCH")
        for art in trigger.get("artifacts") or []:
            if not isinstance(art, dict) or not isinstance(art.get("ref"), str):
                errors.append("AIKD_TRIGGER_ARTIFACT_ROW_INVALID")
                continue
            ap = (root / art["ref"]).resolve()
            try:
                ap.relative_to(root)
            except ValueError:
                errors.append("AIKD_TRIGGER_ARTIFACT_OUTSIDE_ROOT")
                continue
            if not ap.is_file():
                errors.append(f"AIKD_TRIGGER_ARTIFACT_MISSING:{art['ref']}")
            elif _sha_file(ap) != art.get("sha256"):
                errors.append(f"AIKD_TRIGGER_ARTIFACT_SHA_MISMATCH:{art['ref']}")
        if inv.get("kind") != "AES_CAPABILITY_INVOCATION_RECEIPT":
            errors.append("AIKD_INVOCATION_KIND_INVALID")
        if inv.get("capability") != "ckrs_aikd" or inv.get("producer") != "ckrs_aikd":
            errors.append("AIKD_INVOCATION_IDENTITY_INVALID")
        if inv.get("output_digest") != _sha_file(result_path):
            errors.append("AIKD_INVOCATION_OUTPUT_DIGEST_MISMATCH")
        _rp = inv.get("output_artifact_ref")
        if not isinstance(_rp, str) or not (root / _rp).resolve().is_file():
            errors.append("AIKD_INVOCATION_ARTIFACT_REF_MISSING")
        if inv.get("trigger_sha256") != _sha_file(trigger_p):
            errors.append("AIKD_INVOCATION_TRIGGER_SHA_MISMATCH")
        if inv.get("cli_receipt_digest") != cli_sha:
            errors.append("AIKD_INVOCATION_CLI_DIGEST_MISMATCH")
        if cons.get("kind") != "AES_CAPABILITY_CONSUMPTION_RECEIPT":
            errors.append("AIKD_CONSUMPTION_KIND_INVALID")
        if cons.get("capability") != "ckrs_aikd":
            errors.append("AIKD_CONSUMPTION_CAPABILITY_INVALID")
        if cons.get("consumer") != CAPABILITIES["ckrs_aikd"]["consumer"]:
            errors.append("AIKD_CONSUMPTION_CONSUMER_INVALID")
        if cons.get("input_digest") != inv.get("output_digest"):
            errors.append("AIKD_CONSUMPTION_INPUT_DIGEST_MISMATCH")
        if cons.get("trigger_sha256") != _sha_file(trigger_p):
            errors.append("AIKD_CONSUMPTION_TRIGGER_SHA_MISMATCH")
        if cons.get("cli_receipt_digest") != cli_sha:
            errors.append("AIKD_CONSUMPTION_CLI_DIGEST_MISMATCH")
        if cons.get("consumer_output_digest") != _sha_file(hand_p):
            errors.append("AIKD_CONSUMPTION_HANDOFF_DIGEST_MISMATCH")
        if cons.get("receipt_digest") != _canonical_receipt_digest(cons):
            errors.append("AIKD_CONSUMPTION_RECEIPT_DIGEST_MISMATCH")
        handoff = json.loads(hand_p.read_text(encoding="utf-8"))
        # Recompute the stored handoff digest from its own (persisted) fields;
        # comparing against a freshly recomputed handoff would differ only by
        # created_at and is not a tamper signal.
        if handoff.get("handoff_digest") != _canonical_receipt_digest(
                handoff, "handoff_digest"):
            errors.append("AIKD_HANDOFF_DIGEST_MISMATCH")
        for key in ("task_id", "status", "replacement_claim_allowed",
                    "semantic_pass", "trigger_basis", "coverage",
                    "denominator_manifest_digest", "denominator_locked",
                    "doc00_status", "eee_boundary_status", "all_12_slots",
                    "claim_ceiling", "host_authenticity_verified"):
            if handoff.get(key) != expected_handoff.get(key):
                errors.append("AIKD_HANDOFF_FIELD_MISMATCH:" + key)
        if task_id is not None and trigger.get("task_id") != task_id:
            errors.append("AIKD_TASK_ID_MISMATCH")
        decisions = route.get("decisions")
        if not isinstance(decisions, list) or not decisions:
            errors.append("AIKD_ROUTING_DECISIONS_MISSING")
        else:
            val = evaluate_task_routing(
                {str(trigger.get("task_id") or ""): decisions},
                base_dir=root, strict=True,
                task_features_by_task={
                    str(trigger.get("task_id") or ""):
                        list(route.get("task_features") or [])},
            )
            if not val.get("ok"):
                errors.extend("AIKD_ROUTING:" + e for e in val.get("errors", []))
            if not (route.get("validation") or {}).get("ok"):
                errors.append("AIKD_ROUTING_SAVED_VALIDATION_NOT_OK")
        _ = result_from_cli
    except Exception as exc:  # noqa: BLE001
        errors.append(f"AIKD_VERIFY_EXCEPTION:{type(exc).__name__}")
    return {
        "ok": not errors,
        "errors": sorted(set(errors)),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }


def evaluate_task_routing(task_decisions: dict, *, base_dir: str | Path | None = None,
                          strict: bool = False,
                          task_features_by_task: dict | None = None) -> dict:
    """Per-task exact-set validation: every task must consider all 14 capabilities."""
    errors: list[str] = []
    results: dict[str, dict] = {}
    if not isinstance(task_decisions, dict) or not task_decisions:
        return {"ok": False, "status": "FAIL_CLOSED", "errors": ["TASK_DECISIONS_EMPTY"],
                "results": {}, "claim_ceiling": "TEST_ENV_ONLY"}
    for task_id, decs in task_decisions.items():
        if not isinstance(task_id, str) or not task_id.strip():
            errors.append("TASK_ID_INVALID")
            continue
        features = (task_features_by_task or {}).get(task_id)
        r = evaluate_routing(decs, require_all=True, base_dir=base_dir,
                             strict=strict, task_id=task_id,
                             task_features=features)
        results[task_id] = r
        errors.extend(f"{task_id}:{e}" for e in r.get("errors", []))
    return {"ok": not errors, "status": "STRUCTURAL_PASS_ONLY" if not errors else "FAIL_CLOSED",
            "errors": sorted(set(errors)), "results": results,
            "tasks": len(results), "claim_ceiling": "TEST_ENV_ONLY"}


def _read_ref(base_dir: Path, ref) -> tuple[dict | None, str | None]:
    if not isinstance(ref, str) or not ref.strip():
        return None, "missing"
    p = Path(ref)
    if p.is_absolute() or ".." in p.parts:
        return None, "unsafe"
    target = (base_dir / p).resolve()
    try:
        target.relative_to(base_dir.resolve())
    except ValueError:
        return None, "unsafe"
    if not target.is_file():
        return None, "missing"
    try:
        data = json.loads(target.read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return None, "invalid_json"
    if not isinstance(data, dict):
        return None, "not_object"
    return data, None


def evaluate_routing(decisions: list[dict], *, require_all: bool = True,
                     base_dir: str | Path | None = None, strict: bool = False,
                     task_id: str | None = None, task_features=None) -> dict:
    """Validate per-task capability decisions; fail-closed on orphans/skips."""
    errors: list[str] = []
    if not isinstance(decisions, list):
        return {"ok": False, "status": "FAIL_CLOSED", "errors": ["DECISIONS_NOT_LIST"],
                "claim_ceiling": "TEST_ENV_ONLY"}
    seen: set[str] = set()
    counts = {s: 0 for s in STATUSES}
    consumed: list[str] = []
    derived = derive_trigger_basis(task_features)
    root = Path(base_dir).resolve() if base_dir is not None else None
    for d in decisions:
        if not isinstance(d, dict):
            errors.append("DECISION_NOT_OBJECT")
            continue
        cap = d.get("capability")
        if cap not in CAPABILITIES:
            errors.append(f"UNKNOWN_CAPABILITY:{cap}")
            continue
        if cap in seen:
            errors.append(f"DUPLICATE_DECISION:{cap}")
            continue
        seen.add(cap)
        status = d.get("status")
        if status not in STATUSES:
            errors.append(f"STATUS_INVALID:{cap}:{status}")
            continue
        counts[status] += 1
        trigger = d.get("trigger") is True
        authorized = d.get("authorized") is True
        reason = str(d.get("reason") or "").strip()
        if status in ("NOT_TRIGGERED", "SKIPPED_BY_POLICY", "BLOCKED") and not reason:
            errors.append(f"REASON_REQUIRED:{cap}:{status}")
        if trigger and authorized and status != "INVOKED":
            errors.append(f"ROUTING_VIOLATION:{cap}:{status}")
        if status == "SKIPPED_BY_POLICY" and not trigger:
            errors.append(f"SKIP_NOT_TRIGGERED:{cap}")
        if status == "INVOKED":
            if not trigger:
                errors.append(f"INVOKED_WITHOUT_TRIGGER:{cap}")
            if not d.get("raw_ref") or not d.get("producer"):
                errors.append(f"INVOCATION_EVIDENCE_MISSING:{cap}")
            consumer = d.get("consumer")
            cons_ref = str(d.get("consumption_ref") or "").strip()
            if not consumer or not cons_ref:
                errors.append(f"ORPHAN_OUTPUT:{cap}")
            else:
                consumed.append(cap)
        if strict:
            baseline = str(d.get("trigger_basis") or "").strip()
            if not baseline:
                errors.append(f"TRIGGER_BASIS_REQUIRED:{cap}")
            required_basis = derived.get(cap) or []
            if bool(trigger) != bool(required_basis):
                errors.append(f"TRIGGER_MISMATCH:{cap}")
            elif required_basis and baseline != ",".join(sorted(required_basis)):
                errors.append(f"TRIGGER_BASIS_MISMATCH:{cap}")
            if required_basis and (not trigger or status == "NOT_TRIGGERED"
                                   or (authorized and status != "INVOKED")):
                errors.append(f"TRIGGER_MISMATCH:{cap}")
            if status == "INVOKED" and root is not None:
                raw, raw_err = _read_ref(root, d.get("raw_ref"))
                cons, cons_err = _read_ref(root, d.get("consumption_ref"))
                if raw_err == "missing":
                    errors.append(f"EVIDENCE_REF_MISSING:{cap}:raw_ref")
                elif raw_err:
                    errors.append(f"EVIDENCE_KIND_MISMATCH:{cap}:raw_ref:{raw_err}")
                if cons_err == "missing":
                    errors.append(f"EVIDENCE_REF_MISSING:{cap}:consumption_ref")
                elif cons_err:
                    errors.append(f"EVIDENCE_KIND_MISMATCH:{cap}:consumption_ref:{cons_err}")
                if isinstance(raw, dict):
                    if raw.get("kind") != "AES_CAPABILITY_INVOCATION_RECEIPT" \
                            or raw.get("capability") != cap or raw.get("producer") != d.get("producer"):
                        errors.append(f"EVIDENCE_KIND_MISMATCH:{cap}:raw_receipt")
                    elif not re.fullmatch(r"[0-9a-f]{64}", str(raw.get("output_digest") or "")):
                        errors.append(f"EVIDENCE_KIND_MISMATCH:{cap}:output_digest")
                    raw_task = raw.get("task_id")
                    if not isinstance(raw_task, str) or not raw_task.strip():
                        errors.append(f"EVIDENCE_TASK_MISSING:{cap}")
                    elif task_id and raw_task != task_id:
                        errors.append(f"EVIDENCE_TASK_MISMATCH:{cap}")
                    art_ref = raw.get("output_artifact_ref")
                    if not isinstance(art_ref, str) or not art_ref.strip():
                        errors.append(f"EVIDENCE_ARTIFACT_REF_MISSING:{cap}")
                    elif root is not None:
                        ap = (root / art_ref).resolve()
                        try:
                            ap.relative_to(root)
                            if not ap.is_file():
                                errors.append(f"EVIDENCE_REF_MISSING:{cap}:output_artifact_ref")
                            elif hashlib.sha256(ap.read_bytes()).hexdigest() != raw.get("output_digest"):
                                errors.append(f"EVIDENCE_REF_MISMATCH:{cap}:output_digest")
                        except ValueError:
                            errors.append(f"EVIDENCE_REF_MISSING:{cap}:output_artifact_ref")
                elif raw is not None:
                    errors.append(f"EVIDENCE_KIND_MISMATCH:{cap}:raw_receipt")
                if isinstance(cons, dict) and isinstance(raw, dict):
                    if cons.get("kind") != "AES_CAPABILITY_CONSUMPTION_RECEIPT" \
                            or cons.get("capability") != cap or cons.get("consumer") != d.get("consumer"):
                        errors.append(f"CONSUMPTION_MISMATCH:{cap}:identity")
                    if cons.get("input_digest") != raw.get("output_digest"):
                        errors.append(f"CONSUMPTION_MISMATCH:{cap}:digest")
                    if not str(cons.get("effect") or "").strip():
                        errors.append(f"CONSUMPTION_MISMATCH:{cap}:effect")
                    cons_task = cons.get("task_id")
                    if not isinstance(cons_task, str) or not cons_task.strip():
                        errors.append(f"EVIDENCE_TASK_MISSING:{cap}:consumer")
                    elif task_id and cons_task != task_id:
                        errors.append(f"EVIDENCE_TASK_MISMATCH:{cap}:consumer")
                elif cons is not None:
                    errors.append(f"EVIDENCE_KIND_MISMATCH:{cap}:consumption_receipt")
    if require_all:
        for cap in CAPABILITIES:
            if cap not in seen:
                errors.append(f"UNCONSIDERED_CAPABILITY:{cap}")
    invoked = counts["INVOKED"]
    return {
        "ok": not errors,
        "status": "STRUCTURAL_PASS_ONLY" if not errors else "FAIL_CLOSED",
        "errors": sorted(set(errors)),
        "counts": counts,
        "considered": len(seen),
        "invoked": invoked,
        "consumed": len(consumed),
        "strict": bool(strict),
        "claim_ceiling": "TEST_ENV_ONLY",
    }
