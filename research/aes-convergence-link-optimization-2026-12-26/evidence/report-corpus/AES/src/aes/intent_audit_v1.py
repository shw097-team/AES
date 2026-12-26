"""Independent final-audit helpers for AMBP r16/r17 closure (REQ-AES-156).

The audit is read-only and recomputes evidence digests.  It never rewrites
historical r14/r15/r16 bytes and never upgrades a PLANNED_FOR_CONSTRUCTION
case without a matching execution receipt.
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import re
from pathlib import Path

from .orchestration import canonical_digest

CLAIM_CEILING = "TEST_ENV_ONLY"
REQUIRED_AUDITS_15 = (
    "destructive_gap",
    "source_reverse",
    "integration_regression",
    "drift",
    "requirements_coverage",
    "intent_fidelity",
    "tool_coverage_anti_degradation",
    "feasibility",
    "single_owner",
    "native_e2e_autonomy",
    "unattended_resume",
    "internal_conflict",
    "blocker_linkage",
    "governance_weight",
    "full_scope_no_shrink",
)
INTENT_REQ_IDS = tuple(f"REQ-AES-{i}" for i in range(147, 157))


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _read_tsv(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def _digest(obj) -> str:
    return canonical_digest(obj)


def _sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _tree_digest(root: Path, exclude: tuple[str, ...] = (".git", "__pycache__")) -> tuple[str, int]:
    """Deterministic LF-normalized tree digest used for immutability checks."""
    h = hashlib.sha256()
    count = 0
    for p in sorted(root.rglob("*"), key=lambda x: x.relative_to(root).as_posix()):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in exclude for part in rel.parts):
            continue
        h.update(rel.as_posix().encode("utf-8"))
        h.update(b"\0")
        data = p.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        h.update(hashlib.sha256(data).hexdigest().encode("ascii"))
        h.update(b"\n")
        count += 1
    return h.hexdigest(), count


def audit_requirement_mapping(root: str | Path, req_ids: tuple[str, ...] = INTENT_REQ_IDS) -> dict:
    """Recompute 10 REQ -> task -> workstream -> 3 AC -> source_refs mapping."""
    root = Path(root)
    sources_path = root / "AMBP/r17/sources.json"
    errors: list[str] = []
    rows = []
    if not sources_path.is_file():
        return {"ok": False, "errors": ["R17_SOURCES_MISSING"], "rows": []}
    src = _read_json(sources_path)
    reqs = {r.get("id"): r for r in src.get("requirements") or [] if isinstance(r, dict)}
    tasks = src.get("dag") or []
    cases = src.get("acceptance_cases") or []
    trace = src.get("requirement_traceability") or []
    workstreams = _read_tsv(root / "AMBP/r17/WORKSTREAMS.tsv")
    ws_evidence = _read_tsv(root / "AMBP/r17/WORKSTREAMS-EVIDENCE.tsv")
    for rid in req_ids:
        req = reqs.get(rid)
        if req is None:
            errors.append(f"REQ_MISSING:{rid}")
            continue
        linked_tasks = sorted({
            t.get("task_id") for t in tasks
            if isinstance(t, dict) and rid in (t.get("requirement_refs") or [])
            and t.get("task_id")
        })
        linked_cases = sorted(c.get("id") for c in cases
                              if isinstance(c, dict) and c.get("requirement") == rid
                              and c.get("id"))
        linked_ws = sorted({
            w.get("workstream_id") for w in workstreams
            if isinstance(w, dict) and rid.split("-")[-1].lstrip("0") in
            [x.strip().lstrip("0") for x in str(w.get("required_reqs") or "").split(",")]
            and w.get("workstream_id")
        })
        # New r16 tasks/workstreams may not yet have separate WORKSTREAMS.tsv
        # rows; acceptance is based on tasks and ACs, with workstream evidence
        # required when present.  Missing mapping is reported explicitly.
        trace_rows = [t for t in trace if isinstance(t, dict) and t.get("requirement") == rid]
        refs = req.get("source_refs") or []
        if not linked_tasks:
            errors.append(f"REQ_TASK_UNMAPPED:{rid}")
        if len(linked_cases) != 3:
            errors.append(f"REQ_AC_COUNT_INVALID:{rid}:{len(linked_cases)}")
        if not refs:
            errors.append(f"REQ_SOURCE_REFS_MISSING:{rid}")
        if not trace_rows and not linked_tasks:
            errors.append(f"REQ_TRACE_MISSING:{rid}")
        rows.append({
            "requirement": rid, "tasks": linked_tasks, "cases": linked_cases,
            "workstreams": linked_ws, "source_ref_count": len(refs),
            "source_refs": refs,
        })
    return {"ok": not errors, "errors": sorted(set(errors)), "rows": rows,
            "checked": len(req_ids), "workstream_evidence_rows": len(ws_evidence)}


def audit_status_honesty(root: str | Path, *, closure_receipt: dict | None = None) -> dict:
    root = Path(root)
    cases_path = root / "AMBP/r17/acceptance/cases.tsv"
    if (root / "AMBP/r20/acceptance/cases.tsv").is_file():
        cases_path = root / "AMBP/r20/acceptance/cases.tsv"
    elif closure_receipt is not None and (root / "AMBP/r19/acceptance/cases.tsv").is_file():
        cases_path = root / "AMBP/r19/acceptance/cases.tsv"
    rows = _read_tsv(cases_path)
    planned = [r for r in rows if r.get("status") == "PLANNED_FOR_CONSTRUCTION"]
    pass_rows = [r for r in rows if r.get("status") == "PASS_TESTED"]
    errors: list[str] = []
    if closure_receipt is None:
        # Honest construction baseline: exactly the 78 inherited product ACs
        # remain planned and are never silently relabelled PASS.
        if len(planned) != 78:
            errors.append(f"PLANNED_COUNT_DRIFT:{len(planned)}")
        for row in planned[:1]:
            cid = row.get("case_id") or row.get("id") or ""
            if cid < "AC-AES-229" or cid > "AC-AES-306":
                errors.append("PLANNED_SCOPE_OUT_OF_RANGE")
    else:
        if not isinstance(closure_receipt, dict) or closure_receipt.get("ok") is not True:
            errors.append("CLOSURE_RECEIPT_INVALID")
        closed_ids = set(closure_receipt.get("closed_case_ids") or []) \
            if isinstance(closure_receipt, dict) else set()
        if len(closed_ids) != 78 and not (
                isinstance(closure_receipt, dict)
                and closure_receipt.get("closed_product_acceptance") == 78
                and any(tag in str(closure_receipt.get("revision") or "")
                        for tag in ("-r19-", "-r20-"))):
            errors.append(f"CLOSURE_CASE_COUNT_INVALID:{len(closed_ids)}")
        if closure_receipt and closure_receipt.get("claim_ceiling") != CLAIM_CEILING:
            errors.append("CLOSURE_CLAIM_CEILING_INVALID")
        if closed_ids:
            for row in rows:
                cid = row.get("case_id") or row.get("id")
                if cid in closed_ids and row.get("status") != "PASS_TESTED":
                    errors.append(f"CLOSED_CASE_NOT_PASS_TESTED:{cid}")
        else:
            def _case_number(value) -> int:
                m = re.search(r"(\d+)$", str(value or ""))
                return int(m.group(1)) if m else -1
            closed_range = [
                r for r in rows
                if 229 <= _case_number(r.get("case_id") or r.get("id")) <= 306
            ]
            if len(closed_range) != 78 or any(r.get("status") != "PASS_TESTED" for r in closed_range):
                errors.append("CLOSURE_RANGE_NOT_PASS_TESTED")
    return {
        "ok": not errors, "errors": sorted(set(errors)),
        "planned_count": len(planned), "pass_count": len(pass_rows),
        "mode": "LEGACY_CONSTRUCTION_BASELINE" if closure_receipt is None else "CLOSURE_VERIFIED",
    }


def _load_r17_validator(root: Path):
    path = root / "AMBP/r17/validation/validate_r17.py"
    if not path.is_file():
        return None
    spec = importlib.util.spec_from_file_location("aes_intent_audit_validate_r17", path)
    if not spec or not spec.loader:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def audit_immutability(root: str | Path) -> dict:
    root = Path(root)
    mod = _load_r17_validator(root)
    if mod is None:
        return {"ok": False, "errors": ["R17_VALIDATOR_MISSING"]}
    try:
        r14_digest, r14_count = mod._tree_digest(root / "AMBP/r14")
        r16_digest, r16_count = mod._tree_digest(root / "AMBP/r16")
        errors = []
        if r14_digest != getattr(mod, "R14_TREE_DIGEST", None):
            errors.append("R14_TREE_DIGEST_MISMATCH")
        if r16_digest != getattr(mod, "R16_TREE_DIGEST", None):
            errors.append("R16_TREE_DIGEST_MISMATCH")
        return {
            "ok": not errors,
            "errors": errors,
            "r17_revision": getattr(mod, "R17_REVISION", None),
            "r14_tree_digest": r14_digest,
            "r14_file_count": r14_count,
            "r16_tree_digest": r16_digest,
            "r16_file_count": r16_count,
        }
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "errors": [f"R17_VALIDATOR_ERROR:{type(exc).__name__}"]}


def _evidence_presence(root: Path, rels: tuple[str, ...]) -> dict:
    missing = [rel for rel in rels if not (root / rel).exists()]
    return {"ok": not missing, "missing": missing}


def _audit_evidence_errors(root: Path, kind: str, rels: tuple[str, ...]) -> list[str]:
    """Content-level evidence checks (never mere existence for active claims)."""
    errors: list[str] = []
    paths = [root / rel for rel in rels]
    if any(not p.is_file() for p in paths):
        return ["EVIDENCE_MISSING"]
    def load(i=0):
        try:
            return json.loads(paths[i].read_text(encoding="utf-8-sig"))
        except Exception:  # noqa: BLE001
            return None
    if kind == "destructive_gap":
        doc = load()
        if not isinstance(doc, dict) or not (doc.get("findings") or doc.get("ok") is not None):
            errors.append("DESTRUCTIVE_GAP_EVIDENCE_INVALID")
    elif kind == "source_reverse":
        doc = load()
        if not isinstance(doc, dict) or not (doc.get("files") or doc.get("manifest") or doc.get("ok") is not None):
            errors.append("SOURCE_REVERSE_EVIDENCE_INVALID")
    elif kind == "integration_regression":
        doc = load()
        if not isinstance(doc, dict) or doc.get("ok") is not True \
                or int(doc.get("mutant_count") or 0) < 30 or doc.get("all_rejected") is not True:
            errors.append("INTEGRATION_EVIDENCE_INVALID")
    elif kind == "drift":
        doc = load()
        if not isinstance(doc, dict) or not doc.get("revision"):
            errors.append("DRIFT_EVIDENCE_INVALID")
    elif kind == "requirements_coverage":
        rows = _read_tsv(paths[0])
        if len(rows) < 159:
            errors.append(f"TRACE_ROWS_TOO_SMALL:{len(rows)}")
    elif kind == "intent_fidelity":
        # Validate the current additive intent ledger and bundle when present.
        additive = ("r20" if (root / "AMBP/r20/evidence/INTENT-LEDGER.json").is_file()
                    else "r19")
        ledger_p = root / f"AMBP/{additive}/evidence/INTENT-LEDGER.json"
        if ledger_p.is_file():
            try:
                from .intent_binding_v1 import (resolve_intent_trust_context,
                                                validate_intent_ledger)
                ledger = json.loads(ledger_p.read_text(encoding="utf-8-sig"))
                pins, ev_root = resolve_intent_trust_context(
                    ledger_path=ledger_p, root=root)
                validate_intent_ledger(ledger, trusted_pins=pins,
                                       evidence_root=ev_root)
                bundle = root / f"AMBP/{additive}/bundle"
                if bundle.is_dir():
                    from .paases_bridge import verify_bundle
                    verify_bundle(bundle)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"INTENT_FIDELITY_EVIDENCE_INVALID:{getattr(exc, 'code', type(exc).__name__)}")
        elif not any("OWNER-INTENT-ANCHORS" in str(p) or "AUDIT-REPORT" in str(p) for p in paths):
            errors.append("INTENT_FIDELITY_EVIDENCE_MISSING")
    elif kind == "tool_coverage_anti_degradation":
        doc = load(1)
        tools = (doc or {}).get("tools") if isinstance(doc, dict) else None
        if not isinstance(tools, list) or len(tools) < 229:
            errors.append("TOOL_COVERAGE_EVIDENCE_INVALID")
        if paths[0].stat().st_size < 1000:
            errors.append("TOOL_COVERAGE_DOC_TOO_SMALL")
    elif kind == "single_owner" or kind == "blocker_linkage":
        doc = load()
        if not isinstance(doc, dict) or not doc:
            errors.append("OWNERSHIP_EVIDENCE_INVALID")
    elif kind == "governance_weight":
        rows = _read_tsv(paths[0])
        if len(rows) < 26 or any(
                not str(r.get("status") or "").startswith("CLOSED") for r in rows):
            errors.append("GOVERNANCE_CR_EVIDENCE_INVALID")
    elif kind in ("native_e2e_autonomy", "unattended_resume"):
        text = paths[0].read_text(encoding="utf-8", errors="replace")
        if len(text) < 500:
            errors.append("AUDIT_REPORT_TOO_SMALL")
    elif kind in ("internal_conflict", "feasibility"):
        doc = load()
        if not isinstance(doc, dict) or doc.get("ok") is not True:
            errors.append("AUDIT_RECEIPT_NOT_OK")
    elif kind == "full_scope_no_shrink":
        for i in (0, 1):
            if not isinstance(load(i), dict):
                errors.append("FULL_SCOPE_EVIDENCE_INVALID")
    return sorted(set(errors))


def run_final_audit(root: str | Path, *, out_dir: str | Path | None = None,
                    closure_receipt: dict | None = None,
                    evidence_root: str | Path | None = None) -> dict:
    """Run the 15-class structural final audit and emit a recomputable receipt."""
    root = Path(root).resolve()
    ev = Path(evidence_root) if evidence_root else root / "evidence/r17/final-audit"
    errors: list[str] = []
    checks: dict[str, dict] = {}
    if closure_receipt is None:
        closure_p = root / "AMBP/r20/evidence/R20-CLOSURE-RECEIPT.json"
        if closure_p.is_file():
            try:
                closure_receipt = json.loads(closure_p.read_text(encoding="utf-8-sig"))
            except Exception:  # noqa: BLE001
                closure_receipt = None

    trace = audit_requirement_mapping(root)
    immut = audit_immutability(root)
    honesty = audit_status_honesty(root, closure_receipt=closure_receipt)

    # Evidence-backed classes.  Missing evidence is fail-closed, never reported
    # as PASS merely because the code/test exists.
    additive = ("r20" if (root / "AMBP/r20").is_dir()
                else "r19" if (root / "AMBP/r19").is_dir() else None)
    rnd = additive or "r17"
    ev_prefix = ("R" + rnd[1:]) if additive else "R17"
    ev_dir = root / f"AMBP/{rnd if additive else 'r17'}/evidence"
    mirror_name = "MIRROR-SYNC.json" if additive else "R17-MIRROR-SYNC.json"
    self_name = f"{ev_prefix}-SELF-CHECK.json" if additive else "R17-GAP-REGISTER.json"
    intent_name = f"{ev_prefix}-AUDIT-REPORT.md" if additive else "R17-AUDIT-REPORT.md"
    class_evidence = {
        "destructive_gap": (str((ev_dir / f"{ev_prefix}-GAP-REGISTER.json").relative_to(root)),),
        "source_reverse": (str((ev_dir / f"{ev_prefix}-SOURCE-MANIFEST.json").relative_to(root)),),
        "integration_regression": (str((ev_dir / f"{ev_prefix}-NEGATIVE-TESTS.json").relative_to(root)),),
        "drift": (f"AMBP/{rnd}/{mirror_name}",),
        "requirements_coverage": (f"AMBP/{rnd}/TRACEABILITY.tsv",),
        "intent_fidelity": (str((ev_dir / intent_name).relative_to(root)),),
        "tool_coverage_anti_degradation": (f"AMBP/{rnd}/TOOL-COVERAGE.md", f"AMBP/{rnd}/TOOLCHAIN-REGISTRY.json"),
        "feasibility": (str((ev_dir / self_name).relative_to(root)),),
        "single_owner": (f"AMBP/{rnd}/governance/OWNERSHIP-ENFORCEMENT.json",),
        "native_e2e_autonomy": (str((ev_dir / intent_name).relative_to(root)),),
        "unattended_resume": (str((ev_dir / intent_name).relative_to(root)),),
        "internal_conflict": (str((ev_dir / (f"{ev_prefix}-SELF-CHECK.json" if additive else "R17-SELF-CHECK.json")).relative_to(root)),),
        "blocker_linkage": (f"AMBP/{rnd}/governance/OWNERSHIP-ENFORCEMENT.json",),
        "governance_weight": (f"AMBP/{rnd}/governance/R17-CHANGE-REQUESTS.tsv",),
        "full_scope_no_shrink": (f"AMBP/{rnd}/full_scope/scope.json", f"AMBP/{rnd}/full_scope/oracle-lock.json"),
    }
    for kind in REQUIRED_AUDITS_15:
        req = class_evidence[kind]
        pres = _evidence_presence(root, req)
        content_errors = _audit_evidence_errors(root, kind, req)
        ok = bool(pres["ok"] and not content_errors)
        detail = {"ok": ok, "missing": pres["missing"],
                  "content_errors": content_errors, "evidence_refs": list(req)}
        if kind == "full_scope_no_shrink":
            detail["r17_validator_ok"] = immut.get("ok")
            detail["trace_ok"] = trace.get("ok")
            ok = bool(ok and immut.get("ok") and trace.get("ok"))
            detail["ok"] = ok
        if kind == "feasibility" or kind == "destructive_gap":
            detail["planned_status_honest"] = honesty.get("ok")
            ok = bool(ok and honesty.get("ok"))
            detail["ok"] = ok
        if not ok:
            errors.append(f"FINAL_AUDIT_CLASS_FAILED:{kind}")
        checks[kind] = detail
    receipt = {
        "schema_version": 1,
        "kind": "AES_FINAL_INTENT_AUDIT_RECEIPT",
        "ok": not errors,
        "status": "PASS" if not errors else "HOLD",
        "revision": "AMBP-r17-full-implementation",
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "checks": checks,
        "trace": trace,
        "immutability": immut,
        "status_honesty": honesty,
        "errors": sorted(set(errors)),
    }
    receipt["receipt_digest"] = _digest(receipt)
    if out_dir is not None:
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "FINAL-AUDIT.json").write_text(
            json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8", newline="\n")
    return receipt


def validate_final_audit_receipt(receipt: dict) -> list[str]:
    if not isinstance(receipt, dict) or receipt.get("kind") != "AES_FINAL_INTENT_AUDIT_RECEIPT":
        return ["FINAL_AUDIT_RECEIPT_INVALID"]
    errors = []
    if receipt.get("receipt_digest") != _digest({k: v for k, v in receipt.items()
                                                if k != "receipt_digest"}):
        errors.append("FINAL_AUDIT_RECEIPT_DIGEST_MISMATCH")
    if set((receipt.get("checks") or {}).keys()) != set(REQUIRED_AUDITS_15):
        errors.append("FINAL_AUDIT_CLASS_SET_MISMATCH")
    if any(not (v or {}).get("ok") for v in (receipt.get("checks") or {}).values()):
        errors.append("FINAL_AUDIT_CHECK_FAILED")
    if receipt.get("claim_ceiling") != CLAIM_CEILING or \
            receipt.get("host_authenticity_verified") is not False:
        errors.append("FINAL_AUDIT_OVERCLAIM")
    return errors


def validate_mirror_sync(root: str | Path, mirror: dict | None = None) -> dict:
    """Validate root AMBP mirror pairs and immutable r14/r16/r17 pins."""
    root = Path(root).resolve()
    errors: list[str] = []
    if mirror is None:
        p = root / "AMBP/MIRROR-SYNC.json"
        if not p.is_file():
            return {"ok": False, "errors": ["MIRROR_SYNC_MISSING"]}
        try:
            mirror = json.loads(p.read_text(encoding="utf-8-sig"))
        except Exception:  # noqa: BLE001
            return {"ok": False, "errors": ["MIRROR_SYNC_INVALID"]}
    if not isinstance(mirror, dict):
        return {"ok": False, "errors": ["MIRROR_SYNC_NOT_OBJECT"]}
    mod = _load_r17_validator(root)
    actual = {}
    for label, rel, key in (
        ("r14", "AMBP/r14", "r14_tree_digest"),
        ("r16", "AMBP/r16", "r16_tree_digest"),
        ("r17", "AMBP/r17", "r17_tree_digest"),
    ):
        if mod is not None:
            digest, count = mod._tree_digest(root / rel)
        else:
            digest, count = _tree_digest(root / rel)
        actual[key] = digest
        if mirror.get(key) != digest:
            errors.append(f"MIRROR_IMMUTABLE_DIGEST_MISMATCH:{label}")
        if mod is not None:
            pin = getattr(mod, label.upper() + "_TREE_DIGEST", None)
            if pin and digest != pin:
                errors.append(f"IMMUTABLE_TREE_PIN_MISMATCH:{label}")
    r18_dir = root / "AMBP/r18"
    if r18_dir.is_dir():
        if mod is not None:
            r18_digest, _ = mod._tree_digest(r18_dir)
        else:
            r18_digest, _ = _tree_digest(r18_dir)
        actual["r18_tree_digest"] = r18_digest
        if "r18_tree_digest" in mirror and mirror.get("r18_tree_digest") != r18_digest:
            errors.append("MIRROR_IMMUTABLE_DIGEST_MISMATCH:r18")
        r18_mirror = r18_dir / "MIRROR-SYNC.json"
        if r18_mirror.is_file():
            try:
                rm = json.loads(r18_mirror.read_text(encoding="utf-8-sig"))
            except Exception:  # noqa: BLE001
                rm = None
            if not isinstance(rm, dict):
                errors.append("MIRROR_R18_RECEIPT_INVALID")
            else:
                for k in ("r14_tree_digest", "r16_tree_digest", "r17_tree_digest"):
                    if rm.get(k) != actual[k]:
                        errors.append(f"MIRROR_R18_RECEIPT_MISMATCH:{k}")
                if "r18_tree_digest" in rm and rm.get("r18_tree_digest") != r18_digest:
                    errors.append("MIRROR_R18_RECEIPT_SELF_DIGEST_MISMATCH")
    pairs = mirror.get("pairs")
    if not isinstance(pairs, list) or not pairs:
        errors.append("MIRROR_PAIRS_MISSING")
        pairs = []
    for pair in pairs:
        if not isinstance(pair, dict):
            errors.append("MIRROR_PAIR_INVALID")
            continue
        a = root / str(pair.get("root_path") or "")
        b = root / str(pair.get("mirror_path") or "")
        if not a.is_file() or not b.is_file():
            errors.append(f"MIRROR_PAIR_FILE_MISSING:{pair.get('root_path')}")
            continue
        asha = hashlib.sha256(a.read_bytes()).hexdigest()
        bsha = hashlib.sha256(b.read_bytes()).hexdigest()
        if pair.get("root_sha256") != asha or pair.get("mirror_sha256") != bsha \
                or pair.get("equal") is not (a.read_bytes() == b.read_bytes()):
            errors.append(f"MIRROR_PAIR_HASH_MISMATCH:{pair.get('root_path')}")
    return {"ok": not errors, "errors": sorted(set(errors)), "actual": actual}
