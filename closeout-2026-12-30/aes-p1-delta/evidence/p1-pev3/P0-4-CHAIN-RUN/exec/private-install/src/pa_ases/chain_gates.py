"""Real nine-gate evidence for the PA-ASES thin chain (r23 P0-4).

Evidence fields are treated as untrusted claims. Validation re-reads every
referenced file inside the chain root and re-executes the canonical PA APIs
(``assure.consume``, ``assure_v1.pytest_summary_allowed``, OIRP ledger/store,
``sbb_v1`` decision/dual-consumption checks) plus a fresh subprocess for the
chain-local review gate.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from . import assure as assure_mod
from . import assure_v1, compiler_v1, intent_ledger_store_v1, oirp_v1, sbb_v1
from .fde_v1 import NINE_GATES

CLAIM_CEILING = "TEST_ENV_ONLY"
KIND = "AES_PA_CHAIN_NINE_GATE_RECEIPT"
FRESH_KIND = "AES_PA_CHAIN_FRESH_REVIEW_RECEIPT"
EXPECTED_SCOPE = "B3-thin-local"
CANONICAL_PARSER_ALLOWED = ["1 passed"]


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def sha256_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _utc(dt: datetime | None = None) -> str:
    d = dt or datetime.now(timezone.utc)
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _check_hex(value: Any) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(c in "0123456789abcdef" for c in value.lower()))


def resolve_within(root: Path, ref: Any, *, must_exist: bool = True) -> Path:
    if not isinstance(ref, str) or not ref.strip():
        raise ValueError("REF_MISSING")
    if Path(ref).is_absolute() or ref.startswith(("\\", "/")):
        raise ValueError(f"REF_ABSOLUTE_FORBIDDEN:{ref}")
    p = (root / ref).resolve()
    try:
        p.relative_to(root.resolve())
    except ValueError:
        raise ValueError(f"REF_ESCAPE_FORBIDDEN:{ref}")
    if must_exist and not p.exists():
        raise ValueError(f"REF_NOT_FOUND:{ref}")
    return p


def _rel(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def build_sbb_artifacts(root: Path, subject_digest: str, *, now: datetime | None = None) -> dict[str, Any]:
    """Create clearly-labelled local SBB decision/receipts bound to the chain."""
    root = Path(root)
    now_dt = now or datetime.now(timezone.utc)
    valid_from = _utc(now_dt - timedelta(hours=1))
    expires = _utc(now_dt + timedelta(days=30))
    evaluated = _utc(now_dt - timedelta(seconds=1))
    consumed = _utc(now_dt - timedelta(seconds=1))
    sbb_dir = root / "assurance" / "sbb"
    receipts_dir = sbb_dir / "receipts"
    receipts_dir.mkdir(parents=True, exist_ok=True)
    source_rel = "bundle/bundle.json"
    source_path = root / source_rel
    if not source_path.is_file():
        raise FileNotFoundError(source_rel)
    source_sha = sha256_file(source_path)
    record = {
        "schema_version": 1,
        "kind": sbb_v1.DECISION_KIND,
        "decision_id": "SBB-R23-PA-CHAIN-0001",
        "outcome_id": "OUTCOME-PA-CHAIN-GATES",
        "mission_id": "PA-ASES-NATIVE-CONSTRUCTION",
        "trigger_basis": "r23_p0_4_chain_receipt_verification",
        "decision": "REUSE_AS_IS",
        "current_stage": "CONSUMED",
        "evidence_kind": "DESIGN_CONTRACT_TESTED",
        "pin": "AES r23 TEST_ENV_ONLY local chain",
        "authority": "PA-ASES local chain source root",
        "owner": "Main",
        "fit_gap": "One local SBB decision record binds PA chain gates to the exact bundle digest.",
        "rollback": "Remove assurance/sbb artifacts and re-run the thin chain; no installation is authorized.",
        "install_authorized": False,
        "consumer_phase": "DESIGN_COMPILE",
        "consumer_task_id": "P0-4",
        "consumers": ["PACK03", "PACK04", "FDE_TRC"],
        "selection_ladder": ["NAMED", "SELECTED", "QUALIFIED", "ACTIVE", "CONSUMED"],
        "record_version": "v1",
        "source_refs": [source_rel],
        "source_sha256": {source_rel: source_sha},
        "candidates": [
            {
                "name": "Single canonical PA chain with SBB decision binding",
                "disposition": "REUSE_AS_IS",
                "fit_gap": "Reuse the existing canonical sbb_v1 contract with local TEST_ENV_ONLY receipts.",
                "why_or_reject": "Keeps one registry and binds all three consumers to one output digest.",
            },
            {
                "name": "Unbound boolean-map nine-gate placeholder",
                "disposition": "REJECT",
                "fit_gap": "No real receipt consumption and no bindable output digest.",
                "why_or_reject": "Rejected as a fake self-asserting gate.",
            },
        ],
        "reuse_validity": {
            "reusable": True,
            "scope": ["P0-4"],
            "source_version": "AES-PA-ASES-r23",
            "revalidate_on": ["source_digest_change", "bundle_digest_change"],
            "valid_from": valid_from,
            "expires_at": expires,
        },
        "expires_at": expires,
        "freshness": {
            "evaluated_at": evaluated,
            "max_age_days": 30,
            "source_digest": "",
        },
    }
    record["freshness"]["source_digest"] = sbb_v1.source_fingerprint(record)
    record = sbb_v1.seal_record(record)
    registry = {
        "schema_version": 1,
        "kind": sbb_v1.REGISTRY_KIND,
        "registry_id": sbb_v1.REGISTRY_ID,
        "single_registry_policy": "ONE shared SBB decision-record registry",
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "decisions": [record],
    }
    reg_path = sbb_dir / "registry.json"
    reg_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    receipts: dict[str, Path] = {}
    receipt_docs: dict[str, dict[str, Any]] = {}
    for consumer, stage in (("PACK03", "DESIGN_COMPILE"), ("PACK04", "DESIGN_COMPILE"),
                            ("FDE_TRC", "EXECUTE_TRC")):
        receipt = {
            "schema_version": 1,
            "kind": sbb_v1.RECEIPT_KIND,
            "receipt_id": f"SBB-CONSUMER-{consumer}-P0-4",
            "decision_id": record["decision_id"],
            "output_digest": record["output_digest"],
            "consumer": consumer,
            "consumer_stage": stage,
            "registry_ref": _rel(root, reg_path),
            "consumed_at": consumed,
            "effect": "Local TEST_ENV_ONLY consumption of the chain gate decision.",
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
            "synthetic": True,
            "receipt_origin": "pa_ases.chain_gates:r23-p0-4-local-test-env",
            "installed": False,
            "install_attempted": False,
        }
        rp = receipts_dir / f"{consumer}.json"
        rp.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        receipts[consumer] = rp
        receipt_docs[consumer] = receipt
    return {
        "registry": registry,
        "registry_path": reg_path,
        "decision": record,
        "receipts": receipts,
        "receipt_docs": receipt_docs,
        "subject_digest": subject_digest,
    }


def _verify_chain_inputs(root: Path, manifest: dict[str, Any], *,
                         expected_scope: str = EXPECTED_SCOPE,
                         now: datetime | None = None) -> dict[str, Any]:
    """Recompute every base gate input from actual files + canonical APIs."""
    root = Path(root)
    now_dt = now or datetime.now(timezone.utc)
    now_s = _utc(now_dt)
    errors: list[str] = []
    checks: dict[str, dict[str, Any]] = {name: {"ok": False, "errors": []} for name in NINE_GATES}
    computed: dict[str, Any] = {}

    def add(gate: str, err: str) -> None:
        checks[gate]["errors"].append(err)
        errors.append(f"{gate}:{err}")

    subject_digest = str(manifest.get("subject_digest") or "")
    if not _check_hex(subject_digest):
        return {"ok": False, "errors": ["MANIFEST_SUBJECT_INVALID"],
                "checks": checks, "computed": computed, "verdict": "REJECT",
                "subject_digest": subject_digest, "claim_ceiling": CLAIM_CEILING,
                "host_authenticity_verified": False}
    bundle_dir = resolve_within(root, manifest.get("bundle_ref", "bundle"))
    if not bundle_dir.is_dir():
        return {"ok": False, "errors": ["BUNDLE_DIR_MISSING"], "checks": checks,
                "computed": computed, "verdict": "REJECT",
                "subject_digest": subject_digest, "claim_ceiling": CLAIM_CEILING,
                "host_authenticity_verified": False}
    actual_subject = assure_mod.tree_digest(bundle_dir)
    computed["subject_tree_digest"] = actual_subject
    if actual_subject != subject_digest:
        add("oracle_lock", "SUBJECT_TREE_DIGEST_MISMATCH")
        add("subject_digest", "SUBJECT_TREE_DIGEST_MISMATCH")

    oracle_path = resolve_within(root, manifest.get("oracle_ref"))
    oracle_doc = _load_json(oracle_path)
    if not isinstance(oracle_doc, dict) or not oracle_doc:
        add("oracle_lock", "ORACLE_DOCUMENT_INVALID")
        oracle_doc = {}
    computed["oracle_digest"] = digest(oracle_doc)
    computed["oracle_exact_ids"] = sorted(str(k) for k in oracle_doc)
    checks["oracle_lock"]["ok"] = not checks["oracle_lock"]["errors"]

    assure_path = resolve_within(root, manifest.get("assure_receipt_ref"))
    computed["assure_receipt_sha256"] = sha256_file(assure_path)
    try:
        assure_receipt = _load_json(assure_path)
    except Exception:
        assure_receipt = {}
        add("exact_case_set", "ASSURE_RECEIPT_INVALID")
        add("raw_exit_zero", "ASSURE_RECEIPT_INVALID")
        add("no_skip_or_tamper", "ASSURE_RECEIPT_INVALID")
    consume_result: dict[str, Any] = {"verdict": "REJECTED", "problems": ["NOT_RUN"]}
    if isinstance(assure_receipt, dict) and assure_receipt:
        body = {k: v for k, v in assure_receipt.items() if k != "receipt_digest"}
        if assure_receipt.get("kind") != "PAASES_ASSURANCE_RECORD":
            add("exact_case_set", "ASSURE_KIND_INVALID")
        if assure_receipt.get("generator") != "pa_ases.assure.run_exact_set":
            add("exact_case_set", "ASSURE_GENERATOR_INVALID")
        if assure_receipt.get("receipt_digest") != digest(body):
            add("exact_case_set", "ASSURE_RECEIPT_TAMPER")
        try:
            consume_result = assure_mod.consume(
                assure_path,
                expected_exact=sorted(str(k) for k in oracle_doc),
                expected_subject_digest=subject_digest,
                oracle=oracle_doc,
                raw_root=assure_path.parent,
                expected_scope=expected_scope,
                expected_run_id=str(assure_receipt.get("run_id")),
                allow_legacy=False,
            )
        except Exception as exc:  # noqa: BLE001
            consume_result = {"ok": False, "verdict": "REJECTED",
                               "problems": [f"CONSUME_EXCEPTION:{type(exc).__name__}"],
                               "mode": "strict"}
        computed["assure_consume"] = consume_result
        if (consume_result.get("ok") is not True
                or consume_result.get("verdict") != "ACCEPTED"
                or consume_result.get("problems")
                or consume_result.get("mode") != "strict"):
            for gate in ("exact_case_set", "raw_exit_zero", "no_skip_or_tamper"):
                add(gate, "ASSURE_CONSUME_REJECTED:" + ",".join(consume_result.get("problems") or []))
        raw_cases = []
        raw_root = assure_path.parent
        for case in assure_receipt.get("cases") or []:
            if not isinstance(case, dict):
                add("raw_exit_zero", "RAW_CASE_NOT_OBJECT")
                continue
            try:
                rp = resolve_within(raw_root, case.get("raw_ref"))
                raw_doc = _load_json(rp)
                if not isinstance(raw_doc, dict) or raw_doc.get("case_id") != case.get("case_id"):
                    add("raw_exit_zero", f"RAW_CASE_ID_MISMATCH:{case.get('case_id')}")
                if case.get("exit") != 0 or raw_doc.get("exit") != 0:
                    add("raw_exit_zero", f"RAW_EXIT_NONZERO:{case.get('case_id')}")
                if sha256_file(rp) != case.get("raw_sha256"):
                    add("raw_exit_zero", f"RAW_SHA_MISMATCH:{case.get('case_id')}")
                obs = case.get("observed") if isinstance(case.get("observed"), dict) else {}
                if obs.get("skipped"):
                    add("no_skip_or_tamper", f"SKIP:{case.get('case_id')}")
                if obs.get("expected_echo_only"):
                    add("no_skip_or_tamper", f"SYNTHETIC_ECHO:{case.get('case_id')}")
                raw_cases.append({
                    "case_id": case.get("case_id"),
                    "exit": case.get("exit"),
                    "raw_ref": case.get("raw_ref"),
                    "raw_sha256": case.get("raw_sha256"),
                })
            except Exception as exc:  # noqa: BLE001
                add("raw_exit_zero", f"RAW_REF_INVALID:{type(exc).__name__}")
        computed["raw_cases"] = raw_cases
        if assure_receipt.get("problems"):
            add("no_skip_or_tamper", "ASSURE_RUN_PROBLEMS")
        if assure_receipt.get("failures"):
            add("no_skip_or_tamper", "ASSURE_FAILURES")
    checks["exact_case_set"]["ok"] = not checks["exact_case_set"]["errors"]
    checks["raw_exit_zero"]["ok"] = not checks["raw_exit_zero"]["errors"]
    checks["no_skip_or_tamper"]["ok"] = not checks["no_skip_or_tamper"]["errors"]

    try:
        validated_bundle = compiler_v1.validate_bundle_v1(bundle_dir)
        computed["bundle_digest"] = validated_bundle.get("bundle_digest")
        if not isinstance(computed["bundle_digest"], str) or len(computed["bundle_digest"]) != 64:
            add("subject_digest", "BUNDLE_DIGEST_INVALID")
    except Exception as exc:  # noqa: BLE001
        add("subject_digest", f"BUNDLE_VALIDATION_FAILED:{type(exc).__name__}")
    try:
        oirp_sources_path = resolve_within(root, manifest.get("oirp_sources_ref"))
        oirp_sources = _load_json(oirp_sources_path)
        recomputed_oirp = oirp_v1.ingest_sources(oirp_sources)
        if recomputed_oirp.get("ok") is not True:
            add("subject_digest", "OIRP_REINGEST_NOT_OK")
        ledger_path = resolve_within(root, manifest.get("oirp_ledger_ref"))
        ledger_doc = _load_json(ledger_path)
        if ledger_doc.get("ledger_digest") != recomputed_oirp.get("ledger_digest"):
            add("subject_digest", "OIRP_LEDGER_DIGEST_MISMATCH")
        store_dir = resolve_within(root, manifest.get("oirp_store_ref"))
        store_state = intent_ledger_store_v1.verify_ledger_store(store_dir)
        if store_state.get("ok") is not True or int(store_state.get("count") or 0) < 1:
            add("subject_digest", "OIRP_STORE_VERIFY_FAILED")
        recomputed_digest = recomputed_oirp.get("ledger_digest")
        if recomputed_digest not in (store_state.get("ledger_digests") or []):
            add("subject_digest", "OIRP_STORE_LEDGER_MISSING")
        stored_ledgers = intent_ledger_store_v1.read_store(store_dir)
        if not any(isinstance(x, dict) and x.get("ledger_digest") == recomputed_digest
                   and x.get("kind") == "AES_V1_OIRP_LEDGER" for x in stored_ledgers):
            add("subject_digest", "OIRP_STORE_LEDGER_KIND_MISMATCH")
        route_path = resolve_within(root, manifest.get("oirp_route_ref"))
        route_doc = _load_json(route_path)
        route_re = oirp_v1.route_request(str(route_doc.get("route")),
                                         str(route_doc.get("compile_path")))
        if route_re != route_doc:
            add("subject_digest", "OIRP_ROUTE_RECOMPUTE_MISMATCH")
        if route_doc.get("route") not in oirp_v1.ROUTE_PATHS \
                or route_doc.get("compile_path") not in oirp_v1.COMPILE_PATHS:
            add("subject_digest", "OIRP_ROUTE_INVALID")
        computed["oirp"] = {
            "ledger_digest": recomputed_oirp.get("ledger_digest"),
            "store_ok": store_state.get("ok"),
            "store_count": store_state.get("count"),
            "store_head_line_digest": store_state.get("head_line_digest"),
            "route": {"route": route_doc.get("route"),
                      "compile_path": route_doc.get("compile_path")},
            "sources_sha256": sha256_file(oirp_sources_path),
            "ledger_sha256": sha256_file(ledger_path),
            "route_sha256": sha256_file(route_path),
        }
    except Exception as exc:  # noqa: BLE001
        add("subject_digest", f"OIRP_VERIFY_FAILED:{type(exc).__name__}:{exc}")
    checks["subject_digest"]["ok"] = not checks["subject_digest"]["errors"]

    try:
        parser_path = resolve_within(root, manifest.get("parser_log_ref"))
        parser_text = parser_path.read_text(encoding="utf-8", errors="replace")
        parser_ok = assure_v1.pytest_summary_allowed(parser_text, CANONICAL_PARSER_ALLOWED)
        computed["parser"] = {"ok": parser_ok, "sha256": sha256_file(parser_path),
                              "allowed": list(CANONICAL_PARSER_ALLOWED)}
        if not parser_ok:
            add("a1_a2_parser", "A1_A2_PARSER_REJECTED")
    except Exception as exc:  # noqa: BLE001
        add("a1_a2_parser", f"PARSER_LOG_INVALID:{type(exc).__name__}")
    checks["a1_a2_parser"]["ok"] = not checks["a1_a2_parser"]["errors"]

    try:
        sbb = manifest.get("sbb") or {}
        reg_path = resolve_within(root, sbb.get("registry_ref"))
        registry = _load_json(reg_path)
        reg_errors = sbb_v1.validate_registry(registry, now=now_s, root=root)
        if reg_errors or registry.get("registry_id") != sbb_v1.REGISTRY_ID \
                or registry.get("claim_ceiling") != CLAIM_CEILING:
            add("final_gate", "SBB_REGISTRY_INVALID:" + ",".join(reg_errors))
        decisions = registry.get("decisions") or []
        if len(decisions) != 1:
            add("final_gate", "SBB_DECISION_COUNT_INVALID")
            record = {}
        else:
            record = decisions[0]
        if record.get("output_digest") != sbb.get("output_digest") \
                or record.get("decision_id") != sbb.get("decision_id"):
            add("final_gate", "SBB_DECISION_BINDING_MISMATCH")
        receipts = []
        receipt_map = sbb.get("receipt_refs") or {}
        for consumer in ("PACK03", "PACK04", "FDE_TRC"):
            rp = resolve_within(root, receipt_map.get(consumer))
            rd = _load_json(rp)
            receipts.append(rd)
        dual_errors = sbb_v1.verify_dual_consumption(record, receipts, now=now_s, root=root)
        if dual_errors:
            add("final_gate", "SBB_DUAL_CONSUMPTION_INVALID:" + ",".join(dual_errors))
        if {r.get("consumer") for r in receipts} != {"PACK03", "PACK04", "FDE_TRC"}:
            add("final_gate", "SBB_CONSUMER_SET_MISMATCH")
        if any(r.get("claim_ceiling") != CLAIM_CEILING
               or r.get("host_authenticity_verified") is not False for r in receipts):
            add("claim_ceiling", "SBB_CONSUMER_CEILING_INVALID")
        if any(r.get("synthetic") is not True or not str(r.get("receipt_origin") or "").strip()
               for r in receipts):
            add("final_gate", "SBB_LOCAL_ORIGIN_INVALID")
        computed["sbb"] = {
            "registry_sha256": sha256_file(reg_path),
            "decision_id": record.get("decision_id"),
            "output_digest": record.get("output_digest"),
            "receipt_sha256": {
                c: sha256_file(resolve_within(root, receipt_map.get(c)))
                for c in ("PACK03", "PACK04", "FDE_TRC")
            },
            "registry_ok": not reg_errors,
            "dual_consumption_ok": not dual_errors,
        }
    except Exception as exc:  # noqa: BLE001
        add("final_gate", f"SBB_VERIFY_FAILED:{type(exc).__name__}:{exc}")
    if not checks["claim_ceiling"]["errors"]:
        checks["claim_ceiling"]["ok"] = True
    checks["fresh_review"]["ok"] = True
    for name in NINE_GATES[:-1]:
        checks[name]["ok"] = not checks[name]["errors"]
    return {
        "schema_version": 2,
        "kind": FRESH_KIND,
        "reviewer_kind": "PA_CHAIN_LOCAL_FRESH_PROCESS",
        "review_scope": "PA_CHAIN_LOCAL",
        "independent_principal": False,
        "p0_8_authority": False,
        "signed": False,
        "host_authenticity_verified": False,
        "claim_ceiling": CLAIM_CEILING,
        "fresh_process": True,
        "read_only": True,
        "subject_digest": subject_digest,
        "checks": {k: {"ok": v["ok"], "errors": sorted(set(v["errors"]))}
                   for k, v in checks.items() if k != "final_gate"},
        "errors": sorted(set(errors)),
        "verdict": "ACCEPT" if not errors else "REJECT",
        "computed": computed,
    }


def run_fresh_review(root: Path, subject_digest: str, *, expected_scope: str = EXPECTED_SCOPE) -> dict[str, Any]:
    """Run the read-only chain-local fresh verifier in a new Python process."""
    root = Path(root)
    manifest_path = root / "assurance" / "chain-manifest.json"
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    pa_src = str(Path(__file__).resolve().parents[1])
    env["PYTHONPATH"] = pa_src + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    cmd = [sys.executable, "-B", "-m", "pa_ases.chain_gates", "--fresh-review",
           "--root", str(root), "--subject-digest", subject_digest,
           "--expected-scope", expected_scope]
    proc = subprocess.run(cmd, cwd=str(root), env=env, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=120)
    try:
        out = json.loads(proc.stdout)
    except Exception:
        out = {"ok": False, "verdict": "REJECT", "errors": ["FRESH_REVIEW_OUTPUT_INVALID"],
               "checks": {}, "subject_digest": subject_digest}
    out["fresh_review_exit_code"] = proc.returncode
    out["fresh_review_command"] = cmd
    out["fresh_review_manifest_sha256"] = sha256_file(manifest_path)
    out.setdefault("kind", FRESH_KIND)
    out.setdefault("reviewer_kind", "PA_CHAIN_LOCAL_FRESH_PROCESS")
    out.setdefault("review_scope", "PA_CHAIN_LOCAL")
    out.setdefault("independent_principal", False)
    out.setdefault("p0_8_authority", False)
    out.setdefault("signed", False)
    out.setdefault("host_authenticity_verified", False)
    out.setdefault("claim_ceiling", CLAIM_CEILING)
    out.setdefault("fresh_process", True)
    out.setdefault("read_only", True)
    body = {k: v for k, v in out.items() if k != "receipt_digest"}
    out["receipt_digest"] = digest(body)
    return out


def validate_nine_gate_evidence(
    evidence: Any,
    *,
    subject_digest: str,
    root: str | Path | None = None,
    now: datetime | None = None,
    expected_scope: str = EXPECTED_SCOPE,
    verify_fresh: bool = True,
) -> dict[str, Any]:
    """Validate typed nine-gate evidence by recomputing files/APIs and fresh review."""
    errors: list[str] = []
    if not isinstance(evidence, dict):
        return {"ok": False, "errors": ["GATE_EVIDENCE_NOT_OBJECT"]}
    if root is None:
        errs = ["VERIFIER_ROOT_REQUIRED"]
        if any(not isinstance(evidence.get(name), dict) for name in NINE_GATES):
            errs.insert(0, "GATE_EVIDENCE_NOT_OBJECT")
        return {"ok": False, "errors": errs}
    root = Path(root).resolve()
    if not _check_hex(subject_digest):
        return {"ok": False, "errors": ["SUBJECT_DIGEST_INVALID"]}
    now_dt = now or datetime.now(timezone.utc)
    gate_results: dict[str, dict[str, Any]] = {}
    gate_digests: dict[str, str] = {}
    computed: dict[str, Any] = {}
    fresh_ev = evidence.get("fresh_review") if isinstance(evidence.get("fresh_review"), dict) else {}
    manifest_ref = fresh_ev.get("manifest_ref")
    manifest = None
    try:
        manifest_path = resolve_within(root, manifest_ref)
        manifest = _load_json(manifest_path)
        if sha256_file(manifest_path) != fresh_ev.get("manifest_sha256"):
            errors.append("fresh_review:MANIFEST_SHA_MISMATCH")
        if manifest.get("subject_digest") != subject_digest:
            errors.append("fresh_review:MANIFEST_SUBJECT_MISMATCH")
        base = _verify_chain_inputs(root, manifest, expected_scope=expected_scope, now=now_dt)
        computed["base"] = base
    except Exception as exc:  # noqa: BLE001
        base = {"ok": False, "errors": [f"MANIFEST_INVALID:{type(exc).__name__}:{exc}"],
                "checks": {g: {"ok": False, "errors": ["MANIFEST_INVALID"]} for g in NINE_GATES},
                "computed": {}, "subject_digest": subject_digest, "verdict": "REJECT"}
        errors.extend(base["errors"])

    def local_add(gate: str, msg: str) -> None:
        gate_results.setdefault(gate, {"ok": False, "errors": []})["errors"].append(msg)
        errors.append(f"{gate}:{msg}")

    for name in NINE_GATES:
        gate_results[name] = {"ok": False, "errors": []}
    gate_map = {
        "oracle_lock": ("oracle_digest", "oracle_exact_ids"),
        "exact_case_set": ("exact_set",),
        "subject_digest": ("subject_tree_digest", "bundle_digest"),
        "raw_exit_zero": ("cases",),
        "no_skip_or_tamper": ("skip_count",),
        "a1_a2_parser": ("allowed_summaries",),
        "fresh_review": ("review_verdict", "review_subject_digest"),
        "claim_ceiling": ("claim_ceiling", "host_authenticity_verified"),
        "final_gate": ("prior_gate_digests", "aggregate_digest"),
    }
    for name in NINE_GATES:
        ev = evidence.get(name)
        if not isinstance(ev, dict):
            local_add(name, "GATE_EVIDENCE_NOT_OBJECT")
            continue
        for key in gate_map[name]:
            if key not in ev:
                local_add(name, f"FIELD_MISSING:{key}")
        if name == "oracle_lock":
            if ev.get("oracle_digest") != (base.get("computed") or {}).get("oracle_digest"):
                local_add(name, "ORACLE_DIGEST_MISMATCH")
            if sorted(map(str, ev.get("oracle_exact_ids") or [])) != (base.get("computed") or {}).get("oracle_exact_ids"):
                local_add(name, "ORACLE_EXACT_IDS_MISMATCH")
            try:
                op = resolve_within(root, ev.get("oracle_ref"))
                if sha256_file(op) != ev.get("oracle_sha256"):
                    local_add(name, "ORACLE_FILE_SHA_MISMATCH")
            except Exception:
                local_add(name, "ORACLE_REF_INVALID")
        elif name == "exact_case_set":
            if ev.get("consumer_verdict") != "ACCEPTED":
                local_add(name, "CONSUMER_NOT_ACCEPTED")
            if ((base.get("computed") or {}).get("assure_consume") or {}).get("verdict") != "ACCEPTED":
                local_add(name, "ASSURE_CONSUME_REJECTED")
            if sorted(map(str, ev.get("exact_set") or [])) != (base.get("computed") or {}).get("oracle_exact_ids"):
                local_add(name, "EXACT_SET_MISMATCH")
        elif name == "subject_digest":
            if ev.get("subject_tree_digest") != subject_digest:
                local_add(name, "SUBJECT_TREE_MISMATCH")
            if ev.get("bundle_digest") != (base.get("computed") or {}).get("bundle_digest"):
                local_add(name, "BUNDLE_DIGEST_MISMATCH")
            if ev.get("compiler_v1_bundle_digest") != (base.get("computed") or {}).get("bundle_digest"):
                local_add(name, "COMPILER_V1_BUNDLE_MISMATCH")
            oirp = ev.get("oirp") if isinstance(ev.get("oirp"), dict) else {}
            comp_oirp = (base.get("computed") or {}).get("oirp") or {}
            for k in ("ledger_digest", "store_head_line_digest"):
                if oirp.get(k) != comp_oirp.get(k):
                    local_add(name, f"OIRP_{k.upper()}_MISMATCH")
            if oirp.get("route") != comp_oirp.get("route"):
                local_add(name, "OIRP_ROUTE_MISMATCH")
            if (oirp.get("store_verify") or {}).get("ok") is not True:
                local_add(name, "OIRP_STORE_NOT_OK")
        elif name == "raw_exit_zero":
            stored_cases = ev.get("cases") or []
            if not stored_cases:
                local_add(name, "RAW_CASES_MISSING")
            for c in stored_cases:
                if not isinstance(c, dict) or c.get("exit") != 0:
                    local_add(name, "RAW_EXIT_NONZERO")
            comp_cases = (base.get("computed") or {}).get("raw_cases") or []
            if sorted((c.get("case_id"), c.get("exit"), c.get("raw_sha256")) for c in stored_cases
                      if isinstance(c, dict)) != \
                    sorted((c.get("case_id"), c.get("exit"), c.get("raw_sha256")) for c in comp_cases):
                local_add(name, "RAW_CASE_SET_MISMATCH")
        elif name == "no_skip_or_tamper":
            if ev.get("skip_count") != 0:
                local_add(name, "SKIP_COUNT_NONZERO")
            if ev.get("assure_problems") or ev.get("failures"):
                local_add(name, "ASSURE_PROBLEMS_PRESENT")
            if ((base.get("computed") or {}).get("assure_consume") or {}).get("problems"):
                local_add(name, "RECOMPUTED_ASSURE_PROBLEMS")
        elif name == "a1_a2_parser":
            if list(map(str, ev.get("allowed_summaries") or [])) != CANONICAL_PARSER_ALLOWED:
                local_add(name, "PARSER_ALLOWED_NOT_CANONICAL")
            if ((base.get("computed") or {}).get("parser") or {}).get("ok") is not True:
                local_add(name, "A1_A2_PARSER_RECOMPUTE_REJECTED")
            try:
                lp = resolve_within(root, ev.get("log_ref"))
                if sha256_file(lp) != ev.get("log_sha256"):
                    local_add(name, "PARSER_LOG_SHA_MISMATCH")
            except Exception:
                local_add(name, "PARSER_LOG_REF_INVALID")
        elif name == "fresh_review":
            if ev.get("review_verdict") != "ACCEPT":
                local_add(name, "FRESH_REVIEW_NOT_ACCEPT")
            if ev.get("review_subject_digest") != subject_digest:
                local_add(name, "FRESH_REVIEW_SUBJECT_MISMATCH")
            if ev.get("review_scope") != "PA_CHAIN_LOCAL" or \
                    ev.get("independent_principal") is not False or \
                    ev.get("p0_8_authority") is not False or \
                    ev.get("signed") is not False or \
                    ev.get("reviewer_kind") != "PA_CHAIN_LOCAL_FRESH_PROCESS":
                local_add(name, "FRESH_REVIEW_SCOPE_OVERCLAIM")
            try:
                rp = resolve_within(root, ev.get("review_ref"))
                if sha256_file(rp) != ev.get("review_sha256"):
                    local_add(name, "FRESH_REVIEW_SHA_MISMATCH")
                stored_review = _load_json(rp)
                if stored_review.get("kind") != FRESH_KIND or \
                        stored_review.get("verdict") != "ACCEPT" or \
                        stored_review.get("errors") or \
                        stored_review.get("independent_principal") is not False or \
                        stored_review.get("p0_8_authority") is not False or \
                        stored_review.get("signed") is not False:
                    local_add(name, "FRESH_REVIEW_RECEIPT_INVALID")
                body = {k: v for k, v in stored_review.items() if k != "receipt_digest"}
                if stored_review.get("receipt_digest") != digest(body):
                    local_add(name, "FRESH_REVIEW_RECEIPT_DIGEST_MISMATCH")
                if verify_fresh:
                    env = os.environ.copy()
                    env["PYTHONDONTWRITEBYTECODE"] = "1"
                    env["PYTHONUTF8"] = "1"
                    pa_src = str(Path(__file__).resolve().parents[1])
                    env["PYTHONPATH"] = pa_src + (
                        os.pathsep + env["PYTHONPATH"]
                        if env.get("PYTHONPATH") else "")
                    cmd = [sys.executable, "-B", "-m", "pa_ases.chain_gates",
                           "--fresh-review", "--root", str(root),
                           "--subject-digest", subject_digest,
                           "--expected-scope", expected_scope]
                    proc = subprocess.run(cmd, cwd=str(root), env=env,
                                          capture_output=True, text=True,
                                          encoding="utf-8", errors="replace", timeout=120)
                    try:
                        fresh_now = json.loads(proc.stdout)
                    except Exception:
                        fresh_now = {}
                    if (proc.returncode != 0 or fresh_now.get("verdict") != "ACCEPT"
                            or fresh_now.get("errors")
                            or fresh_now.get("checks") != stored_review.get("checks")):
                        local_add(name, "FRESH_REVIEW_RECOMPUTE_REJECTED")
            except Exception as exc:  # noqa: BLE001
                local_add(name, f"FRESH_REVIEW_VERIFY_FAILED:{type(exc).__name__}")
        elif name == "claim_ceiling":
            if ev.get("claim_ceiling") != CLAIM_CEILING:
                local_add(name, "CLAIM_CEILING_INVALID")
            if ev.get("host_authenticity_verified") is not False:
                local_add(name, "HOST_ATTESTATION_OVERCLAIM")
            members = ev.get("member_ceilings")
            if not isinstance(members, list) or not members or any(x != CLAIM_CEILING for x in members):
                local_add(name, "MEMBER_CEILING_INVALID")
            actual_ceilings = [CLAIM_CEILING]
            try:
                oirp_ledger = _load_json(resolve_within(root, manifest.get("oirp_ledger_ref")))
                actual_ceilings.append(str(oirp_ledger.get("claim_ceiling") or ""))
            except Exception:
                actual_ceilings.append("")
            try:
                sbb_manifest = manifest.get("sbb") or {}
                reg = _load_json(resolve_within(root, sbb_manifest.get("registry_ref")))
                actual_ceilings.append(str(reg.get("claim_ceiling") or ""))
                for consumer in ("PACK03", "PACK04", "FDE_TRC"):
                    rd = _load_json(resolve_within(root, (sbb_manifest.get("receipt_refs") or {}).get(consumer)))
                    actual_ceilings.append(str(rd.get("claim_ceiling") or ""))
            except Exception:
                actual_ceilings.append("")
            try:
                fresh_gate_ev = evidence.get("fresh_review") if isinstance(evidence.get("fresh_review"), dict) else {}
                fr = _load_json(resolve_within(root, fresh_gate_ev.get("review_ref")))
                actual_ceilings.append(str(fr.get("claim_ceiling") or ""))
            except Exception:
                actual_ceilings.append("")
            if any(x != CLAIM_CEILING for x in actual_ceilings):
                local_add(name, "ACTUAL_MEMBER_CEILING_INVALID")
        elif name == "final_gate":
            comp_sbb = (base.get("computed") or {}).get("sbb") or {}
            comp_consume = (base.get("computed") or {}).get("assure_consume") or {}
            comp_oirp = (base.get("computed") or {}).get("oirp") or {}
            if comp_sbb.get("registry_ok") is not True or comp_sbb.get("dual_consumption_ok") is not True:
                local_add(name, "SBB_RECOMPUTE_REJECTED")
            if ev.get("consumer_receipt_required") is not True:
                local_add(name, "FINAL_CONSUMER_RECEIPT_REQUIRED_MISSING")
            try:
                if not isinstance(manifest, dict):
                    raise ValueError("MANIFEST_MISSING")
                sbb_manifest = manifest.get("sbb") or {}
                sbb_reg_path = resolve_within(root, sbb_manifest.get("registry_ref"))
                sbb_receipt_refs = sbb_manifest.get("receipt_refs") or {}
                expected_sbb = {
                    "registry_ref": _rel(root, sbb_reg_path),
                    "registry_sha256": comp_sbb.get("registry_sha256"),
                    "decision_id": comp_sbb.get("decision_id"),
                    "output_digest": comp_sbb.get("output_digest"),
                    "receipt_refs": {
                        c: _rel(root, resolve_within(root, sbb_receipt_refs.get(c)))
                        for c in ("PACK03", "PACK04", "FDE_TRC")
                    },
                    "receipt_sha256": comp_sbb.get("receipt_sha256"),
                }
                if ev.get("sbb") != expected_sbb:
                    local_add(name, "FINAL_SBB_METADATA_MISMATCH")
                assure_doc = _load_json(
                    resolve_within(root, manifest.get("assure_receipt_ref")))
                fresh_ev = evidence.get("fresh_review") if isinstance(
                    evidence.get("fresh_review"), dict) else {}
                fresh_path = resolve_within(root, fresh_ev.get("review_ref"))
                fresh_doc = _load_json(fresh_path)
                expected_cons = {
                    "assure_receipt_digest": assure_doc.get("receipt_digest"),
                    "assure_receipt_sha256": (base.get("computed") or {}).get("assure_receipt_sha256"),
                    "consume_verdict": comp_consume.get("verdict"),
                    "fresh_review_sha256": sha256_file(fresh_path),
                    "fresh_review_receipt_digest": fresh_doc.get("receipt_digest"),
                    "oirp_ledger_digest": comp_oirp.get("ledger_digest"),
                    "oirp_store_head_line_digest": comp_oirp.get("store_head_line_digest"),
                    "oirp_route_sha256": comp_oirp.get("route_sha256"),
                    "sbb_registry_sha256": comp_sbb.get("registry_sha256"),
                    "sbb_decision_output_digest": comp_sbb.get("output_digest"),
                    "sbb_consumer_receipt_sha256": comp_sbb.get("receipt_sha256"),
                }
                cons = ev.get("consumed_receipt_digests")
                if not isinstance(cons, dict) or cons != expected_cons:
                    local_add(name, "FINAL_CONSUMED_RECEIPT_DIGEST_MISMATCH")
            except Exception as exc:  # noqa: BLE001
                local_add(name, f"FINAL_SBB_BINDING_VERIFY_FAILED:{type(exc).__name__}")
            stored_prior = ev.get("prior_gate_digests")
            if not isinstance(stored_prior, list) or len(stored_prior) != 8:
                local_add(name, "PRIOR_GATE_DIGESTS_MISSING")
            expected_prior = []
            for g in NINE_GATES[:-1]:
                gev = evidence.get(g) if isinstance(evidence.get(g), dict) else {}
                ok_g = not gate_results.get(g, {}).get("errors")
                expected_prior.append(digest({
                    "gate": g, "subject_digest": subject_digest,
                    "evidence": gev, "ok": ok_g,
                }))
            if stored_prior != expected_prior:
                local_add(name, "PRIOR_GATE_DIGEST_MISMATCH")
            cons = ev.get("consumed_receipt_digests") if isinstance(ev.get("consumed_receipt_digests"), dict) else {}
            expected_agg = digest({
                "subject_digest": subject_digest,
                "prior_gate_digests": expected_prior,
                "consumed_receipt_digests": cons,
            })
            if ev.get("aggregate_digest") != expected_agg:
                local_add(name, "FINAL_AGGREGATE_DIGEST_MISMATCH")
        gate_results[name]["ok"] = not gate_results[name]["errors"]
        gate_digests[name] = digest({
            "gate": name, "subject_digest": subject_digest,
            "evidence": ev, "ok": gate_results[name]["ok"],
        })
    # Fold base-check errors into their gates.
    for gname, gres in (base.get("checks") or {}).items():
        if gname not in gate_results:
            continue
        for e in gres.get("errors") or []:
            if f"{gname}:{e}" not in errors:
                gate_results[gname]["errors"].append(e)
                errors.append(f"{gname}:{e}")
        if gres.get("ok") is not True:
            gate_results[gname]["ok"] = False
        gate_digests[gname] = digest({
            "gate": gname, "subject_digest": subject_digest,
            "evidence": (evidence.get(gname) if isinstance(evidence.get(gname), dict) else {}),
            "ok": gate_results[gname]["ok"],
        })
    if base.get("errors"):
        errors.extend([e for e in base["errors"] if e not in errors])
    if isinstance(evidence.get("final_gate"), dict):
        final_ev = evidence["final_gate"]
        expected_prior = [gate_digests.get(g) for g in NINE_GATES[:-1]]
        if final_ev.get("prior_gate_digests") != expected_prior and "final_gate:PRIOR_GATE_DIGEST_MISMATCH" not in errors:
            errors.append("final_gate:PRIOR_GATE_DIGEST_MISMATCH")
            gate_results["final_gate"]["ok"] = False
    errors = sorted(set(errors))
    for name in NINE_GATES:
        gate_results[name]["errors"] = sorted(set(gate_results[name].get("errors") or []))
        if gate_results[name]["errors"]:
            gate_results[name]["ok"] = False
    receipt = {
        "schema_version": 2,
        "kind": KIND,
        "ok": not errors,
        "status": "PASS" if not errors else "FAIL_CLOSED",
        "subject_digest": subject_digest,
        "gates": gate_results,
        "gate_digests": gate_digests,
        "computed": computed,
        "errors": errors,
        "claim_ceiling": CLAIM_CEILING,
        "host_authenticity_verified": False,
        "independent_principal": False,
        "p0_8_independent_review": "NOT_RUN_IN_PA_CHAIN",
    }
    # ``computed`` carries diagnostic timestamps (assure.consume checked_at);
    # the sealed receipt digest covers only deterministic fields.
    receipt["receipt_digest"] = digest({
        k: v for k, v in receipt.items() if k not in ("receipt_digest", "computed")})
    return receipt


def build_nine_gate_evidence(
    *,
    root: Path,
    subject_digest: str,
    oracle_ref: Path,
    assure_receipt_path: Path,
    parser_log_path: Path,
    oirp_sources_path: Path,
    oirp_ledger_path: Path,
    oirp_store_dir: Path,
    oirp_route_path: Path,
    sbb_registry_path: Path,
    sbb_receipt_paths: dict[str, Path],
    sbb_output_digest: str,
    sbb_decision_id: str,
    fresh_review_path: Path,
    fresh_review: dict[str, Any],
    manifest_path: Path,
) -> dict[str, Any]:
    root = Path(root)
    assure_receipt = _load_json(assure_receipt_path)
    oracle_doc = _load_json(oracle_ref)
    manifest = _load_json(manifest_path)
    base = _verify_chain_inputs(root, manifest)
    comp = base.get("computed", {})
    raw_cases = comp.get("raw_cases") or []
    oracle_exact = sorted(str(k) for k in oracle_doc)
    store_state = intent_ledger_store_v1.verify_ledger_store(oirp_store_dir)
    evidence: dict[str, Any] = {
        "oracle_lock": {
            "oracle_digest": comp.get("oracle_digest"),
            "subject_digest": subject_digest,
            "oracle_exact_ids": oracle_exact,
            "oracle_ref": _rel(root, oracle_ref),
            "oracle_sha256": sha256_file(oracle_ref),
        },
        "exact_case_set": {
            "exact_set": oracle_exact,
            "assure_receipt_digest": assure_receipt.get("receipt_digest"),
            "assure_receipt_ref": _rel(root, assure_receipt_path),
            "assure_receipt_sha256": sha256_file(assure_receipt_path),
            "consumer_verdict": (comp.get("assure_consume") or {}).get("verdict"),
        },
        "subject_digest": {
            "subject_tree_digest": subject_digest,
            "bundle_digest": comp.get("bundle_digest"),
            "compiler_v1_bundle_digest": comp.get("bundle_digest"),
            "oirp": {
                "sources_ref": _rel(root, oirp_sources_path),
                "sources_sha256": sha256_file(oirp_sources_path),
                "ledger_ref": _rel(root, oirp_ledger_path),
                "ledger_sha256": sha256_file(oirp_ledger_path),
                "ledger_digest": (comp.get("oirp") or {}).get("ledger_digest"),
                "store_ref": manifest.get("oirp_store_ref"),
                "store_verify": {
                    "ok": store_state.get("ok"),
                    "count": store_state.get("count"),
                    "head_line_digest": store_state.get("head_line_digest"),
                },
                "store_head_line_digest": (comp.get("oirp") or {}).get("store_head_line_digest"),
                "route_ref": _rel(root, oirp_route_path),
                "route_sha256": sha256_file(oirp_route_path),
                "route": (comp.get("oirp") or {}).get("route"),
            },
        },
        "raw_exit_zero": {
            "cases": raw_cases,
            "all_exit_zero": bool(raw_cases) and all(c.get("exit") == 0 for c in raw_cases),
        },
        "no_skip_or_tamper": {
            "consumer_verdict": (comp.get("assure_consume") or {}).get("verdict"),
            "skip_count": 0,
            "assure_problems": list(assure_receipt.get("problems") or []),
            "failures": list(assure_receipt.get("failures") or []),
        },
        "a1_a2_parser": {
            "log_ref": _rel(root, parser_log_path),
            "log_sha256": sha256_file(parser_log_path),
            "allowed_summaries": list(CANONICAL_PARSER_ALLOWED),
            "parser_ok": (comp.get("parser") or {}).get("ok") is True,
        },
        "fresh_review": {
            "review_verdict": fresh_review.get("verdict"),
            "review_subject_digest": fresh_review.get("subject_digest"),
            "read_only": fresh_review.get("read_only"),
            "fresh_process": fresh_review.get("fresh_process"),
            "reviewer_kind": fresh_review.get("reviewer_kind"),
            "review_scope": fresh_review.get("review_scope"),
            "independent_principal": fresh_review.get("independent_principal"),
            "p0_8_authority": fresh_review.get("p0_8_authority"),
            "signed": fresh_review.get("signed"),
            "review_ref": _rel(root, fresh_review_path),
            "review_sha256": sha256_file(fresh_review_path),
            "manifest_ref": _rel(root, manifest_path),
            "manifest_sha256": sha256_file(manifest_path),
        },
        "claim_ceiling": {
            "claim_ceiling": CLAIM_CEILING,
            "host_authenticity_verified": False,
            "member_ceilings": [CLAIM_CEILING, CLAIM_CEILING, CLAIM_CEILING],
        },
    }
    prior = []
    for name in NINE_GATES[:-1]:
        ok_g = not (base.get("checks") or {}).get(name, {}).get("errors")
        prior.append(digest({
            "gate": name, "subject_digest": subject_digest,
            "evidence": evidence[name], "ok": ok_g,
        }))
    consumed = {
        "assure_receipt_digest": assure_receipt.get("receipt_digest"),
        "assure_receipt_sha256": sha256_file(assure_receipt_path),
        "consume_verdict": (comp.get("assure_consume") or {}).get("verdict"),
        "fresh_review_sha256": sha256_file(fresh_review_path),
        "fresh_review_receipt_digest": fresh_review.get("receipt_digest"),
        "oirp_ledger_digest": (comp.get("oirp") or {}).get("ledger_digest"),
        "oirp_store_head_line_digest": (comp.get("oirp") or {}).get("store_head_line_digest"),
        "oirp_route_sha256": sha256_file(oirp_route_path),
        "sbb_registry_sha256": sha256_file(sbb_registry_path),
        "sbb_decision_output_digest": sbb_output_digest,
        "sbb_consumer_receipt_sha256": {
            c: sha256_file(sbb_receipt_paths[c]) for c in ("PACK03", "PACK04", "FDE_TRC")
        },
    }
    evidence["final_gate"] = {
        "prior_gate_digests": prior,
        "aggregate_digest": digest({
            "subject_digest": subject_digest,
            "prior_gate_digests": prior,
            "consumed_receipt_digests": consumed,
        }),
        "consumed_receipt_digests": consumed,
        "consumer_receipt_required": True,
        "sbb": {
            "registry_ref": _rel(root, sbb_registry_path),
            "registry_sha256": sha256_file(sbb_registry_path),
            "decision_id": sbb_decision_id,
            "output_digest": sbb_output_digest,
            "receipt_refs": {c: _rel(root, sbb_receipt_paths[c]) for c in ("PACK03", "PACK04", "FDE_TRC")},
            "receipt_sha256": {c: sha256_file(sbb_receipt_paths[c]) for c in ("PACK03", "PACK04", "FDE_TRC")},
        },
    }
    return evidence


def _fresh_main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh-review", action="store_true")
    ap.add_argument("--root", required=True)
    ap.add_argument("--subject-digest", required=True)
    ap.add_argument("--expected-scope", default=EXPECTED_SCOPE)
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    try:
        manifest = _load_json(root / "assurance" / "chain-manifest.json")
        out = _verify_chain_inputs(root, manifest, expected_scope=args.expected_scope)
    except Exception as exc:  # noqa: BLE001
        out = {"ok": False, "verdict": "REJECT",
               "errors": [f"FRESH_INPUT_FAILED:{type(exc).__name__}:{exc}"],
               "checks": {}}
    out["subject_digest"] = args.subject_digest
    out["kind"] = FRESH_KIND
    out["reviewer_kind"] = "PA_CHAIN_LOCAL_FRESH_PROCESS"
    out["review_scope"] = "PA_CHAIN_LOCAL"
    out["independent_principal"] = False
    out["p0_8_authority"] = False
    out["signed"] = False
    out["host_authenticity_verified"] = False
    out["claim_ceiling"] = CLAIM_CEILING
    out["fresh_process"] = True
    out["read_only"] = True
    print(json.dumps(out, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    return 0 if out.get("verdict") == "ACCEPT" else 3


if __name__ == "__main__":
    raise SystemExit(_fresh_main())


__all__ = [
    "CLAIM_CEILING", "KIND", "FRESH_KIND", "EXPECTED_SCOPE",
    "CANONICAL_PARSER_ALLOWED", "build_sbb_artifacts",
    "build_nine_gate_evidence", "canonical_json", "digest",
    "resolve_within", "run_fresh_review", "sha256_file",
    "validate_nine_gate_evidence",
]
