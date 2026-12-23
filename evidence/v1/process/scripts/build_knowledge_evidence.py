#!/usr/bin/env python3
"""Build AES v1.0.0 knowledge/research evidence artifacts.

Deterministic, stdlib-only builder for REQ-AES-110 / REQ-AES-128:

* semantic-ledger-242.json : 242 unique SRC rows from the real 10-volume
  tutorial inventory, with exact source quote / locator / sha256 and
  rule-based disposition + positive/negative applicability.
* aikd-obligations.json : real AIKD.zip member listing plus 45 REQ / 32 drift
  docs with raw sha256 and open-tracking dispositions.
* retrieval-acl.json : executable ACL-prefiltered retrieval, cache
  invalidation, offline in-process fallback and verified-claim receipts.

All outputs are deterministic JSON (sorted keys, UTF-8, no timestamps) and
never claim semantic PASS from mechanical indexing.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


WORKSPACE = Path(__file__).resolve().parents[2]
AES_DIR = WORKSPACE / "AES"
RESEARCH_DIR = WORKSPACE / "research"
SOURCE_DIR = WORKSPACE / "source"

TUTORIAL_RESEARCH_DIR = (
    RESEARCH_DIR / "aes-ai-tutorials-extract-microrefactor-2026-12-23"
)
VOLUME_RESEARCH_DIR = (
    RESEARCH_DIR / "aes-v1.0.0-fullstack-microrefactor-2026-12-23"
)
AIKD_DIR = (
    SOURCE_DIR / "歷史原始意圖／原意／討論／方案／報告／藍圖" / "AIKD"
)
AIKD_RESEARCH_DIR = AIKD_DIR / "AIKD_研究"
TUTORIAL_SOURCE_DIR = SOURCE_DIR / "AI教程_1208"
OUT_DIR = AES_DIR / "evidence" / "v1" / "knowledge"

sys.path.insert(0, str(AES_DIR / "src"))
from aes import knowledge_v1 as kv  # noqa: E402


FAMILY_CONSUMER = {
    "fde_workflow_delivery": "pa_ases.fde_execute",
    "sdd_fde_review_workflow": "pa_ases.blueprint_compiler+aes.closure",
    "knowledge_rag_ontology": "ckrs.aikd+aes.knowledge_v1",
    "agent_orchestration_tooling": "aes.capability_routing+sbb.trc",
}
FAMILY_NEGATIVE = {
    "fde_workflow_delivery": (
        "Tutorial narrative is not Owner authority or a formal REQ/OpenSpec; "
        "must not replace AMBP gates, prove delivery, or upgrade to semantic PASS."
    ),
    "sdd_fde_review_workflow": (
        "ASR-derived tutorial may distort commands/tool names and cannot serve "
        "as an exact test or oracle; must not bypass fresh review or claim a "
        "verified workflow."
    ),
    "knowledge_rag_ontology": (
        "Tutorial description is not AIKD implementation or benchmark evidence; "
        "must not create a second retriever/runtime, relax ACL prefilter, or "
        "claim retrieval quality without measurement."
    ),
    "agent_orchestration_tooling": (
        "Tool/framework tutorial is not SBB/TRC qualification; no "
        "license/probe/consumer/rollback proof; must not become a second "
        "runtime/scheduler or bypass the AES control plane."
    ),
}
DISPOSITION_CEILING = {
    "ADOPT_CANDIDATE": "CURATED_CANDIDATE_METHOD_ONLY_NOT_SEMANTICALLY_ADJUDICATED",
    "SUPPORT_ONLY": "SUPPORT_CONTEXT_ONLY_NOT_SEMANTICALLY_ADJUDICATED",
    "REJECTED": "REJECTED_NO_ADOPTION_CLAIM",
    "DEFER": "DEFERRED_PENDING_SBB_TRC_NOT_EVALUATED",
    "NOT_APPLICABLE": "NOT_APPLICABLE_NO_CLAIM",
}
NOT_APPLICABLE_TITLE_MARKERS = (
    "课程导学",
    "环境准备",
    "学习路线",
    "弯道超车",
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def read_utf8(path: Path) -> str:
    return path.read_bytes().decode("utf-8")


def write_json(path: Path, value: Any) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    path.write_bytes(payload.encode("utf-8"))
    return {"path": str(path.relative_to(WORKSPACE)).replace("\\", "/"),
            "sha256": sha256_bytes(payload.encode("utf-8")),
            "bytes": len(payload.encode("utf-8"))}


def read_csv_rows(path: Path) -> tuple[list[dict[str, str]], list[str], str]:
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    rows = [dict(row) for row in reader]
    return rows, list(reader.fieldnames or []), sha256_bytes(raw)


def normalize_curated_disposition(value: str) -> str:
    mapping = {
        "ADOPT_CANDIDATE": "ADOPT_CANDIDATE",
        "SUPPORT": "SUPPORT_ONLY",
        "SUPPORT_ONLY": "SUPPORT_ONLY",
        "REJECT": "REJECTED",
        "REJECTED": "REJECTED",
        "DEFER": "DEFER",
        "NOT_APPLICABLE": "NOT_APPLICABLE",
    }
    return mapping.get(str(value).strip().upper(), "SUPPORT_ONLY")


def metadata_line(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return True
    if stripped.startswith("#") or stripped.startswith("```"):
        return True
    metadata_prefixes = (
        "- Source ",
        "- Read ",
        "- Part ",
        "- Split:",
        "- Slice ",
        "- Fine ",
        "- File ",
        "- Body Mode",
        "- Original ",
    )
    return stripped.startswith(metadata_prefixes)


def extract_quote(
    volume_text: str,
    lines: list[str],
    line_offsets: list[int],
    start_line: int,
    end_line: int,
    heading_fallback: str,
) -> dict:
    """Extract an exact substring from the real source line range."""

    total = len(lines)
    start = max(1, min(int(start_line), total))
    end = max(start, min(int(end_line), total))
    segment_indices = list(range(start - 1, end))
    fence_idx = None
    for idx in segment_indices:
        if "## Source Fence" in lines[idx]:
            fence_idx = idx
            break
    search_indices = (
        [i for i in segment_indices if i > fence_idx]
        if fence_idx is not None
        else segment_indices
    )
    body_indices = [i for i in search_indices if not metadata_line(lines[i])]
    if not body_indices:
        body_indices = [
            i for i in segment_indices
            if lines[i].strip() and not lines[i].strip().startswith(("#", "```"))
        ]
    if body_indices:
        first = body_indices[0]
        last = first
        # Grow over contiguous source lines until a readable excerpt is formed.
        for candidate in range(first, min(first + 4, total)):
            if candidate != first and (metadata_line(lines[candidate]) or candidate > end - 1):
                break
            last = candidate
            raw_slice = volume_text[line_offsets[first] : line_offsets[last] + len(lines[last])]
            if len(raw_slice.strip()) >= 90:
                break
        quote = volume_text[line_offsets[first] : line_offsets[last] + len(lines[last])]
        quote = quote.strip()
        if len(quote) > 220:
            quote = quote[:220].rstrip()
        if quote and quote in volume_text:
            return {
                "quote": quote,
                "quote_origin": "raw_source",
                "quote_lines": [first + 1, last + 1],
            }
    return {
        "quote": heading_fallback,
        "quote_origin": "inventory_heading_fallback",
        "quote_lines": [start, end],
    }


def classify_row(
    row: dict[str, str],
    curated_by_src: dict[str, list[dict[str, str]]],
) -> dict:
    src_id = row["source_id"]
    family = row["topic_family"]
    entries = curated_by_src.get(src_id, [])
    curated_ids = sorted(e["id"] for e in entries)
    if entries:
        raw_disps = {normalize_curated_disposition(e["disposition"]) for e in entries}
        if "REJECTED" in raw_disps:
            disposition = "REJECTED"
            rule = "curated_reject_precedence"
        elif "ADOPT_CANDIDATE" in raw_disps:
            disposition = "ADOPT_CANDIDATE"
            rule = "curated_adopt_candidate"
        else:
            disposition = "SUPPORT_ONLY"
            rule = "curated_support_only"
        assets = " | ".join(dict.fromkeys(e["reusable_asset"] for e in entries))
        risks = " | ".join(dict.fromkeys(e["rationale_risks"] for e in entries))
        targets = " | ".join(dict.fromkeys(e["aes_targets"] for e in entries))
        reason = (
            f"Curated extraction {','.join(curated_ids)} maps to {disposition} "
            f"(rule {rule}); assets: {assets}; targets: {targets}; curated "
            "candidate input only, not semantic PASS"
        )
        if len(raw_disps) > 1:
            reason += (
                f"; curated conflict {sorted(raw_disps)} resolved deterministically "
                "with REJECTED>ADOPT_CANDIDATE>SUPPORT_ONLY precedence"
            )
        negative = f"Curated risks: {risks}; {FAMILY_NEGATIVE[family]}"
        basis = "curated_extraction"
    else:
        marker = next(
            (m for m in NOT_APPLICABLE_TITLE_MARKERS if m in row["title"]), None
        )
        if marker:
            disposition = "NOT_APPLICABLE"
            rule = f"mechanical_title_marker:{marker}"
            reason = (
                f"Mechanical title-keyword marker '{marker}' identifies an "
                "onboarding/environment/roadmap segment rather than a reusable "
                f"method or schema; no semantic adjudication; inventory rationale: {row['rationale']}"
            )
        elif row["disposition"] == "DEFER_TOOL_EVAL":
            disposition = "DEFER"
            rule = "mechanical_defer_tool_eval"
            reason = (
                f"Mechanical inventory triage DEFER_TOOL_EVAL in {family}; tool/eval "
                "deferred pending SBB/TRC qualification (license, probe, consumer, "
                f"rollback); inventory rationale: {row['rationale']}"
            )
        elif row["disposition"] == "CANDIDATE_METHOD":
            disposition = "SUPPORT_ONLY"
            rule = "mechanical_candidate_method_support_only"
            reason = (
                f"Mechanical inventory triage CANDIDATE_METHOD in {family}; no "
                "per-source semantic adjudication performed; retained as support/"
                f"candidate context only; inventory rationale: {row['rationale']}"
            )
        else:
            disposition = "DEFER"
            rule = "mechanical_unknown_defer"
            reason = (
                f"Unrecognized mechanical triage {row['disposition']} deferred "
                f"fail-closed; inventory rationale: {row['rationale']}"
            )
        negative = (
            f"{FAMILY_NEGATIVE[family]} Mechanical triage only; provenance/ASR "
            "accuracy and official source alignment not verified."
        )
        if disposition == "DEFER":
            negative += (
                " Deferred until SBB/TRC license/probe/consumer/rollback and local "
                "offline fallback verification."
            )
        elif disposition == "NOT_APPLICABLE":
            negative += (
                " No adoption claim; onboarding/environment/roadmap material is "
                "outside method/schema scope."
            )
        basis = "mechanical_inventory"

    if disposition == "REJECTED":
        negative += (
            " Rejected for AES runtime adoption; must not replace raw or become "
            "a runtime dependency."
        )
        consumer = "none:rejected_no_consumer"
    elif disposition == "NOT_APPLICABLE":
        consumer = "none:not_applicable"
    elif disposition == "DEFER":
        consumer = f"{FAMILY_CONSUMER[family]};sbb_trc_gate(deferred)"
    else:
        consumer = FAMILY_CONSUMER[family]
    return {
        "disposition": disposition,
        "classification_basis": basis,
        "classification_rule": rule,
        "curated_extraction_ids": curated_ids,
        "applicability_reason": reason,
        "negative_applicability": negative,
        "consumer": consumer,
    }


def build_semantic_ledger() -> tuple[dict, dict]:
    inventory_path = TUTORIAL_RESEARCH_DIR / "tutorial-inventory.csv"
    volume_inventory_path = VOLUME_RESEARCH_DIR / "tutorial-volume-inventory.json"
    extractions_path = TUTORIAL_RESEARCH_DIR / "tutorial-extractions.csv"

    inv_rows, inv_fields, inv_sha = read_csv_rows(inventory_path)
    if len(inv_rows) != 242:
        raise SystemExit(f"tutorial inventory must have 242 rows, got {len(inv_rows)}")
    if len({r["source_id"] for r in inv_rows}) != 242:
        raise SystemExit("tutorial inventory source_id values must be unique")

    volume_inventory = json.loads(volume_inventory_path.read_text(encoding="utf-8"))
    if volume_inventory.get("total_src_index_rows") != 242:
        raise SystemExit("volume inventory declares a different source count")

    extraction_rows, extraction_fields, extraction_sha = read_csv_rows(extractions_path)
    curated_by_src: dict[str, list[dict[str, str]]] = defaultdict(list)
    for extraction in extraction_rows:
        for src in (part.strip() for part in extraction["source_ids"].split(";")):
            if src:
                curated_by_src[src].append(extraction)

    volumes: dict[str, dict[str, Any]] = {}
    for volume_entry in volume_inventory["volumes"]:
        volume = str(volume_entry["path"]).split("AI教程_1208_")[-1].replace(".md", "")
        # Resolve volume name from basename without relying on a localized split.
        path = WORKSPACE / volume_entry["path"]
        raw_bytes = path.read_bytes()
        actual_sha = sha256_bytes(raw_bytes)
        if actual_sha != volume_entry["sha256"]:
            raise SystemExit(f"volume sha mismatch for {path}")
        text = raw_bytes.decode("utf-8")
        lines = text.splitlines()
        if len(lines) != volume_entry["lines"]:
            raise SystemExit(f"volume line mismatch for {path}")
        if path.name != f"AI教程_1208_{volume}.md":
            volume = path.stem.replace("AI教程_1208_", "")
        offsets: list[int] = []
        pos = 0
        for line in text.splitlines(keepends=True):
            offsets.append(pos)
            pos += len(line)
        offsets.append(pos)
        if len(offsets) < len(lines) + 1:
            offsets.extend([pos] * (len(lines) + 1 - len(offsets)))
        volumes[volume] = {
            "text": text,
            "lines": lines,
            "offsets": offsets[: len(lines) + 1],
            "sha256": actual_sha,
            "file": path.name,
            "bytes": len(raw_bytes),
            "lines_count": len(lines),
        }

    ledger_rows: list[dict[str, Any]] = []
    for row in inv_rows:
        volume = row["volume"]
        vol = volumes.get(volume)
        start_line = int(row["section_start_line"])
        end_line = int(row["section_end_line"])
        locator = f"{volume}:{start_line}-{end_line}"
        heading = row["title"].split("/")[-1]
        if vol is not None:
            quote_info = extract_quote(
                vol["text"], vol["lines"], vol["offsets"],
                start_line, end_line, heading,
            )
            volume_sha = vol["sha256"]
            source_file = vol["file"]
        else:
            quote_info = {
                "quote": heading,
                "quote_origin": "inventory_heading_fallback",
                "quote_lines": [start_line, end_line],
            }
            volume_sha = ""
            source_file = ""
        quote = quote_info["quote"]
        quote_sha = kv.sha256_text(quote)
        cls = classify_row(row, curated_by_src)
        evidence_span = {
            "locator": locator,
            "quote": quote,
            "sha256": quote_sha,
            "line_range": [start_line, end_line],
        }
        ledger_rows.append({
            "src_id": row["source_id"],
            "volume": volume,
            "locator": locator,
            "quote": quote,
            "sha256": quote_sha,
            "volume_sha256": volume_sha,
            "source_file": source_file,
            "quote_origin": quote_info["quote_origin"],
            "quote_lines": quote_info["quote_lines"],
            "family": row["topic_family"],
            "aes_domains": row["aes_domains"].split("|") if row["aes_domains"] else [],
            "title": row["title"],
            "disposition": cls["disposition"],
            "applicability_reason": cls["applicability_reason"],
            "negative_applicability": cls["negative_applicability"],
            "consumer": cls["consumer"],
            "claim_ceiling": DISPOSITION_CEILING[cls["disposition"]],
            "acl": ["public:research"],
            "version": "aes-v1.0.0-research-2026-12-23",
            "retrieval_route": "LOCAL_IN_PROCESS_LEXICAL",
            "evidence_span": evidence_span,
            "mechanical_disposition": row["disposition"],
            "mechanical_rationale": row["rationale"],
            "classification_basis": cls["classification_basis"],
            "classification_rule": cls["classification_rule"],
            "curated_extraction_ids": cls["curated_extraction_ids"],
            "semantic_pass": False,
        })

    ledger_rows.sort(key=lambda r: r["src_id"])
    disposition_counts = Counter(r["disposition"] for r in ledger_rows)
    family_counts = Counter(r["family"] for r in ledger_rows)
    quote_origins = Counter(r["quote_origin"] for r in ledger_rows)
    basis_counts = Counter(r["classification_basis"] for r in ledger_rows)
    ledger = {
        "schema": "aes.knowledge.semantic_ledger.v1",
        "requirement": ["REQ-AES-110", "REQ-AES-128"],
        "kind": "tutorial_242_source_semantic_applicability_ledger",
        "coverage_status": "LIMITED",
        "semantic_pass": False,
        "claim_ceiling": (
            "MECHANICAL_INDEX_WITH_RULE_BASED_TRIAGE_ONLY_NOT_SEMANTICALLY_ADJUDICATED"
        ),
        "classification_method": (
            "Deterministic rule-based triage from real tutorial-inventory.csv "
            "fields/title plus real tutorial-extractions.csv curated entries. "
            "Not human per-source semantic adjudication and not semantic PASS."
        ),
        "hash_rule": (
            "sha256 = SHA-256(UTF-8 quote bytes); volume_sha256 = SHA-256(full "
            "source volume file)"
        ),
        "limitations": [
            "242 SRC records are ASR transcript sections, not 242 independent sources; duplicates and ASR errors are not semantically de-duplicated here.",
            "Quotes are mechanical excerpts from source volumes; disposition/applicability are rule-based candidate triage, not semantic adjudication.",
            "Per-source semantic adjudication, official source cross-check and external evaluation remain OPEN.",
            "Research status remains LIMITED; a separate independent RRR with the same subject/digest is required before formal AMBP admission.",
        ],
        "inputs": {
            "tutorial_inventory": {
                "path": str(inventory_path.relative_to(WORKSPACE)).replace("\\", "/"),
                "sha256": inv_sha, "rows": len(inv_rows), "fields": inv_fields,
            },
            "tutorial_volume_inventory": {
                "path": str(volume_inventory_path.relative_to(WORKSPACE)).replace("\\", "/"),
                "sha256": sha256_file(volume_inventory_path), "volumes": len(volume_inventory["volumes"]),
            },
            "tutorial_extractions": {
                "path": str(extractions_path.relative_to(WORKSPACE)).replace("\\", "/"),
                "sha256": extraction_sha, "rows": len(extraction_rows), "fields": extraction_fields,
            },
            "volumes": [
                {
                    "volume": v,
                    "file": volumes[v]["file"],
                    "sha256": volumes[v]["sha256"],
                    "bytes": volumes[v]["bytes"],
                    "lines": volumes[v]["lines_count"],
                }
                for v in sorted(volumes)
            ],
        },
        "summary": {
            "total_rows": len(ledger_rows),
            "unique_src_ids": len({r["src_id"] for r in ledger_rows}),
            "volumes": len(volumes),
            "family_counts": dict(sorted(family_counts.items())),
            "inventory_disposition_counts": dict(sorted(Counter(r["mechanical_disposition"] for r in ledger_rows).items())),
            "disposition_counts": dict(sorted(disposition_counts.items())),
            "classification_basis_counts": dict(sorted(basis_counts.items())),
            "quote_origin_counts": dict(sorted(quote_origins.items())),
            "rows_with_negative_applicability": sum(
                1 for r in ledger_rows if r["negative_applicability"].strip()
            ),
            "rows_with_evidence_span": sum(
                1 for r in ledger_rows if r["evidence_span"].get("quote")
            ),
            "mechanical_index_only": True,
            "semantic_pass": False,
        },
        "rows": ledger_rows,
    }
    validation = kv.validate_semantic_ledger(ledger)
    if validation["decision"] != "ALLOW":
        raise SystemExit(f"generated ledger failed validation: {validation}")
    summary = {
        "rows": len(ledger_rows),
        "dispositions": dict(sorted(disposition_counts.items())),
        "quote_origins": dict(sorted(quote_origins.items())),
        "ledger_validation": {
            "decision": validation["decision"],
            "claim_ceiling": validation["claim_ceiling"],
        },
    }
    return ledger, summary


def decode_zip_member_name(info: zipfile.ZipInfo) -> str:
    if info.flag_bits & 0x800:
        return info.filename
    try:
        return info.filename.encode("cp437").decode("cp950")
    except (UnicodeEncodeError, UnicodeDecodeError):
        try:
            return info.filename.encode("cp437").decode("big5")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return info.filename


def build_aikd_obligations() -> tuple[dict, dict]:
    zip_path = AIKD_DIR / "AIKD.zip"
    req_path = AIKD_RESEARCH_DIR / "02_AIKD_需求基線與驗收矩陣.csv"
    drift_md_path = AIKD_RESEARCH_DIR / "04_AIKD_代際演變與語意飄移審查.md"
    drift_csv_path = AIKD_RESEARCH_DIR / "_work" / "data" / "drifts.csv"

    zip_sha = sha256_file(zip_path)
    with zipfile.ZipFile(zip_path) as archive:
        members = []
        for info in archive.infolist():
            name = decode_zip_member_name(info)
            is_dir = name.endswith("/") or info.is_dir()
            file_sha = None
            if not is_dir:
                file_sha = sha256_bytes(archive.read(info))
            members.append({
                "name": name,
                "is_dir": is_dir,
                "size": info.file_size,
                "compressed_size": info.compress_size,
                "sha256": file_sha,
            })
    members.sort(key=lambda m: m["name"])
    file_count = sum(1 for m in members if not m["is_dir"])
    dir_count = sum(1 for m in members if m["is_dir"])

    req_raw = req_path.read_bytes()
    req_sha = sha256_bytes(req_raw)
    req_reader = csv.DictReader(io.StringIO(req_raw.decode("utf-8-sig")))
    req_rows_raw = []
    for row in req_reader:
        req_rows_raw.append((req_reader.line_num, dict(row)))
    if len(req_rows_raw) != 45:
        raise SystemExit(f"AIKD requirements must have 45 rows, got {len(req_rows_raw)}")
    req_rows = []
    for line_no, row in req_rows_raw:
        priority = str(row.get("priority") or "").strip().upper()
        req_fields = {
            "req_id": row["req_id"].strip(),
            "priority": priority,
            "area": row["area"],
            "requirement": row["requirement"],
            "source_refs": row["source_refs"],
            "status": row["status"],
            "acceptance": row["acceptance"],
            "current_state": row["current_state"],
        }
        req_rows.append({
            **req_fields,
            "disposition": f"OPEN_TRACKED_{priority}",
            "locator": f"{req_path.name}:{line_no}",
            "doc_sha256": req_sha,
            "row_sha256": kv.canonical_sha256(req_fields),
            "semantic_pass": False,
        })
    req_ids = [r["req_id"] for r in req_rows]
    if len(set(req_ids)) != 45:
        raise SystemExit("AIKD requirement ids must be unique")

    drift_text = read_utf8(drift_md_path)
    drift_md_sha = sha256_bytes(drift_md_path.read_bytes())
    drift_rows = []
    for line_no, line in enumerate(drift_text.splitlines(), start=1):
        match = re.match(r"^\|\s*(D-[0-9A-Za-z]+)\s*\|", line)
        if not match:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 8:
            raise SystemExit(f"unexpected AIKD drift row shape at line {line_no}")
        drift_id, topic, earlier, later, evidence, finding, classification, severity = cells
        drift_fields = {
            "drift_id": drift_id,
            "topic": topic,
            "earlier": earlier,
            "later": later,
            "evidence": evidence,
            "finding": finding,
            "classification": classification,
            "severity": severity,
        }
        drift_rows.append({
            **drift_fields,
            "disposition": f"OPEN_DRIFT_TRACKED_{severity}",
            "locator": f"{drift_md_path.name}:{line_no}",
            "doc_sha256": drift_md_sha,
            "row_sha256": kv.canonical_sha256(drift_fields),
            "semantic_pass": False,
        })
    if len(drift_rows) != 32:
        raise SystemExit(f"AIKD drift review must have 32 rows, got {len(drift_rows)}")
    drift_ids = [r["drift_id"] for r in drift_rows]
    if len(set(drift_ids)) != 32:
        raise SystemExit("AIKD drift ids must be unique")

    crosscheck = {"present": drift_csv_path.is_file()}
    if drift_csv_path.is_file():
        csv_rows, _, csv_sha = read_csv_rows(drift_csv_path)
        csv_ids = {str(r.get("drift_id", "")).strip() for r in csv_rows}
        crosscheck.update({
            "path": str(drift_csv_path.relative_to(WORKSPACE)).replace("\\", "/"),
            "sha256": csv_sha,
            "rows": len(csv_rows),
            "ids_equal_markdown": csv_ids == set(drift_ids),
        })
        if csv_ids != set(drift_ids):
            raise SystemExit("AIKD drift markdown and csv ids diverge")

    research_docs = []
    for doc_path in (
        req_path,
        drift_md_path,
        AIKD_RESEARCH_DIR / "08_AIKD_需求基線.json",
        AIKD_RESEARCH_DIR / "07_AIKD_自驗收報告.md",
    ):
        if doc_path.is_file():
            research_docs.append({
                "path": str(doc_path.relative_to(WORKSPACE)).replace("\\", "/"),
                "sha256": sha256_file(doc_path),
                "bytes": doc_path.stat().st_size,
            })

    artifact = {
        "schema": "aes.knowledge.aikd_obligations.v1",
        "requirement": ["REQ-AES-110", "REQ-AES-128"],
        "kind": "aikd_raw_archive_and_obligation_index",
        "raw_sha256": zip_sha,
        "claim_ceiling": (
            "RAW_ARCHIVE_LISTING_AND_OBLIGATION_INDEX_ONLY_NOT_NRTV_SEMANTIC_ADJUDICATION"
        ),
        "semantic_pass": False,
        "raw_archive": {
            "path": str(zip_path.relative_to(WORKSPACE)).replace("\\", "/"),
            "sha256": zip_sha,
            "bytes": zip_path.stat().st_size,
            "member_count": len(members),
            "file_count": file_count,
            "dir_count": dir_count,
            "name_encoding": "cp950 legacy ZIP member names decoded deterministically",
            "members": members,
        },
        "requirement_baseline": {
            "path": str(req_path.relative_to(WORKSPACE)).replace("\\", "/"),
            "sha256": req_sha,
            "bytes": len(req_raw),
            "declared_count": 45,
            "rows": req_rows,
        },
        "drift_review": {
            "path": str(drift_md_path.relative_to(WORKSPACE)).replace("\\", "/"),
            "sha256": drift_md_sha,
            "bytes": drift_md_path.stat().st_size,
            "declared_count": 32,
            "csv_crosscheck": crosscheck,
            "rows": drift_rows,
        },
        "research_docs": research_docs,
        "nrtv": {
            "status": "NOT_ESTABLISHED",
            "verified": False,
            "pass": False,
            "reason": (
                "Original AIKD archive, 45-REQ baseline and 32-drift review are "
                "indexed with raw sha256 only. No NRTV semantics, DOC-00/EEE "
                "semantic closure, replacement gate or external semantic "
                "qualification evidence is supplied or claimed."
            ),
        },
        "replacement_status": "NOT_ESTABLISHED",
        "external_semantic_qualification": False,
        "summary": {
            "zip_member_count": len(members),
            "zip_file_count": file_count,
            "zip_dir_count": dir_count,
            "req_count": len(req_rows),
            "req_priority_counts": dict(sorted(Counter(r["priority"] for r in req_rows).items())),
            "req_disposition_counts": dict(sorted(Counter(r["disposition"] for r in req_rows).items())),
            "drift_count": len(drift_rows),
            "drift_severity_counts": dict(sorted(Counter(r["severity"] for r in drift_rows).items())),
            "drift_disposition_counts": dict(sorted(Counter(r["disposition"] for r in drift_rows).items())),
            "semantic_pass": False,
        },
        "limitations": [
            "Mechanical archive/member listing and obligation index only; no NRTV or external semantic qualification.",
            "45 REQ and 32 drift dispositions stay OPEN_TRACKED; absence of raw/semantic closure is retained as OPEN.",
            "AIKD research documents are historical inputs, not current AES authority or Owner approval.",
        ],
    }
    validation = kv.validate_aikd_obligations(artifact)
    if validation["decision"] != "ALLOW":
        raise SystemExit(f"generated AIKD artifact failed validation: {validation}")
    summary = {
        "zip_members": len(members),
        "files": file_count,
        "dirs": dir_count,
        "reqs": len(req_rows),
        "drifts": len(drift_rows),
        "validation": {
            "decision": validation["decision"],
            "claim_ceiling": validation["claim_ceiling"],
        },
    }
    return artifact, summary


def build_retrieval_acl() -> tuple[dict, dict]:
    store = kv.KnowledgeStore(store_id="aes-knowledge-evidence-fixture")
    public_content = (
        "AES knowledge layer local fallback evidence span. Raw source record "
        "alpha for deterministic retrieval and ACL prefilter."
    )
    restricted_content = (
        "ZZ-RESTRICTED-MARKER restricted board memo for group knowledge_private. "
        "Do not leak to unauthorized principals."
    )
    add_public = store.add_raw(
        "kb:public:001", public_content, locator="kb://public/001:1-2",
        version="1.0.0", acl=["group:knowledge"], consumer="aes.knowledge_v1",
        retrieval_route="LOCAL_IN_PROCESS_LEXICAL",
    )
    add_restricted = store.add_raw(
        "kb:restricted:001", restricted_content, locator="kb://restricted/001:1-2",
        version="1.0.0", acl=["group:knowledge_private"], consumer="aes.knowledge_v1",
        retrieval_route="LOCAL_IN_PROCESS_LEXICAL",
    )
    span_public = kv.span_from_lines(public_content, 1, 1, locator="kb://public/001:1-2")
    span_restricted = kv.span_from_lines(restricted_content, 1, 1, locator="kb://restricted/001:1-2")
    struct_public = store.add_structure("kb:public:001", [span_public])
    struct_restricted = store.add_structure("kb:restricted:001", [span_restricted])
    sem_public = store.add_semantic(
        "kb:public:001", content="Derived wiki summary view of public record; raw remains canonical source of truth.",
        evidence_spans=[span_public], consumer="ckrs.aikd.summary_view",
        derived_kind="wiki_summary",
    )
    sem_restricted = store.add_semantic(
        "kb:restricted:001", content="Derived AIKD-style summary view of restricted record; does not replace raw.",
        evidence_spans=[span_restricted], consumer="ckrs.aikd.summary_view",
        derived_kind="aikd_summary",
    )
    records_before = store.list_records()

    alice_groups = ["knowledge", "knowledge_private"]
    public_q = "local fallback evidence span"
    restricted_q = "ZZ-RESTRICTED-MARKER"

    query_public_1 = store.retrieve(
        public_q, principal="user:alice", groups=alice_groups, top_k=3
    )
    query_public_2 = store.retrieve(
        public_q, principal="user:alice", groups=alice_groups, top_k=3
    )
    allowed_restricted = store.retrieve(
        restricted_q, principal="user:alice", groups=alice_groups, top_k=3
    )
    allowed_restricted_cached = store.retrieve(
        restricted_q, principal="user:alice", groups=alice_groups, top_k=3
    )
    denied_bob = store.retrieve(
        restricted_q, principal="user:bob", groups=["knowledge"], top_k=3
    )
    access_denied_guest = store.retrieve(
        restricted_q, principal="guest:mallory", groups=[], top_k=3
    )

    updated_public_content = (
        public_content + " v2 updated digest after source digest change."
    )
    change_receipt = store.add_raw(
        "kb:public:001", updated_public_content, locator="kb://public/001:1-2",
        version="1.0.1", acl=["group:knowledge"], consumer="aes.knowledge_v1",
        retrieval_route="LOCAL_IN_PROCESS_LEXICAL",
    )
    inspect_updated_public = store.inspect_record("kb:public:001")
    inspect_unaffected_restricted = store.inspect_record("kb:restricted:001")
    public_after_change = store.retrieve(
        public_q, principal="user:alice", groups=alice_groups, top_k=3
    )
    restricted_after_change = store.retrieve(
        restricted_q, principal="user:alice", groups=alice_groups, top_k=3
    )

    def offline_retriever(*_args: Any, **_kwargs: Any) -> Any:
        raise ConnectionError("offline: remote retriever unreachable (deterministic fixture)")

    fallback_receipt = store.retrieve(
        public_q, principal="user:alice", groups=alice_groups, top_k=3,
        online_retriever=offline_retriever, allow_fallback=True,
    )
    fallback_claim = {
        "fallback_used": True,
        "route": "LOCAL_IN_PROCESS_FALLBACK",
        "results_count": len(fallback_receipt.get("results") or []),
        "claim": "offline retrieval served by verified local in-process fallback",
    }
    fallback_verification = store.verify_fallback_claim(fallback_claim, fallback_receipt)
    fake_receipt = {
        "operation": "retrieve", "decision": "ALLOW",
        "route": "LOCAL_IN_PROCESS_FALLBACK", "fallback_used": True,
        "fallback_verified": True, "results": [{"quote": "fabricated"}],
        "semantic_pass": False,
    }
    fake_verification = store.verify_fallback_claim(
        {"fallback_used": True, "route": "LOCAL_IN_PROCESS_FALLBACK", "results_count": 1},
        fake_receipt,
    )
    tampered_receipt = json.loads(json.dumps(fallback_receipt))
    tampered_receipt["results"] = []
    tampered_verification = store.verify_fallback_claim(fallback_claim, tampered_receipt)
    fallback_disabled = store.retrieve(
        public_q, principal="user:alice", groups=alice_groups, top_k=3,
        online_retriever=offline_retriever, allow_fallback=False,
    )

    restricted_marker = "ZZ-RESTRICTED-MARKER"
    denied_case_text = json.dumps(denied_bob.get("results"), ensure_ascii=False, sort_keys=True)
    access_denied_text = json.dumps(access_denied_guest.get("results"), ensure_ascii=False, sort_keys=True)
    public_after_text = json.dumps(public_after_change, ensure_ascii=False, sort_keys=True)

    stale_public_semantics = [
        e for e in inspect_updated_public.get("semantics", [])
        if e.get("status") == "INVALIDATED_STALE"
    ]
    valid_restricted_semantics = [
        e for e in inspect_unaffected_restricted.get("semantics", [])
        if e.get("status") == "DERIVED_UNVERIFIED"
    ]
    invalidation = change_receipt.get("invalidation") or {}
    assertions = {
        "acl_prefilter_before_scoring": (
            query_public_1.get("acl_prefilter") == "BEFORE_SCORING"
            and denied_bob.get("status") == "NO_MATCH"
            and denied_bob.get("denied_count", 0) >= 1
        ),
        "denied_receipt_has_no_restricted_marker": restricted_marker not in denied_case_text,
        "access_denied_receipt_has_no_restricted_marker": restricted_marker not in access_denied_text,
        "access_denied_guest_decision_deny": (
            access_denied_guest.get("decision") == "DENY"
            and access_denied_guest.get("error_code") == "ACCESS_DENIED"
        ),
        "cache_hit_before_change": query_public_2.get("cache_hit") is True,
        "source_digest_change_invalidated_public_structure": invalidation.get("structure_invalidated") is True,
        "source_digest_change_invalidated_only_changed_source_semantics": (
            len(stale_public_semantics) >= 1
            and len(valid_restricted_semantics) >= 1
            and invalidation.get("semantics_invalidated_count") == len(stale_public_semantics)
        ),
        "cache_invalidated_on_digest_change": (
            invalidation.get("cache_entries_invalidated", 0) >= 1
            and public_after_change.get("cache_hit") is False
        ),
        "updated_raw_digest_returned_after_change": (
            public_after_change.get("decision") == "ALLOW"
            and public_after_change.get("results")
            and public_after_change["results"][0]["raw_sha256"] == kv.sha256_text(updated_public_content)
            and restricted_marker not in public_after_text
        ),
        "unaffected_restricted_record_still_retrievable": (
            restricted_after_change.get("decision") == "ALLOW"
            and restricted_after_change.get("results")
            and restricted_after_change["results"][0]["source_id"] == "kb:restricted:001"
        ),
        "offline_fallback_local_in_process": (
            fallback_receipt.get("decision") == "ALLOW"
            and fallback_receipt.get("route") == "LOCAL_IN_PROCESS_FALLBACK"
            and fallback_receipt.get("fallback_used") is True
            and fallback_receipt.get("fallback_verified") is True
            and fallback_receipt.get("local_execution_verified") is True
            and bool(fallback_receipt.get("results"))
        ),
        "fallback_claim_verified": (
            fallback_verification.get("decision") == "ALLOW"
            and fallback_verification.get("verified_fallback") is True
        ),
        "fake_fallback_claim_rejected": (
            fake_verification.get("decision") == "DENY"
            and fake_verification.get("error_code") == "UNVERIFIED_FALLBACK_CLAIM"
        ),
        "tampered_fallback_receipt_rejected": (
            tampered_verification.get("decision") == "DENY"
            and tampered_verification.get("error_code") == "UNVERIFIED_FALLBACK_CLAIM"
        ),
        "fallback_disabled_rejected": (
            fallback_disabled.get("decision") == "DENY"
            and fallback_disabled.get("error_code") == "ONLINE_RETRIEVER_FAILED_NO_FALLBACK"
        ),
    }
    if not all(assertions.values()):
        raise SystemExit(f"retrieval/ACL assertions failed: {assertions}")

    records_meta = [
        {
            "source_id": r.get("source_id"),
            "sha256": r.get("sha256"),
            "version": r.get("version"),
            "locator": r.get("locator"),
            "acl": r.get("acl"),
            "consumer": r.get("consumer"),
            "retrieval_route": r.get("retrieval_route"),
            "evidence_span": r.get("evidence_span"),
            "claim_ceiling": r.get("claim_ceiling"),
            "semantic_pass": r.get("semantic_pass"),
        }
        for r in records_before.get("records", [])
    ]
    artifact = {
        "schema": "aes.knowledge.retrieval_acl_evidence.v1",
        "requirement": ["REQ-AES-128", "REQ-AES-110"],
        "fixture": (
            "Synthetic local knowledge corpus; restricted marker is a fake canary, "
            "not a production secret."
        ),
        "claim_ceiling": (
            "RETRIEVAL_ACL_CACHE_INVALIDATION_AND_FALLBACK_BEHAVIOR_ONLY_NOT_SEMANTIC_ADJUDICATION"
        ),
        "semantic_pass": False,
        "prefilter_order": "ACL checked before token scoring; denied content never enters results",
        "source_records": records_meta,
        "raw_setup_receipts": {
            "add_public": add_public,
            "add_restricted": add_restricted,
            "structure_public": struct_public,
            "structure_restricted": struct_restricted,
            "semantic_public": sem_public,
            "semantic_restricted": sem_restricted,
        },
        "allowed_case": allowed_restricted,
        "allowed_case_cache_hit": allowed_restricted_cached,
        "denied_case": denied_bob,
        "access_denied_case": access_denied_guest,
        "cache_invalidation": {
            "before_change_query_1": query_public_1,
            "before_change_query_2": query_public_2,
            "restricted_query_before_change": allowed_restricted,
            "source_change_receipt": change_receipt,
            "inspect_updated_public": inspect_updated_public,
            "inspect_unaffected_restricted": inspect_unaffected_restricted,
            "after_change_query_public": public_after_change,
            "after_change_query_restricted": restricted_after_change,
        },
        "offline_fallback_case": fallback_receipt,
        "fallback_claim_verification": fallback_verification,
        "unverified_fallback_claim_rejection": fake_verification,
        "tampered_fallback_receipt_rejection": tampered_verification,
        "fallback_disabled_rejection": fallback_disabled,
        "assertions": assertions,
    }
    summary = {
        "allowed_results": len(allowed_restricted.get("results") or []),
        "denied_status": denied_bob.get("status"),
        "access_denied_decision": access_denied_guest.get("decision"),
        "cache_invalidated": invalidation.get("cache_entries_invalidated"),
        "stale_public_semantics": len(stale_public_semantics),
        "valid_restricted_semantics": len(valid_restricted_semantics),
        "fallback_route": fallback_receipt.get("route"),
        "fallback_claim_verification": fallback_verification.get("decision"),
        "assertions_all_true": all(assertions.values()),
    }
    return artifact, summary


def main() -> int:
    ledger, ledger_summary = build_semantic_ledger()
    aikd, aikd_summary = build_aikd_obligations()
    retrieval, retrieval_summary = build_retrieval_acl()
    outputs = {
        "semantic-ledger-242.json": write_json(OUT_DIR / "semantic-ledger-242.json", ledger),
        "aikd-obligations.json": write_json(OUT_DIR / "aikd-obligations.json", aikd),
        "retrieval-acl.json": write_json(OUT_DIR / "retrieval-acl.json", retrieval),
    }
    receipt = {
        "schema": "aes.knowledge.build_receipt.v1",
        "claim_ceiling": (
            "DETERMINISTIC_EVIDENCE_BUILD_ONLY_NOT_SEMANTIC_ADJUDICATION"
        ),
        "semantic_pass": False,
        "outputs": outputs,
        "summaries": {
            "semantic_ledger_242": ledger_summary,
            "aikd_obligations": aikd_summary,
            "retrieval_acl": retrieval_summary,
        },
    }
    print(json.dumps(receipt, ensure_ascii=False, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
