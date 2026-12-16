"""Deterministic deliverable builder for web-muse tasks."""

from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

from . import __version__, CORE_VERSION, PROFILE_ID
from .util import (
    BASE_CORE_PRIMARY_STATUS, BRIDGE_RETRIEVAL_LABEL, FORMAL_RELEASE,
    PROFILE_PLACEMENT, RELEASE_CLASS,
    atomic_write_bytes, canonical_json, md_escape_cell, sha256_file,
    write_json_atomic, write_text_atomic,
)


def _coverage_rows(result: dict) -> list[dict]:
    fams = ((result.get("tri_source_coverage_receipt") or {}).get("families") or {})
    order = ("knowledge", "memory", "web")
    rows = []
    for fam in order:
        info = fams.get(fam) or {}
        channels = info.get("channels") or []
        rows.append({
            "family": fam,
            "outcome": info.get("outcome") or "NOT_CONFIGURED",
            "attempted": bool(info.get("attempted")),
            "channel_count": len(channels),
            "labels": sorted({
                str(c.get("retrieval_label"))
                for c in channels if c.get("retrieval_label")
            }),
            "reasons": sorted({
                str(c.get("reason") or c.get("coverage_error"))
                for c in channels if c.get("reason") or c.get("coverage_error")
            }),
        })
    return rows


def _claim_rows(result: dict, sources_by_id: dict[str, dict]) -> list[dict]:
    rows = []
    for c in result.get("claims") or []:
        status = c.get("status")
        if status == "VERIFIED":
            grade_bucket = "VERIFIED"
        elif status == "INSUFFICIENT":
            grade_bucket = "INSUFFICIENT"
        elif status == "BLOCKED":
            grade_bucket = "BLOCKED"
        else:
            grade_bucket = "UNVERIFIED"
        support = []
        for ref in c.get("support_refs") or []:
            sid = ref.get("source_id")
            src = sources_by_id.get(sid) or {}
            support.append({
                "source_id": sid,
                "origin": ref.get("origin"),
                "locator": ref.get("locator"),
                "authority": ref.get("authority"),
                "freshness": ref.get("freshness"),
                "truncated": bool(ref.get("truncated")),
                "source_digest": src.get("digest") or src.get("snapshot_sha256"),
                "line": src.get("line"),
                "excerpt": src.get("excerpt"),
                "receipt_rel": src.get("receipt_rel"),
                "receipt_sha256": src.get("receipt_sha256"),
                "fetch_id": src.get("fetch_id"),
                "url": src.get("url"),
            })
        contrary = []
        for ref in c.get("contrary_refs") or []:
            sid = ref.get("source_id")
            src = sources_by_id.get(sid) or {}
            contrary.append({
                "source_id": sid,
                "origin": ref.get("origin"),
                "locator": ref.get("locator"),
                "disposition": ref.get("disposition"),
                "source_digest": src.get("digest") or src.get("snapshot_sha256"),
                "line": src.get("line"),
                "excerpt": src.get("excerpt"),
                "receipt_rel": src.get("receipt_rel"),
                "receipt_sha256": src.get("receipt_sha256"),
                "fetch_id": src.get("fetch_id"),
            })
        rows.append({
            "claim_id": c.get("claim_id"),
            "text": c.get("text"),
            "material": bool(c.get("material")),
            "grade_bucket": grade_bucket,
            "status": status,
            "reason": c.get("reason"),
            "revised_conclusion": c.get("revised_conclusion"),
            "selected_value": c.get("selected_value"),
            "independent_support_count": c.get("independent_support_count"),
            "duplicate_support_records": c.get("duplicate_support_records"),
            "support_refs": support,
            "contrary_refs": contrary,
            "challenge": c.get("challenge"),
        })
    return rows


def _claim_table_markdown(rows: list[dict]) -> str:
    lines = [
        "| Claim ID | 主張 | 分級 | 理由 | 獨立支持 | 證據定位（檔案:行） | 快照 SHA-256 | Receipt（路徑／SHA-256） |",
        "|---|---|---|---|---:|---|---|---|",
    ]
    for row in rows:
        bucket = row.get("grade_bucket") or row.get("status")
        raw_status = row.get("status")
        display_status = bucket if bucket == raw_status else f"{bucket} (CKRS: {raw_status})"
        refs = row.get("support_refs") or []
        if refs:
            locs = "<br>".join(
                f"{md_escape_cell(r.get('source_id'))} `{md_escape_cell(r.get('locator'))}`"
                for r in refs
            )
            hashes = "<br>".join(
                f"`{md_escape_cell(r.get('source_digest'))}`" for r in refs
            )
            receipts = "<br>".join(
                f"`{md_escape_cell(r.get('receipt_rel'))}`<br>`{md_escape_cell(r.get('receipt_sha256'))}`"
                for r in refs
            )
        else:
            locs = "（無有效 provenance 支持）"
            hashes = "—"
            receipts = "—"
        lines.append(
            "| {id} | {text} | **{status}** | {reason} | {n} | {locs} | {hashes} | {receipts} |".format(
                id=md_escape_cell(row.get("claim_id")),
                text=md_escape_cell(row.get("text")),
            status=md_escape_cell(display_status),
                reason=md_escape_cell(row.get("reason")),
                n=row.get("independent_support_count"),
                locs=locs,
                hashes=hashes,
                receipts=receipts,
            )
        )
    if not rows:
        lines.append("| — | （本次 synthesis 無 claims） | — | — | 0 | — | — | — |")
    return "\n".join(lines)


def _coverage_table_markdown(result: dict) -> str:
    lines = [
        "| Family | Outcome | Attempted | Channels | Label / Reason |",
        "|---|---|---:|---:|---|",
    ]
    for row in _coverage_rows(result):
        notes = []
        if row["labels"]:
            notes.append("label=" + ",".join(row["labels"]))
        if row["reasons"]:
            notes.append("reason=" + ",".join(row["reasons"]))
        lines.append(
            f"| {row['family']} | **{row['outcome']}** | {str(row['attempted']).lower()} | "
            f"{row['channel_count']} | {md_escape_cell('; '.join(notes) or '—')} |"
        )
    return "\n".join(lines)


def _build_gaps(task: dict, result: dict, claim_rows: list[dict], fetch_records: list[dict],
                approvals: dict, synthesis: dict, coverage_rows: list[dict]) -> list[str]:
    gaps: list[dict] = []
    for idx, text in enumerate(synthesis.get("unresolved_gaps") or [], start=1):
        if isinstance(text, str) and text.strip():
            gaps.append({"kind": "muse_recorded", "text": text.strip()})
    for row in claim_rows:
        if row.get("status") != "VERIFIED":
            gaps.append({
                "kind": "claim_not_verified",
                "claim_id": row.get("claim_id"),
                "status": row.get("status"),
                "reason": row.get("reason"),
                "text": f"[{row.get('claim_id')}] {row.get('status')} ({row.get('reason')}): {row.get('text')}",
            })
    for row in coverage_rows:
        if row.get("outcome") != "HIT":
            gaps.append({
                "kind": "coverage_not_hit",
                "family": row.get("family"),
                "outcome": row.get("outcome"),
                "text": f"coverage family {row.get('family')} is {row.get('outcome')} (not HIT)",
            })
    for rec in fetch_records:
        if rec.get("status") == "PARTIAL":
            gaps.append({
                "kind": "fetch_partial",
                "fetch_id": rec.get("fetch_id"),
                "url": rec.get("original_url"),
                "text": f"[{rec.get('fetch_id')}] snapshot truncated at response cap; negative claims over this snapshot must not be VERIFIED",
            })
        elif rec.get("status") != "HIT":
            gaps.append({
                "kind": "fetch_not_hit",
                "fetch_id": rec.get("fetch_id"),
                "url": rec.get("original_url"),
                "status": rec.get("status"),
                "text": f"[{rec.get('fetch_id')}] fetch {rec.get('status')} for {rec.get('original_url')}",
            })
    for p in approvals.get("pending_hosts") or []:
        if isinstance(p, dict) and p.get("status") == "PENDING":
            gaps.append({
                "kind": "pending_approval",
                "host": p.get("host"),
                "url": p.get("url"),
                "text": f"pending user approval for host {p.get('host')} ({p.get('url')})",
            })
    return [g["text"] for g in gaps]


def build_decision_digest(task: dict, sources_enriched: list[dict], result: dict) -> str:
    core = {
        "question": task.get("question"),
        "scope_id": task.get("scope_id"),
        "authorized_hosts": sorted(task.get("authorized_hosts") or []),
        "search_query": task.get("search_query"),
        "sources": [
            {
                "source_id": s.get("source_id"),
                "origin": s.get("origin_group"),
                "locator": s.get("locator"),
                "digest": s.get("digest"),
                "excerpt": s.get("excerpt"),
                "truncated": bool(s.get("truncated")),
                "authority": s.get("authority"),
                "freshness": s.get("freshness"),
            }
            for s in sorted(sources_enriched, key=lambda x: str(x.get("source_id")))
        ],
        "claims": [
            {
                "claim_id": c.get("claim_id"),
                "text": c.get("text"),
                "material": bool(c.get("material")),
                "status": c.get("status"),
                "reason": c.get("reason"),
                "selected_value": c.get("selected_value"),
                "revised_conclusion": c.get("revised_conclusion"),
                "independent_support_count": c.get("independent_support_count"),
                "support_refs": [
                    {
                        "source_id": r.get("source_id"),
                        "origin": r.get("origin"),
                        "locator": r.get("locator"),
                        "truncated": bool(r.get("truncated")),
                    }
                    for r in (c.get("support_refs") or [])
                ],
                "contrary_refs": [
                    {
                        "source_id": r.get("source_id"),
                        "origin": r.get("origin"),
                        "locator": r.get("locator"),
                        "disposition": r.get("disposition"),
                    }
                    for r in (c.get("contrary_refs") or [])
                ],
                "challenge": {
                    "query": (c.get("challenge") or {}).get("query"),
                    "outcome": (c.get("challenge") or {}).get("outcome"),
                    "execution_basis": (c.get("challenge") or {}).get("execution_basis"),
                },
            }
            for c in sorted(result.get("claims") or [], key=lambda x: str(x.get("claim_id")))
        ],
        "coverage": {
            fam: {
                "outcome": (info or {}).get("outcome"),
                "attempted": bool((info or {}).get("attempted")),
            }
            for fam, info in ((result.get("tri_source_coverage_receipt") or {}).get("families") or {}).items()
        },
        "research_status": result.get("research_status"),
        "status_reason": result.get("status_reason"),
    }
    return hashlib.sha256(
        json.dumps(core, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _discovery_ledger_state(discovery: dict, approvals: dict) -> dict:
    """Honest discovery state: never report a seed as a discovery HIT."""
    candidates = discovery.get("candidates") or []
    status = discovery.get("status") or "NOT_RUN"
    hit = bool(discovery.get("ok")) and status == "HIT" and bool(candidates)
    seeds = sorted({
        str(c.get("url"))
        for c in approvals.get("candidate_approvals") or []
        if isinstance(c, dict) and c.get("url") and c.get("operator_seeded")
    })
    if hit:
        effective = "HIT"
    elif seeds:
        effective = "SEEDED"
    elif status == "DISCOVERY_EMPTY":
        effective = "EMPTY"
    elif status == "NOT_RUN":
        effective = "NOT_RUN"
    else:
        effective = "FAILED"
    return {
        "discovery_hit": hit,
        "effective_state": effective,
        "operator_seeded": bool(seeds),
        "operator_seed_urls": seeds,
    }


def build_deliverables(
    task_dir: Path, task: dict, result: dict, sources_enriched: list[dict],
    fetch_records: list[dict], discovery: dict, approvals: dict,
    synthesis: dict, decision_digest: str, generated_at: str,
) -> dict:
    deliv_dir = Path(task_dir) / "deliverables"
    deliv_dir.mkdir(parents=True, exist_ok=True)
    sources_by_id = {s["source_id"]: s for s in sources_enriched}
    claim_rows = _claim_rows(result, sources_by_id)
    coverage_rows = _coverage_rows(result)
    discovery_state = _discovery_ledger_state(discovery, approvals)
    gaps = _build_gaps(task, result, claim_rows, fetch_records, approvals, synthesis, coverage_rows)

    claim_table = _claim_table_markdown(claim_rows)
    coverage_table = _coverage_table_markdown(result)
    gaps_md_lines = ["# 未解缺口清單", ""]
    if gaps:
        gaps_md_lines += [f"- {line}" for line in gaps]
    else:
        gaps_md_lines.append("- （目前無由分級規則推導的未解缺口）")
    gaps_md_lines += [
        "",
        f"- Profile release: `{FORMAL_RELEASE}`（Owner 授權可用之 additive profile）。",
        f"- Placement: `{PROFILE_PLACEMENT}`；原 CKRS v{CORE_VERSION} 主用位格 `{BASE_CORE_PRIMARY_STATUS}`。",
        "- Evidence basis: `TEST_ENV_ONLY`（不冒充第三方認證或 J5 獨立資格）。",
        f"- Retrieval label: `{BRIDGE_RETRIEVAL_LABEL}`（bridge 檢索不冒充 CKRS U1 HIT）。",
        "",
    ]
    gaps_md = "\n".join(gaps_md_lines)

    trace_lines = [
        f"- task_id: `{task['task_id']}`",
        f"- profile: `{PROFILE_ID}` / `{__version__}` (base CKRS `{CORE_VERSION}`)",
        f"- generated_at: `{generated_at}`",
        f"- decision_digest: `{decision_digest}`",
        f"- brief: `brief.json`",
        f"- discovery: `discovery.json` (query `{task.get('search_query')}`; candidates `{len(discovery.get('candidates') or [])}`; effective `{discovery_state['effective_state']}`; operator_seeded `{str(discovery_state['operator_seeded']).lower()}`)",
        f"- approvals: `approvals.json` (approved hosts `{', '.join(sorted((approvals.get('host_approvals') or {}).keys())) or 'none'}`)",
        f"- fetches: `{len(fetch_records)}` record(s)",
        f"- evidence result: `grading/evidence-result.json`",
        f"- profile_release: `{FORMAL_RELEASE}`",
        f"- placement: `{PROFILE_PLACEMENT}` (base CKRS v{CORE_VERSION} primary `{BASE_CORE_PRIMARY_STATUS}`)",
    ]
    conclusion_md = "\n".join([
        f"# CKRS Web-Muse 研究交付 — {md_escape_cell(task.get('question'))}",
        "",
        f"- **Task ID**: `{task['task_id']}`",
        f"- **Profile**: `{PROFILE_ID}` / `{__version__}` (base CKRS `{CORE_VERSION}`)",
        f"- **Generated at**: `{generated_at}`",
        f"- **Overall status (CKRS evidence-verify)**: **{result.get('research_status')}**",
        f"- **Status reason**: `{result.get('status_reason')}`",
        f"- **Retrieval label**: `{BRIDGE_RETRIEVAL_LABEL}`（bridge 檢索，不是 CKRS U1 HIT）",
        f"- **Profile release**: `{FORMAL_RELEASE}`（`{RELEASE_CLASS}`；Owner 授權可用之 additive profile）",
        f"- **Placement**: `{PROFILE_PLACEMENT}`；原 CKRS v{CORE_VERSION} 主用位格 `{BASE_CORE_PRIMARY_STATUS}`",
        "- **Evidence basis**: `TEST_ENV_ONLY`（不冒充第三方認證或 J5 獨立資格）",
        "",
        "## 結論",
        "",
        str(synthesis.get("conclusion_md") or "").strip(),
        "",
        "## 主張分級表",
        "",
        claim_table,
        "",
        "## 覆蓋摘要",
        "",
        coverage_table,
        "",
        "## 未解缺口",
        "",
        ("\n".join(f"- {line}" for line in gaps) if gaps else "- （無）"),
        "",
        "## 追溯與可重現性",
        "",
        "\n".join(trace_lines),
        "",
    ])

    coverage_ledger = {
        "schema_version": 1,
        "kind": "WebMuseCoverageLedger",
        "profile": {"id": PROFILE_ID, "version": __version__, "core_version": CORE_VERSION},
        "task": {
            "task_id": task["task_id"],
            "question": task.get("question"),
            "scope_id": task.get("scope_id"),
            "authorized_hosts": task.get("authorized_hosts") or [],
            "search_query": task.get("search_query"),
            "created_at": task.get("created_at"),
        },
        "status": {
            "research_status": result.get("research_status"),
            "status_reason": result.get("status_reason"),
            "formal_release": FORMAL_RELEASE,
            "release_class": RELEASE_CLASS,
            "profile_placement": PROFILE_PLACEMENT,
            "base_core": {
                "version": CORE_VERSION,
                "primary_status": BASE_CORE_PRIMARY_STATUS,
            },
            "retrieval_label": BRIDGE_RETRIEVAL_LABEL,
            "discovery_effective_state": discovery_state["effective_state"],
        },
        "decision_digest": decision_digest,
        "brief": json.loads((Path(task_dir) / "brief.json").read_text(encoding="utf-8")),
        "discovery": {
            "query": discovery.get("query"),
            "coverage_label": discovery.get("coverage_label"),
            "status": discovery.get("status") or "NOT_RUN",
            "effective_state": discovery_state["effective_state"],
            "discovery_hit": discovery_state["discovery_hit"],
            "operator_seeded": discovery_state["operator_seeded"],
            "operator_seed_urls": discovery_state["operator_seed_urls"],
            "search_host": discovery.get("search_host"),
            "search_host_used": discovery.get("search_host_used"),
            "http_status": discovery.get("http_status"),
            "response_bytes": discovery.get("response_bytes"),
            "response_sha256": discovery.get("response_sha256"),
            "search_attempts": discovery.get("search_attempts") or [],
            "candidate_count": len(discovery.get("candidates") or []),
            "candidates": discovery.get("candidates") or [],
            "attempts": discovery.get("attempts"),
            "retry_count": discovery.get("retry_count"),
        },
        "approvals": approvals,
        "fetches": fetch_records,
        "sources": sources_enriched,
        "claim_grades": claim_rows,
        "coverage_families": ((result.get("tri_source_coverage_receipt") or {}).get("families") or {}),
        "coverage_channels": ((result.get("tri_source_coverage_receipt") or {}).get("channels") or []),
        "ckrs_ledgers": {
            "query_ledger": result.get("query_ledger"),
            "snapshot_ledger": result.get("snapshot_ledger"),
            "disposition_ledger": result.get("disposition_ledger"),
            "cross_reference_ledger": result.get("cross_reference_ledger"),
            "tri_source_coverage_receipt": result.get("tri_source_coverage_receipt"),
        },
        "unresolved_gaps": gaps,
        "generated_at": generated_at,
    }

    files = {
        "conclusion.md": conclusion_md.encode("utf-8"),
        "claim-grades-table.md": (claim_table + "\n").encode("utf-8"),
        "claim-grades.json": (canonical_json({"schema_version": 1, "kind": "WebMuseClaimGrades",
                                              "task_id": task["task_id"],
                                              "decision_digest": decision_digest,
                                              "claims": claim_rows})).encode("utf-8"),
        "coverage-ledger.json": canonical_json(coverage_ledger).encode("utf-8"),
        "unresolved-gaps.md": (gaps_md + "\n").encode("utf-8"),
    }
    manifest_files = []
    for name, data in files.items():
        atomic_write_bytes(deliv_dir / name, data)
        manifest_files.append({
            "name": name, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
        })
    evidence_result_path = Path(task_dir) / "grading" / "evidence-result.json"
    manifest = {
        "schema_version": 1,
        "kind": "WebMuseDeliveryManifest",
        "created_at": generated_at,
        "task_id": task["task_id"],
        "profile": PROFILE_ID,
        "profile_version": __version__,
        "core_version": CORE_VERSION,
        "release_class": RELEASE_CLASS,
        "formal_release": FORMAL_RELEASE,
        "profile_placement": PROFILE_PLACEMENT,
        "base_core": {
            "version": CORE_VERSION,
            "primary_status": BASE_CORE_PRIMARY_STATUS,
        },
        "evidence_basis": "TEST_ENV_ONLY",
        "research_status": result.get("research_status"),
        "status_reason": result.get("status_reason"),
        "decision_digest": decision_digest,
        "evidence_result_sha256": sha256_file(evidence_result_path),
        "synthesis_sha256": sha256_file(Path(task_dir) / "synthesis.json"),
        "retrieval_label": BRIDGE_RETRIEVAL_LABEL,
        "files": manifest_files,
    }
    write_json_atomic(deliv_dir / "delivery-manifest.json", manifest)
    # Bundle everything (manifest included) for one-click download.
    bundle = deliv_dir / "ckrs-web-muse-bundle.zip"
    with zipfile.ZipFile(bundle, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for name in [*files.keys(), "delivery-manifest.json"]:
            data = (deliv_dir / name).read_bytes()
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, data)
    return manifest
