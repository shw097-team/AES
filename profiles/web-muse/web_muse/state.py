"""Derived six-state machine for a web-muse research task.

The stage state is derived from persisted governance/retrieval artifacts rather
than from a mutable UI flag. CKRS brief and evidence-verify outputs, bridge
receipts, approval records and delivery manifest are the source of truth.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import CORE_VERSION, __version__
from .util import (
    BASE_CORE_PRIMARY_STATUS, BRIDGE_RETRIEVAL_LABEL, FORMAL_RELEASE,
    PROFILE_PLACEMENT, RELEASE_CLASS, STAGES,
    WebMuseError, canonical_sha256, host_authorized, read_json, safe_task_dir, sha256_bytes,
    sha256_file, utc_now, write_json_atomic,
)


DOWNLOAD_FILES = [
    "conclusion.md",
    "claim-grades-table.md",
    "claim-grades.json",
    "coverage-ledger.json",
    "unresolved-gaps.md",
    "delivery-manifest.json",
    "ckrs-web-muse-bundle.zip",
]


def _maybe_json(path: Path):
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return None


def load_task(data_dir: Path, task_id: str) -> tuple[Path, dict]:
    task_dir = safe_task_dir(Path(data_dir), task_id)
    task_path = task_dir / "task.json"
    if not task_path.is_file():
        raise WebMuseError("TASK_NOT_FOUND", f"task not found: {task_id}", 404)
    task = read_json(task_path)
    if not isinstance(task, dict) or task.get("kind") != "WebMuseTask":
        raise WebMuseError("TASK_INVALID", f"task file invalid: {task_id}", 500)
    return task_dir, task


def fetch_records(task_dir: Path) -> list[dict]:
    records = []
    fd = task_dir / "fetches"
    if fd.is_dir():
        for p in sorted(fd.glob("*/record.json")):
            try:
                r = json.loads(p.read_text(encoding="utf-8-sig"))
                if isinstance(r, dict):
                    records.append(r)
            except Exception:  # noqa: BLE001
                continue
    return records


def terminal_fetch_records(task_dir: Path) -> list[dict]:
    return [r for r in fetch_records(task_dir) if r.get("status") not in (None, "APPROVAL_REQUIRED", "RUNNING")]


def current_input_digest(task_dir: Path) -> str:
    """Deterministic digest of fetched snapshot bytes + synthesis input."""
    parts = []
    for rec in sorted(fetch_records(task_dir), key=lambda x: str(x.get("fetch_id"))):
        if rec.get("status") in ("HIT", "PARTIAL") and rec.get("snapshot_rel"):
            sp = task_dir / rec["snapshot_rel"]
            if sp.is_file():
                parts.append({
                    "fetch_id": rec.get("fetch_id"),
                    "url": rec.get("original_url"),
                    "status": rec.get("status"),
                    "snapshot_rel": rec.get("snapshot_rel"),
                    "snapshot_sha256": sha256_file(sp),
                })
    synth = task_dir / "synthesis.json"
    synth_sha = sha256_file(synth) if synth.is_file() else None
    return canonical_sha256({"fetches": parts, "synthesis_sha256": synth_sha})


def _brief_stage(task_dir: Path) -> tuple[bool, dict, str | None]:
    brief = _maybe_json(task_dir / "brief.json")
    if not isinstance(brief, dict) or brief.get("kind") != "ResearchBrief":
        return False, {"present": False}, None
    ready = brief.get("status") == "READY_FOR_RESEARCH"
    detail = {
        "present": True,
        "status": brief.get("status"),
        "scope_status": (brief.get("scope") or {}).get("status"),
        "scope_id": (brief.get("scope") or {}).get("scope_id"),
        "subquestions": brief.get("subquestions") or [],
        "complexity_markers": brief.get("complexity_markers") or [],
        "output": brief.get("output") or [],
    }
    error = None
    if not ready:
        if brief.get("status") == "NEEDS_SCOPE":
            error = "NEEDS_SCOPE: user-authorized scope is required before discovery."
        else:
            error = f"BRIEF_NOT_READY: {brief.get('status')}"
    return ready, detail, error


def _discovery_stage(task_dir: Path) -> tuple[bool, dict, str | None]:
    disc = _maybe_json(task_dir / "discovery.json")
    approvals = _maybe_json(task_dir / "approvals.json") or {}
    jit_urls = sorted({
        str(c.get("url"))
        for c in approvals.get("candidate_approvals") or []
        if isinstance(c, dict) and c.get("url") and c.get("source") == "jit_fetch"
    })
    intake_urls = sorted({
        str(r.get("original_url")) for r in fetch_records(task_dir)
        if r.get("source") == "operator_fed_intake" and r.get("original_url")
    })
    if intake_urls and not jit_urls and not (
            isinstance(disc, dict)
            and disc.get("kind") == "BridgeDiscoveryReceipt"):
        return True, {
            "present": False, "skipped": True,
            "skipped_reason": "skipped_jit_operator_fed_intake",
            "effective_status": "JIT_INTAKE", "operator_seeded": False,
            "jit_intake_urls": intake_urls,
            "evidence_class": "OPERATOR_FED_NOT_DIRECT_FETCH",
        }, None
    if jit_urls and not (isinstance(disc, dict)
                         and disc.get("kind") == "BridgeDiscoveryReceipt"):
        return True, {
            "present": False, "skipped": True,
            "skipped_reason": "skipped_jit_exploration",
            "effective_status": "JIT", "operator_seeded": False,
            "jit_fetch_urls": jit_urls,
        }, None
    seed_urls = sorted({
        str(c.get("url"))
        for c in approvals.get("candidate_approvals") or []
        if isinstance(c, dict) and c.get("url") and c.get("operator_seeded")
    })
    if not isinstance(disc, dict) or disc.get("kind") != "BridgeDiscoveryReceipt":
        if seed_urls:
            return True, {
                "present": False,
                "skipped": True,
                "skipped_reason": "skipped_operator_seeded",
                "effective_status": "SEEDED",
                "operator_seeded": True,
                "operator_seed_urls": seed_urls,
            }, None
        return False, {"present": False}, None
    candidates = disc.get("candidates") or []
    ok = bool(disc.get("ok")) and disc.get("status") == "HIT" and bool(candidates)
    detail = {
        "present": True,
        "ok": bool(disc.get("ok")),
        "status": disc.get("status"),
        "reason": disc.get("reason"),
        "query": disc.get("query"),
        "candidate_count": len(candidates),
        "attempts": disc.get("attempts"),
        "retry_count": disc.get("retry_count"),
        "coverage_label": disc.get("coverage_label"),
        "search_host": disc.get("search_host"),
        "search_host_used": disc.get("search_host_used"),
        "http_status": disc.get("http_status"),
        "response_bytes": disc.get("response_bytes"),
        "response_sha256": disc.get("response_sha256"),
        "search_attempts": disc.get("search_attempts") or [],
        "discovery_hit": ok,
        "candidates": candidates,
    }
    if not ok and seed_urls:
        detail.update({
            "skipped": True,
            "skipped_reason": "skipped_operator_seeded",
            "effective_status": "SEEDED",
            "operator_seeded": True,
            "operator_seed_urls": seed_urls,
        })
        return True, detail, None
    detail.update({
        "skipped": False,
        "effective_status": (
            "HIT" if ok
            else "EMPTY" if disc.get("status") == "DISCOVERY_EMPTY"
            else "FAILED"
        ),
        "operator_seeded": False,
    })
    error = None
    if not ok:
        error = f"DISCOVERY_{disc.get('status') or 'INCOMPLETE'}: {disc.get('reason') or ''}".strip()
    return ok, detail, error


def _approval_stage(task_dir: Path) -> tuple[bool, dict, str | None, list[str]]:
    approvals = _maybe_json(task_dir / "approvals.json") or {}
    host_approvals = approvals.get("host_approvals") or {}
    candidate_approvals = approvals.get("candidate_approvals") or []
    pending_all = approvals.get("pending_hosts") or []
    open_pending = [p for p in pending_all if p.get("status") == "PENDING"]
    approved_urls = sorted({
        str(c.get("url")) for c in candidate_approvals
        if isinstance(c, dict) and c.get("url") and c.get("host") in host_approvals
    })
    intake_urls = sorted({
        str(r.get("original_url")) for r in fetch_records(task_dir)
        if r.get("source") == "operator_fed_intake" and r.get("original_url")
    })
    done = bool(approved_urls or intake_urls) and not open_pending
    detail = {
        "operator_fed_intake_urls": intake_urls,
        "approved_hosts": sorted(host_approvals.keys()),
        "approved_urls": approved_urls,
        "candidate_approvals": candidate_approvals,
        "pending_hosts": open_pending,
        "pending_count": len(open_pending),
        "history_count": len(approvals.get("records") or []),
    }
    error = None
    if open_pending:
        error = "APPROVAL_REQUIRED: out-of-scope or redirect host awaits explicit user approval."
    return done, detail, error, approved_urls


def _fetch_stage(task_dir: Path, approved_urls: list[str]) -> tuple[bool, dict, str | None]:
    records = fetch_records(task_dir)
    terminal = {}
    for rec in records:
        if rec.get("status") not in (None, "APPROVAL_REQUIRED", "RUNNING"):
            terminal[rec.get("original_url")] = rec
    missing = [u for u in approved_urls if u not in terminal]
    intake_terminal = [r for r in terminal.values()
                       if r.get("source") == "operator_fed_intake"]
    done = bool(approved_urls or intake_terminal) and not missing
    statuses = {}
    for rec in records:
        statuses[rec.get("status")] = statuses.get(rec.get("status"), 0) + 1
    detail = {
        "record_count": len(records),
        "status_counts": statuses,
        "records": records,
        "unfetched_approved_urls": missing,
    }
    error = None
    if records and missing:
        error = f"FETCH_INCOMPLETE: {len(missing)} approved URL(s) have no terminal fetch record"
    return done, detail, error


def _grading_stage(task_dir: Path) -> tuple[bool, dict, str | None]:
    result = _maybe_json(task_dir / "grading" / "evidence-result.json")
    run_meta = _maybe_json(task_dir / "grading" / "run-meta.json")
    synthesis = _maybe_json(task_dir / "synthesis.json")
    if not isinstance(result, dict) or result.get("kind") != "EvidenceVerificationResult":
        return False, {"present": False}, None
    result_path = task_dir / "grading" / "evidence-result.json"
    fresh = (
        isinstance(run_meta, dict)
        and synthesis is not None
        and run_meta.get("input_digest") == current_input_digest(task_dir)
        and run_meta.get("evidence_result_sha256") == sha256_file(result_path)
    )
    claims = result.get("claims") or []
    families = ((result.get("tri_source_coverage_receipt") or {}).get("families") or {})
    detail = {
        "present": True,
        "fresh": bool(fresh),
        "research_status": result.get("research_status"),
        "status_reason": result.get("status_reason"),
        "claim_count": len(claims),
        "claims": [
            {
                "claim_id": c.get("claim_id"),
                "text": c.get("text"),
                "status": c.get("status"),
                "reason": c.get("reason"),
                "independent_support_count": c.get("independent_support_count"),
                "support_refs": c.get("support_refs"),
                "contrary_refs": c.get("contrary_refs"),
                "challenge": c.get("challenge"),
            }
            for c in claims
        ],
        "families": families,
        "decision_digest": (run_meta or {}).get("decision_digest"),
        "formal_release": FORMAL_RELEASE,
        "profile_placement": PROFILE_PLACEMENT,
        "base_core_primary_status": BASE_CORE_PRIMARY_STATUS,
    }
    error = None if fresh else "STALE_GRADING: evidence inputs changed after grading"
    return bool(fresh), detail, error


def _delivery_stage(task_dir: Path) -> tuple[bool, dict, str | None]:
    manifest = _maybe_json(task_dir / "deliverables" / "delivery-manifest.json")
    if not isinstance(manifest, dict) or manifest.get("kind") != "WebMuseDeliveryManifest":
        return False, {"present": False}, None
    deliver_dir = task_dir / "deliverables"
    errors = []
    for item in manifest.get("files") or []:
        p = deliver_dir / str(item.get("name"))
        if not p.is_file():
            errors.append(f"MISSING:{item.get('name')}")
        elif sha256_file(p) != item.get("sha256"):
            errors.append(f"CHANGED:{item.get('name')}")
    ev = task_dir / "grading" / "evidence-result.json"
    if not ev.is_file() or manifest.get("evidence_result_sha256") != sha256_file(ev):
        errors.append("STALE_EVIDENCE_RESULT")
    if not (deliver_dir / "ckrs-web-muse-bundle.zip").is_file():
        errors.append("MISSING:bundle")
    done = not errors
    detail = {
        "present": True,
        "fresh": done,
        "research_status": manifest.get("research_status"),
        "decision_digest": manifest.get("decision_digest"),
        "generated_at": manifest.get("generated_at"),
        "files": manifest.get("files") or [],
        "errors": errors,
    }
    error = None if done else "DELIVERY_INVALID:" + ",".join(errors)
    return done, detail, error


def derive_state(task_dir: Path, task: dict | None = None) -> dict:
    task_dir = Path(task_dir)
    if task is None:
        task = read_json(task_dir / "task.json")
    runtime = _maybe_json(task_dir / "runtime.json") or {}
    active_job = runtime.get("active_job")
    if not isinstance(active_job, dict) or active_job.get("status") != "running":
        active_job = None

    brief_done, brief_detail, brief_error = _brief_stage(task_dir)
    disc_done, disc_detail, disc_error = _discovery_stage(task_dir)
    approval_done, approval_detail, approval_error, approved_urls = _approval_stage(task_dir)
    fetch_done, fetch_detail, fetch_error = _fetch_stage(task_dir, approved_urls)
    grading_done, grading_detail, grading_error = _grading_stage(task_dir)
    delivery_done, delivery_detail, delivery_error = _delivery_stage(task_dir)

    raw_stages = [
        ("brief", brief_done, brief_detail, brief_error),
        ("discovery", disc_done, disc_detail, disc_error),
        ("approval", approval_done, approval_detail, approval_error),
        ("fetch", fetch_done, fetch_detail, fetch_error),
        ("grading", grading_done, grading_detail, grading_error),
        ("delivery", delivery_done, delivery_detail, delivery_error),
    ]
    first_incomplete = next((i for i, x in enumerate(raw_stages) if not x[1]), None)
    current_index = first_incomplete if first_incomplete is not None else len(raw_stages) - 1
    if active_job is not None:
        current_state = active_job.get("state")
        if current_state not in {k for k, _ in STAGES}:
            current_state = raw_stages[current_index][0]
    else:
        current_state = raw_stages[current_index][0]
    complete = first_incomplete is None and active_job is None
    stages = []
    for i, (key, done, detail, error) in enumerate(raw_stages):
        label = dict(STAGES)[key]
        if done:
            status = "done"
        elif active_job is not None and active_job.get("state") == key:
            status = "running"
        elif i == current_index:
            status = "error" if error else "current"
        else:
            status = "pending"
        stages.append({
            "key": key, "label": label, "status": status,
            "done": bool(done), "detail": detail, "error": error,
        })

    discovery = _maybe_json(task_dir / "discovery.json") or {}
    approvals = _maybe_json(task_dir / "approvals.json") or {}
    host_approvals = approvals.get("host_approvals") or {}
    cand_approvals = approvals.get("candidate_approvals") or []
    approved_urls_set = {str(c.get("url")) for c in cand_approvals if isinstance(c, dict)}
    pending_hosts = {
        p.get("host"): p for p in approvals.get("pending_hosts") or []
        if isinstance(p, dict) and p.get("status") == "PENDING"
    }
    authorized = set(task.get("authorized_hosts") or [])
    candidates_ui = []
    for cand in discovery.get("candidates") or []:
        if not isinstance(cand, dict):
            continue
        url = cand.get("url")
        host = cand.get("host")
        if url in approved_urls_set and host in host_approvals:
            approval_status = "approved"
        elif host in pending_hosts:
            approval_status = "pending_user"
        else:
            approval_status = "unapproved"
        candidates_ui.append({
            **cand,
            "approval_status": approval_status,
            "within_task_scope": host_authorized(host, authorized)[0],
            "needs_user_approval": not host_authorized(host, authorized)[0],
        })
    delivery_available = bool((task_dir / "deliverables" / "delivery-manifest.json").is_file())
    downloads = []
    if delivery_available:
        for name in DOWNLOAD_FILES:
            p = task_dir / "deliverables" / name
            if p.is_file():
                downloads.append({
                    "name": name,
                    "url": f"/api/tasks/{task['task_id']}/download/{name}",
                    "sha256": sha256_file(p),
                    "bytes": p.stat().st_size,
                })
    result = {
        "ok": True,
        "task_id": task.get("task_id"),
        "profile": "web-muse",
        "profile_version": __version__,
        "core_version": CORE_VERSION,
        "formal_release": FORMAL_RELEASE,
        "release_class": RELEASE_CLASS,
        "profile_placement": PROFILE_PLACEMENT,
        "base_core": {
            "version": CORE_VERSION,
            "primary_status": BASE_CORE_PRIMARY_STATUS,
        },
        "retrieval_label": BRIDGE_RETRIEVAL_LABEL,
        "created_at": task.get("created_at"),
        "question": task.get("question"),
        "mode": task.get("mode") or "pipeline",
        "scope_id": task.get("scope_id"),
        "authorized_hosts": task.get("authorized_hosts") or [],
        "search_query": task.get("search_query"),
        "retries": task.get("retries"),
        "current_state": current_state,
        "completed": complete,
        "stages": stages,
        "brief": _maybe_json(task_dir / "brief.json"),
        "discovery": {
            "present": bool(disc_detail.get("present")),
            "ok": bool(discovery.get("ok")),
            "skipped": bool(disc_detail.get("skipped")),
            "skipped_reason": disc_detail.get("skipped_reason"),
            "effective_state": disc_detail.get("effective_status"),
            "operator_seeded": bool(disc_detail.get("operator_seeded")),
            "operator_seed_urls": disc_detail.get("operator_seed_urls") or [],
            "status": discovery.get("status"),
            "reason": discovery.get("reason"),
            "query": discovery.get("query"),
            "search_host": discovery.get("search_host"),
            "search_host_used": discovery.get("search_host_used"),
            "http_status": discovery.get("http_status"),
            "response_bytes": discovery.get("response_bytes"),
            "response_sha256": discovery.get("response_sha256"),
            "search_attempts": discovery.get("search_attempts") or [],
            "candidate_count": len(discovery.get("candidates") or []),
            "coverage_label": discovery.get("coverage_label"),
            "attempts": discovery.get("attempts"),
            "retry_count": discovery.get("retry_count"),
            "candidates": candidates_ui,
            "limitations": discovery.get("limitations") or [],
        },
        "approvals": {
            "host_approvals": host_approvals,
            "approved_hosts": sorted(host_approvals.keys()),
            "candidate_approvals": cand_approvals,
            "approved_urls": approved_urls,
            "operator_seeded_urls": approvals.get("operator_seeded_urls")
            or sorted(str(c.get("url")) for c in cand_approvals
                      if isinstance(c, dict) and c.get("url") and c.get("operator_seeded")),
            "discovery_status": approvals.get("discovery_status"),
            "pending_hosts": approval_detail.get("pending_hosts") or [],
            "records": approvals.get("records") or [],
        },
        "fetches": fetch_records(task_dir),
        "grading": grading_detail,
        "delivery": {
            **delivery_detail,
            "downloads": downloads,
        },
        "active_job": active_job,
        "last_error": runtime.get("last_error"),
        "downloads": downloads,
        "updated_at": utc_now(),
    }
    return result
