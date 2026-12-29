"""Wave 0: convergence baseline fields shared by CLOSEOUT/CEE/EDL records."""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from ..r21.common import CLAIM_CEILING, canonical_digest, sha256_file

REQUIRED_BASELINE_FIELDS = (
    "wall_seconds",
    "tool_calls",
    "blocking_severity_distribution",
    "reseal_count",
    "reseal_seconds",
)


def _as_number(value: Any) -> int | float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value


def _parse_scalar(text: Any) -> int | float | None:
    if text is None:
        return None
    s = str(text).strip()
    try:
        if "." in s or "e" in s.lower():
            return float(s)
        return int(s)
    except ValueError:
        return None


def _parse_raw_log(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip()
    return out


def _derive_provenance(source_path: Path, raw_path: Path) -> tuple[dict[str, Any], list[str]]:
    """Parse the source receipt and raw log; derive the five measured fields."""
    errors: list[str] = []
    derived: dict[str, Any] = {}
    try:
        src = json.loads(source_path.read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return {}, ["SOURCE_RECEIPT_UNREADABLE_JSON"]
    if not isinstance(src, dict):
        return {}, ["SOURCE_RECEIPT_NOT_OBJECT"]
    try:
        raw_text = raw_path.read_text(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        return {}, ["RAW_LOG_UNREADABLE"]
    raw = _parse_raw_log(raw_text)
    if not raw:
        errors.append("RAW_LOG_UNPARSEABLE_KEY_VALUE")
    sess = src.get("session_rollout") if isinstance(src.get("session_rollout"), dict) else {}
    reseal = src.get("reseal_metrics") if isinstance(src.get("reseal_metrics"), dict) else {}
    sev_src = src.get("severity_counts")
    if not isinstance(sev_src, dict):
        sev_src = src.get("review_severity_counts")
    if not isinstance(sev_src, dict):
        sev_src = None
    sev_raw = None
    if "review_findings" in raw:
        try:
            sev_raw = json.loads(raw["review_findings"])
        except Exception:  # noqa: BLE001
            errors.append("RAW_LOG_REVIEW_FINDINGS_UNREADABLE")
    pairs = {
        "wall_seconds": (_as_number(sess.get("wall_seconds")),
                         _parse_scalar(raw.get("wall_seconds"))),
        "tool_calls": (_as_number(sess.get("tool_calls")),
                       _parse_scalar(raw.get("tool_calls"))),
        "reseal_count": (_as_number(reseal.get("reseal_count")),
                         _parse_scalar(raw.get("reseal_count"))),
        "reseal_seconds": (_as_number(reseal.get("last_reseal_seconds")),
                           _parse_scalar(raw.get("last_reseal_seconds"))),
    }
    for field, (src_val, raw_val) in pairs.items():
        if src_val is not None and raw_val is not None:
            if float(src_val) != float(raw_val):
                errors.append("PROVENANCE_SOURCE_LOG_MISMATCH:" + field)
            else:
                derived[field] = src_val
        elif src_val is not None:
            derived[field] = src_val
        elif raw_val is not None:
            derived[field] = raw_val
    if sev_src is not None and sev_raw is not None:
        if sev_src != sev_raw:
            errors.append("PROVENANCE_SOURCE_LOG_MISMATCH:blocking_severity_distribution")
        else:
            derived["blocking_severity_distribution"] = sev_src
    elif sev_src is not None:
        derived["blocking_severity_distribution"] = sev_src
    elif isinstance(sev_raw, dict):
        derived["blocking_severity_distribution"] = sev_raw
    return derived, sorted(set(errors))


def build_convergence_baseline(
    measurements: dict[str, Any],
    *,
    source: str,
    source_receipt_path: str | Path | None = None,
    raw_log_path: str | Path | None = None,
    root: str | Path | None = None,
) -> dict[str, Any]:
    """Normalize measured fields; values must match parsed provenance."""
    rootp = Path(root).resolve() if root else None
    source_sha = None
    raw_sha = None
    provenance_errors: list[str] = []
    sp = None
    rp = None
    if source_receipt_path is None:
        provenance_errors.append("SOURCE_RECEIPT_REQUIRED")
    else:
        sp = Path(source_receipt_path)
        if not sp.is_absolute() and rootp:
            sp = rootp / sp
        if not sp.is_file():
            provenance_errors.append("SOURCE_RECEIPT_MISSING")
        else:
            source_sha = sha256_file(sp)
    if raw_log_path is None:
        provenance_errors.append("RAW_LOG_REQUIRED")
    else:
        rp = Path(raw_log_path)
        if not rp.is_absolute() and rootp:
            rp = rootp / rp
        if not rp.is_file():
            provenance_errors.append("RAW_LOG_MISSING")
        else:
            raw_sha = sha256_file(rp)
    derived: dict[str, Any] = {}
    structural_ok = bool(sp is not None and sp.is_file() and rp is not None and rp.is_file())
    if structural_ok:
        derived, perrors = _derive_provenance(sp, rp)
        provenance_errors.extend(perrors)
        if perrors:
            structural_ok = False
    values: dict[str, Any] = {}
    status: dict[str, str] = {}
    for field in REQUIRED_BASELINE_FIELDS:
        value = measurements.get(field) if isinstance(measurements, dict) else None
        if value is None:
            values[field] = None
            status[field] = "NOT_MEASURED"
            continue
        if not structural_ok:
            values[field] = None
            status[field] = "UNVERIFIED_NO_SOURCE_RECEIPT"
            continue
        if field not in derived:
            provenance_errors.append("MEASURED_VALUE_NOT_IN_PROVENANCE:" + field)
            values[field] = None
            status[field] = "UNVERIFIED_NOT_IN_PROVENANCE"
            continue
        expected = derived[field]
        if field == "blocking_severity_distribution":
            if not isinstance(value, dict):
                values[field] = None
                status[field] = "INVALID_NOT_MEASURED"
            else:
                clean = {str(k): int(v) for k, v in value.items()
                         if isinstance(v, int) and not isinstance(v, bool) and v >= 0}
                if len(clean) != len(value):
                    values[field] = None
                    status[field] = "INVALID_NOT_MEASURED"
                elif clean != expected:
                    provenance_errors.append("PROVENANCE_MISMATCH:" + field)
                    values[field] = None
                    status[field] = "PROVENANCE_MISMATCH"
                else:
                    values[field] = clean
                    status[field] = "MEASURED"
            continue
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
            values[field] = None
            status[field] = "INVALID_NOT_MEASURED"
            continue
        if float(value) != float(expected):
            provenance_errors.append("PROVENANCE_MISMATCH:" + field)
            values[field] = None
            status[field] = "PROVENANCE_MISMATCH"
        else:
            values[field] = value
            status[field] = "MEASURED"
    provenance_ok = not provenance_errors
    doc = {
        "schema_version": 1,
        "kind": "AES_CONVERGENCE_BASELINE",
        "source": source,
        "source_receipt": {
            "path": str(source_receipt_path) if source_receipt_path is not None else None,
            "sha256": source_sha,
        },
        "raw_log": {
            "path": str(raw_log_path) if raw_log_path is not None else None,
            "sha256": raw_sha,
        },
        "provenance_ok": provenance_ok,
        "provenance_errors": sorted(set(provenance_errors)),
        "provenance_derived": derived,
        "measurements": values,
        "fields_status": status,
        "missing_fields": [f for f in REQUIRED_BASELINE_FIELDS if status[f] != "MEASURED"],
        "all_required_measured": all(status[f] == "MEASURED" for f in REQUIRED_BASELINE_FIELDS),
        "ok": bool(provenance_ok and all(status[f] == "MEASURED" for f in REQUIRED_BASELINE_FIELDS)),
        "missing_policy": "NULL_NOT_MEASURED_NEVER_FABRICATE_ZERO",
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
    }
    doc["baseline_digest"] = canonical_digest(doc)
    return doc


def validate_convergence_baseline(doc: dict[str, Any], *, require_measured: bool = False) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(doc, dict) or doc.get("kind") != "AES_CONVERGENCE_BASELINE":
        return {"ok": False, "errors": ["BASELINE_KIND_INVALID"]}
    body = {k: v for k, v in doc.items() if k != "baseline_digest"}
    if doc.get("baseline_digest") != canonical_digest(body):
        errors.append("BASELINE_DIGEST_MISMATCH")
    if doc.get("provenance_ok") is not True:
        errors.extend("BASELINE_PROVENANCE:" + e for e in (doc.get("provenance_errors") or []))
    src = doc.get("source_receipt") or {}
    raw = doc.get("raw_log") or {}
    if not src.get("sha256") or not raw.get("sha256"):
        errors.append("BASELINE_SOURCE_OR_RAW_HASH_MISSING")
    # Re-parse the stored provenance files and recompute measured fields.
    sp = Path(str(src.get("path") or ""))
    rp = Path(str(raw.get("path") or ""))
    if not sp.is_file() or not rp.is_file():
        errors.append("BASELINE_PROVENANCE_FILE_MISSING")
    else:
        if sha256_file(sp) != src.get("sha256") or sha256_file(rp) != raw.get("sha256"):
            errors.append("BASELINE_PROVENANCE_HASH_MISMATCH")
        derived, perrors = _derive_provenance(sp, rp)
        errors.extend("BASELINE_PROVENANCE:" + e for e in perrors)
        measurements = doc.get("measurements") if isinstance(doc.get("measurements"), dict) else {}
        status = doc.get("fields_status") if isinstance(doc.get("fields_status"), dict) else {}
        for field in REQUIRED_BASELINE_FIELDS:
            if measurements.get(field) is None:
                continue
            if field not in derived:
                errors.append("BASELINE_PROVENANCE_RECOMPUTE_MISSING:" + field)
            elif status.get(field) == "MEASURED" and measurements.get(field) != derived[field]:
                errors.append("BASELINE_PROVENANCE_RECOMPUTE_MISMATCH:" + field)
    measurements = doc.get("measurements")
    status = doc.get("fields_status")
    if not isinstance(measurements, dict) or not isinstance(status, dict):
        errors.append("BASELINE_FIELDS_CONTAINER_MISSING")
    else:
        for field in REQUIRED_BASELINE_FIELDS:
            if field not in measurements or field not in status:
                errors.append("BASELINE_FIELD_MISSING:" + field)
                continue
            if measurements[field] is None and status[field] == "MEASURED":
                errors.append("NULL_CLAIMED_MEASURED:" + field)
            if measurements[field] is not None and status[field] != "MEASURED":
                errors.append("VALUE_NOT_MARKED_MEASURED:" + field)
    if require_measured and not doc.get("all_required_measured"):
        errors.append("BASELINE_INCOMPLETE_NOT_MEASURED")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "claim_ceiling": CLAIM_CEILING}


def project_to_record(baseline: dict[str, Any], record: dict[str, Any],
                      *, record_kind: str) -> dict[str, Any]:
    """Add baseline fields to CEE/EDL/CLOSEOUT records without dropping data."""
    out = copy.deepcopy(record)
    out["convergence_baseline"] = copy.deepcopy(baseline)
    out["record_kind"] = record_kind
    out["claim_scope"] = out.get("claim_scope") or "DESCRIPTIVE_ONLY"
    return out


__all__ = [
    "REQUIRED_BASELINE_FIELDS", "build_convergence_baseline",
    "project_to_record", "validate_convergence_baseline",
]
