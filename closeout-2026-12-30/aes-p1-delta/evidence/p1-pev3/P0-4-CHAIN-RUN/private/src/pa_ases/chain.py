"""Thinnest genuine end-to-end chain: compile -> import -> execute -> assure -> deliver."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import (assure_v1, cases, compiler_v1, delivery_v1, fde_v1,
               intent_ledger_store_v1, oirp_v1, sbb_v1, chain_gates)
from .assure import consume, run_exact_set, tree_digest
from .bundle import import_bundle
from .compiler import compile_bundle
from .deliver import build_dist, install
from .execution import Budget, Executor, read_dag
from .pte_helpers import Ctx
from .tasks import TaskContext, registry
from .util import PaAsesError, now_iso, read_json, sha256_bytes, write_json

THIN = ["SRC06:T-E2E", "SRC06:T-NEG", "SRC06:T-RAW",
        "SRC04:P0-01", "SRC04:P0-04", "SRC04:P0-24",
        "SRC04:P0-31", "SRC04:P0-32", "SRC04:P0-48"]


def run_thin_chain(root: Path, sources: dict | Path) -> dict:
    root = Path(root)
    if isinstance(sources, (str, Path)):
        sources = read_json(Path(sources))
    if root.exists():
        # ``chain --root <dir>`` used to delete whatever it named, before even
        # validating the sources.  Only an empty directory or a previous
        # chain output may be replaced.
        if any(root.iterdir()) and not (root / "chain.json").is_file():
            raise PaAsesError("ROOT_NOT_A_CHAIN_ROOT",
                              f"--root 非空且不是先前的 chain 輸出，拒絕覆寫：{root}")
        if len(root.resolve().parts) <= 1:
            raise PaAsesError("TARGET_IS_DRIVE", f"--root 不得是磁碟根：{root}")
        shutil.rmtree(root)
    root.mkdir(parents=True)
    steps = []
    call_trace: list[dict] = []

    def trace(module: str, function: str, output: object) -> None:
        call_trace.append({
            "module": module,
            "function": function,
            "output_digest": hashlib.sha256(
                json.dumps(output, ensure_ascii=False, sort_keys=True,
                           separators=(",", ":")).encode("utf-8")
            ).hexdigest(),
        })

    discovery = compile_bundle_from_dict(sources, root / "bundle")
    trace("pa_ases.compiler", "compile_bundle", discovery)
    steps.append({"step": "compiler", "bundle": discovery["bundle"]["bundle_digest"]})
    compiled_v1 = compiler_v1.validate_bundle_v1(root / "bundle")
    trace("pa_ases.compiler_v1", "validate_bundle_v1", compiled_v1)
    route_v1 = compiler_v1.compile_path_receipt(
        root / "bundle", route="CONTRACT_PROJECTION", compile_path="CREATE")
    trace("pa_ases.compiler_v1", "compile_path_receipt", route_v1)
    oirp_route = oirp_v1.route_request("CONTRACT_PROJECTION", "CREATE")
    trace("pa_ases.oirp_v1", "route_request", oirp_route)
    steps.append({"step": "compiler-v1", "bundle": compiled_v1["bundle_digest"],
                  "member_count": compiled_v1["member_count"]})

    imported = import_bundle(root / "bundle", root / "exec")
    trace("pa_ases.bundle", "import_bundle", imported)
    steps.append({"step": "import", **imported})

    dag = read_dag(root / "exec" / imported["dag_ref"])
    # S10/S12 package the product, not the execution root; the chain must say
    # which tree is the product or its fail-closed build refuses an empty dist.
    tc = TaskContext(root / "exec", sources, root / "bundle",
                     product_root=_product_root())
    run = Executor(root / "exec" / "state", registry(tc), Budget(20, 900)).run(
        dag, imported["bundle_digest"])
    trace("pa_ases.execution", "Executor.run", run)
    steps.append({"step": "execute", "status": run["status"]})
    if run["status"] != "COMPLETE":
        return {"status": "FAILED", "at": "execute", "steps": steps, "summary": {}}

    stage_manifest = build_dist(_product_root(), root / "dist")
    trace("pa_ases.deliver", "build_dist", stage_manifest)
    stage_install = install(root / "dist", root / "private-staging")
    trace("pa_ases.deliver", "install", stage_install)
    delivery_sums = delivery_v1.build_sha256sums(
        root / "dist", root / "dist" / "SHA256SUMS.txt")
    trace("pa_ases.delivery_v1", "build_sha256sums",
          {"lines": len(delivery_sums.splitlines())})
    delivery_meta = delivery_v1.verify_sha256sums(root / "dist" / "SHA256SUMS.txt")
    trace("pa_ases.delivery_v1", "verify_sha256sums", delivery_meta)
    steps.append({"step": "deliver-stage", "version": stage_install["version"],
                  "readback": all(r["ok"] for r in stage_install["readback"]),
                  "v1_route": route_v1["route"]})

    def t_e2e() -> dict:
        from .assure import tree_digest
        from .bundle import validate_bundle
        bundle = validate_bundle(root / "bundle")
        current = read_json(root / "exec" / "current.json")
        state_files = sorted((root / "exec" / "state").glob("task-*.json"))
        applied = [read_json(p).get("status") for p in state_files]
        receipt = read_json(root / "private-staging" / "install-receipt.json")
        ok = (current["bundle_digest"] == bundle["bundle_digest"] and bool(state_files)
              and all(s == "APPLIED" for s in applied)
              and receipt["dist_digest"] == stage_manifest["dist_digest"]
              and all(r["ok"] for r in receipt["readback"]))
        return {"ok": ok, "bundle_digest": bundle["bundle_digest"],
                "tasks_applied": len(applied), "installed_version": receipt["version"],
                "stage_readback": all(r["ok"] for r in receipt["readback"]),
                "subject_tree_digest": tree_digest(root / "bundle")}

    runners = {
        "SRC04:P0-01": lambda: cases.p0_01(Ctx("SRC04:P0-01", root / "assure-runs")),
        "SRC04:P0-04": lambda: cases.p0_04(Ctx("SRC04:P0-04", root / "assure-runs")),
        "SRC04:P0-24": lambda: cases.p0_24(Ctx("SRC04:P0-24", root / "assure-runs")),
        "SRC04:P0-31": lambda: cases.p0_31(Ctx("SRC04:P0-31", root / "assure-runs")),
        "SRC04:P0-32": lambda: cases.p0_32(Ctx("SRC04:P0-32", root / "assure-runs")),
        "SRC04:P0-48": lambda: cases.p0_48(Ctx("SRC04:P0-48", root / "assure-runs")),
        "SRC06:T-NEG": lambda: cases.t_neg(Ctx("SRC06:T-NEG", root / "assure-runs")),
        "SRC06:T-RAW": lambda: cases.t_raw(Ctx("SRC06:T-RAW", root / "assure-runs")),
    }
    runners["SRC06:T-E2E"] = t_e2e
    oracle = {}
    for cid in THIN:
        oracle[cid] = {
            "SRC06:T-E2E": "同版真運行、受保護 verifier、同題修補與繁中交付均讀回",
            "SRC06:T-NEG": "注入已知錯誤 candidate，先 RED；修補同 scope 再 GREEN；oracle 不變",
            "SRC06:T-RAW": "raw fail/exit ≠ 0，即使外層 summary PASS 也拒",
            "SRC04:P0-01": "保存內容、檔名及可追溯 ID",
            "SRC04:P0-04": "與原文件 bytes/核准正規化一致",
            "SRC04:P0-24": "文件仍存在",
            "SRC04:P0-31": "真 browser 可操作",
            "SRC04:P0-32": "使用者看到成功/明確錯誤",
            "SRC04:P0-48": "原 checkpoint、餘額、無重做已完成",
        }[cid]
    write_json(root / "assurance" / "oracle.json", oracle)
    receipt = run_exact_set(exact_ids=THIN, runners=runners, oracle=oracle,
                            subject_dir=root / "bundle", out_dir=root / "assurance",
                            raw_dir=root / "assurance" / "raw", scope="B3-thin-local")
    trace("pa_ases.assure", "run_exact_set",
          {"verdict": receipt.get("verdict"),
           "receipt_digest": receipt.get("receipt_digest")})
    steps.append({"step": "assure", "verdict": receipt["verdict"], "failures": receipt["failures"]})

    consumed = None
    consume_path = None
    if receipt["verdict"] == "PASS":
        consumed = consume(root / "assurance" / f"receipt-{receipt['run_id']}.json",
                           expected_exact=THIN,
                           expected_subject_digest=tree_digest(root / "bundle"),
                           oracle=oracle, expected_scope="B3-thin-local")
        trace("pa_ases.assure", "consume", consumed)
        consume_path = root / "assurance" / "consumer-receipt.json"
        write_json(consume_path, consumed)
        steps.append({"step": "assure-consume", "verdict": consumed["verdict"],
                      "problems": consumed["problems"]})
    if receipt["verdict"] == "PASS" and consumed and consumed["verdict"] == "ACCEPTED":
        if (root / "private").exists():
            shutil.rmtree(root / "private")
        (root / "private-staging").rename(root / "private")
        steps.append({"step": "deliver-promote", "dest": "private",
                      "version": stage_install["version"]})
    manifest = stage_manifest
    inst = stage_install

    # Real A1/A2 parser receipt: execute a tiny test in a fresh process and
    # validate the actual pytest summary with the canonical parser.
    parser_dir = root / "assurance" / "parser-probe"
    parser_dir.mkdir(parents=True, exist_ok=True)
    parser_test = parser_dir / "test_probe.py"
    parser_test.write_text(
        "def test_probe_passes():\n    assert 1 == 1\n", encoding="utf-8")
    parser_log = parser_dir / "pytest.log"
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    probe = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
         "-o", "addopts=", str(parser_test)],
        cwd=str(parser_dir), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=120,
    )
    parser_log.write_text(probe.stdout + probe.stderr, encoding="utf-8")

    # OIRP persisted ledger/store + route receipt (real PA artifacts).
    oirp_dir = root / "assurance" / "oirp"
    oirp_dir.mkdir(parents=True, exist_ok=True)
    oirp_sources_path = oirp_dir / "sources.json"
    write_json(oirp_sources_path, sources)
    oirp_store_dir = root / "assurance" / "oirp-store"
    oirp_ledger = oirp_v1.ingest_sources(sources, store_dir=oirp_store_dir)
    trace("pa_ases.oirp_v1", "ingest_sources",
          {"ok": oirp_ledger.get("ok"),
           "ledger_digest": oirp_ledger.get("ledger_digest"),
           "persistence": oirp_ledger.get("persistence")})
    oirp_ledger_path = oirp_dir / "ledger.json"
    write_json(oirp_ledger_path, oirp_ledger)
    oirp_store_state = intent_ledger_store_v1.verify_ledger_store(oirp_store_dir)
    trace("pa_ases.intent_ledger_store_v1", "verify_ledger_store", oirp_store_state)
    if oirp_ledger.get("ok") is not True or \
            (oirp_ledger.get("persistence") or {}).get("ok") is not True or \
            oirp_store_state.get("ok") is not True:
        return {"status": "FAILED", "at": "oirp", "steps": steps, "summary": {}}
    oirp_route = oirp_v1.route_request("CONTRACT_PROJECTION", "CREATE")
    trace("pa_ases.oirp_v1", "route_request", oirp_route)
    oirp_route_path = oirp_dir / "route.json"
    write_json(oirp_route_path, oirp_route)
    parser_text = parser_log.read_text(encoding="utf-8", errors="replace")
    parser_ok = assure_v1.pytest_summary_allowed(parser_text, ["1 passed"])
    trace("pa_ases.assure_v1", "pytest_summary_allowed", {"ok": parser_ok})

    oracle_path = root / "assurance" / "oracle.json"
    oracle_digest = hashlib.sha256(
        json.dumps(oracle, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    subject_digest = tree_digest(root / "bundle")
    sbb_now = datetime.now(timezone.utc)
    sbb = chain_gates.build_sbb_artifacts(root, subject_digest, now=sbb_now)
    sbb_registry_errors = sbb_v1.validate_registry(
        sbb["registry"], now=sbb_now.strftime("%Y-%m-%dT%H:%M:%SZ"), root=root)
    sbb_dual_errors = sbb_v1.verify_dual_consumption(
        sbb["decision"], list(sbb["receipt_docs"].values()),
        now=sbb_now.strftime("%Y-%m-%dT%H:%M:%SZ"), root=root)
    trace("pa_ases.sbb_v1", "validate_registry", {"errors": sbb_registry_errors})
    trace("pa_ases.sbb_v1", "verify_dual_consumption", {"errors": sbb_dual_errors})
    if sbb_registry_errors or sbb_dual_errors:
        return {"status": "FAILED", "at": "sbb", "steps": steps, "summary": {}}

    manifest_path = root / "assurance" / "chain-manifest.json"
    chain_manifest = {
        "schema_version": 1,
        "kind": "AES_PA_CHAIN_INPUT_MANIFEST",
        "subject_digest": subject_digest,
        "bundle_ref": "bundle",
        "oracle_ref": "assurance/oracle.json",
        "assure_receipt_ref": f"assurance/receipt-{receipt['run_id']}.json",
        "parser_log_ref": parser_log.relative_to(root).as_posix(),
        "oirp_sources_ref": oirp_sources_path.relative_to(root).as_posix(),
        "oirp_ledger_ref": oirp_ledger_path.relative_to(root).as_posix(),
        "oirp_store_ref": oirp_store_dir.relative_to(root).as_posix(),
        "oirp_route_ref": oirp_route_path.relative_to(root).as_posix(),
        "sbb": {
            "registry_ref": sbb["registry_path"].relative_to(root).as_posix(),
            "decision_id": sbb["decision"]["decision_id"],
            "output_digest": sbb["decision"]["output_digest"],
            "receipt_refs": {
                c: p.relative_to(root).as_posix() for c, p in sbb["receipts"].items()
            },
        },
    }
    write_json(manifest_path, chain_manifest)
    fresh_review = chain_gates.run_fresh_review(root, subject_digest, expected_scope="B3-thin-local")
    fresh_review_path = root / "assurance" / "fresh-review.json"
    write_json(fresh_review_path, fresh_review)
    trace("pa_ases.chain_gates", "run_fresh_review",
          {"verdict": fresh_review.get("verdict"),
           "reviewer_kind": fresh_review.get("reviewer_kind"),
           "independent_principal": fresh_review.get("independent_principal"),
           "receipt_digest": fresh_review.get("receipt_digest")})

    gate_evidence = chain_gates.build_nine_gate_evidence(
        root=root,
        subject_digest=subject_digest,
        oracle_ref=oracle_path,
        assure_receipt_path=root / "assurance" / f"receipt-{receipt['run_id']}.json",
        parser_log_path=parser_log,
        oirp_sources_path=oirp_sources_path,
        oirp_ledger_path=oirp_ledger_path,
        oirp_store_dir=oirp_store_dir,
        oirp_route_path=oirp_route_path,
        sbb_registry_path=sbb["registry_path"],
        sbb_receipt_paths=sbb["receipts"],
        sbb_output_digest=sbb["decision"]["output_digest"],
        sbb_decision_id=sbb["decision"]["decision_id"],
        fresh_review_path=fresh_review_path,
        fresh_review=fresh_review,
        manifest_path=manifest_path,
    )
    gate_evidence_path = root / "assurance" / "nine-gate-evidence.json"
    write_json(gate_evidence_path, gate_evidence)
    fde_gates = chain_gates.validate_nine_gate_evidence(
        gate_evidence, subject_digest=subject_digest, root=root)
    fde_gate_path = root / "assurance" / "nine-gate-receipt.json"
    write_json(fde_gate_path, fde_gates)
    trace("pa_ases.chain_gates", "validate_nine_gate_evidence",
          {"ok": fde_gates.get("ok"),
           "receipt_digest": fde_gates.get("receipt_digest")})
    trace("pa_ases.fde_v1", "GATES", {"count": len(fde_v1.NINE_GATES)})

    install_path = root / "private-staging" / "install-receipt.json"
    if not install_path.is_file():
        install_path = root / "private" / "install-receipt.json"
    v1_consumer_receipt = {
        "schema_version": 1,
        "kind": "PA_ASES_CHAIN_V1_CONSUMER_RECEIPT",
        "claim_ceiling": "TEST_ENV_ONLY",
        "route": route_v1["route"],
        "compiler_v1_bundle_digest": compiled_v1["bundle_digest"],
        "subject_digest": subject_digest,
        "oracle_digest": oracle_digest,
        "delivery_sums_ok": bool(delivery_meta.get("ok")),
        "delivery_sums_lines": len(delivery_sums.splitlines()),
        "fde_gates_ok": bool(fde_gates.get("ok")),
        "fde_gate_receipt_ref": fde_gate_path.relative_to(root).as_posix(),
        "fde_gate_receipt_sha256": hashlib.sha256(fde_gate_path.read_bytes()).hexdigest(),
        "fde_gate_receipt_digest": fde_gates.get("receipt_digest"),
        "fde_gate_evidence_ref": gate_evidence_path.relative_to(root).as_posix(),
        "fde_gate_evidence_sha256": hashlib.sha256(gate_evidence_path.read_bytes()).hexdigest(),
        "fresh_review_ref": fresh_review_path.relative_to(root).as_posix(),
        "fresh_review_sha256": hashlib.sha256(fresh_review_path.read_bytes()).hexdigest(),
        "oirp_ledger_ref": oirp_ledger_path.relative_to(root).as_posix(),
        "oirp_ledger_sha256": hashlib.sha256(oirp_ledger_path.read_bytes()).hexdigest(),
        "sbb_registry_ref": sbb["registry_path"].relative_to(root).as_posix(),
        "sbb_registry_sha256": hashlib.sha256(sbb["registry_path"].read_bytes()).hexdigest(),
        "assure_receipt_ref": (
            root / "assurance" / f"receipt-{receipt['run_id']}.json"
        ).relative_to(root).as_posix(),
        "assure_receipt_digest": receipt.get("receipt_digest"),
        "assure_receipt_sha256": hashlib.sha256(
            (root / "assurance" / f"receipt-{receipt['run_id']}.json").read_bytes()
        ).hexdigest(),
        "consume_ref": consume_path.relative_to(root).as_posix() if consumed else None,
        "consume_sha256": (
            hashlib.sha256(consume_path.read_bytes()).hexdigest() if consumed else None
        ),
        "install_receipt_ref": install_path.relative_to(root).as_posix(),
        "install_receipt_sha256": hashlib.sha256(install_path.read_bytes()).hexdigest(),
        "canonical_modules": sorted({row["module"] for row in call_trace}),
        "module_trace": call_trace,
        "module_trace_digest": hashlib.sha256(
            json.dumps(call_trace, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":")).encode("utf-8")
        ).hexdigest(),
        "host_authenticity_verified": False,
        "independent_review": {
            "required_for_closure": True,
            "authority": "AES P0-8 independent signed review gate",
            "status_in_pa_chain": "NOT_RUN_IN_PA_CHAIN",
            "local_fresh_review": "PA_CHAIN_LOCAL",
        },
    }
    v1_consumer_receipt["receipt_digest"] = hashlib.sha256(
        json.dumps({k: v for k, v in v1_consumer_receipt.items()
                    if k != "receipt_digest"},
                   ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    write_json(root / "v1-consumer-receipt.json", v1_consumer_receipt)
    consumer_check = verify_v1_consumer_receipt(root / "v1-consumer-receipt.json", root)

    status = ("COMPLETE" if receipt["verdict"] == "PASS"
              and consumed and consumed["verdict"] == "ACCEPTED"
              and fde_gates.get("ok") is True
              and consumer_check.get("ok") is True else "FAILED")
    summary = {
        "bundle_digest": discovery["bundle"]["bundle_digest"],
        "assurance_verdict": receipt["verdict"],
        "installed_version": inst["version"],
        "dist_digest": manifest["dist_digest"],
        "subject_tree_digest": receipt["subject_tree_digest"],
        "fde_gates_ok": bool(fde_gates.get("ok")),
        "consumer_receipt_ok": bool(consumer_check.get("ok")),
        "canonical_modules": v1_consumer_receipt["canonical_modules"],
        "independent_review": v1_consumer_receipt["independent_review"],
        "fresh_review_verdict": fresh_review.get("verdict"),
    }
    write_json(root / "chain.json", {"status": status, "at": now_iso(), "steps": steps,
                                     "summary": summary})
    return {"status": status, "steps": steps, "summary": summary}


def verify_v1_consumer_receipt(receipt: dict | str | Path, root: str | Path,
                               *, expected_exact: list[str] | None = None) -> dict:
    """Independently verify the v1 consumer receipt and all referenced raw evidence."""
    root = Path(root)
    if isinstance(receipt, (str, Path)):
        rp = Path(receipt)
        try:
            receipt = json.loads(rp.read_text(encoding="utf-8"))
        except Exception:
            return {"ok": False, "errors": ["CONSUMER_RECEIPT_UNREADABLE"]}
    if not isinstance(receipt, dict) or receipt.get("kind") != (
            "PA_ASES_CHAIN_V1_CONSUMER_RECEIPT"):
        return {"ok": False, "errors": ["CONSUMER_RECEIPT_KIND_INVALID"]}
    errors: list[str] = []
    body = {k: v for k, v in receipt.items() if k != "receipt_digest"}
    digest = hashlib.sha256(
        json.dumps(body, ensure_ascii=False, sort_keys=True,
                   separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    if receipt.get("receipt_digest") != digest:
        errors.append("CONSUMER_RECEIPT_DIGEST_MISMATCH")
    receipt_sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    # Required references must exist and match their pinned hashes.
    refs = (
        ("assure_receipt_ref", "assure_receipt_sha256"),
        ("consume_ref", "consume_sha256"),
        ("fde_gate_receipt_ref", "fde_gate_receipt_sha256"),
        ("fde_gate_evidence_ref", "fde_gate_evidence_sha256"),
        ("fresh_review_ref", "fresh_review_sha256"),
        ("oirp_ledger_ref", "oirp_ledger_sha256"),
        ("sbb_registry_ref", "sbb_registry_sha256"),
        ("install_receipt_ref", "install_receipt_sha256"),
    )
    files: dict[str, Path] = {}
    for ref_key, sha_key in refs:
        rel = receipt.get(ref_key)
        if not isinstance(rel, str) or not rel:
            errors.append(f"CONSUMER_REF_MISSING:{ref_key}")
            continue
        p = root / rel
        if not p.is_file():
            errors.append(f"CONSUMER_REF_FILE_MISSING:{ref_key}")
            continue
        files[ref_key] = p
        if sha_key in receipt:
            if not receipt.get(sha_key):
                errors.append(f"CONSUMER_REF_SHA_MISSING:{sha_key}")
            elif receipt_sha(p) != receipt.get(sha_key):
                errors.append(f"CONSUMER_REF_SHA_MISMATCH:{ref_key}")
    assure = None
    if "assure_receipt_ref" in files:
        try:
            assure = json.loads(files["assure_receipt_ref"].read_text(encoding="utf-8"))
        except Exception:
            errors.append("ASSURE_RECEIPT_UNREADABLE")
        if isinstance(assure, dict):
            if assure.get("verdict") != "PASS":
                errors.append("ASSURE_NOT_PASS")
            if expected_exact is not None and sorted(assure.get("exact_set") or []) \
                    != sorted(expected_exact):
                errors.append("ASSURE_EXACT_SET_MISMATCH")
            if assure.get("receipt_digest") != receipt.get("assure_receipt_digest"):
                errors.append("ASSURE_DIGEST_MISMATCH")
            if assure.get("subject_tree_digest") != receipt.get("subject_digest"):
                errors.append("ASSURE_SUBJECT_MISMATCH")
    if "consume_ref" in files:
        try:
            consume_doc = json.loads(files["consume_ref"].read_text(encoding="utf-8"))
        except Exception:
            errors.append("CONSUME_RECEIPT_UNREADABLE")
        else:
            if consume_doc.get("verdict") != "ACCEPTED" or consume_doc.get("problems"):
                errors.append("CONSUME_NOT_ACCEPTED")
    # Revalidate typed gate evidence, then the gate receipt itself.
    gate_evidence = None
    if "fde_gate_evidence_ref" in files:
        try:
            gate_evidence = json.loads(
                files["fde_gate_evidence_ref"].read_text(encoding="utf-8"))
        except Exception:
            errors.append("GATE_EVIDENCE_UNREADABLE")
        if isinstance(gate_evidence, dict):
            reval = chain_gates.validate_nine_gate_evidence(
                gate_evidence, subject_digest=receipt.get("subject_digest", ""),
                root=root)
            if reval.get("ok") is not True:
                errors.append("GATE_EVIDENCE_INVALID")
            if reval.get("receipt_digest") != receipt.get("fde_gate_receipt_digest"):
                errors.append("GATE_RECEIPT_DIGEST_MISMATCH")
    if receipt.get("fde_gates_ok") is not True:
        errors.append("FDE_GATES_NOT_OK")
    if "fde_gate_receipt_ref" in files:
        try:
            fg = json.loads(files["fde_gate_receipt_ref"].read_text(encoding="utf-8"))
        except Exception:
            errors.append("FDE_GATE_RECEIPT_UNREADABLE")
        else:
            if (fg.get("kind") != chain_gates.KIND or fg.get("ok") is not True
                    or fg.get("status") != "PASS"
                    or fg.get("receipt_digest") != receipt.get("fde_gate_receipt_digest")):
                errors.append("FDE_GATE_RECEIPT_INVALID")
    if "fresh_review_ref" in files:
        try:
            fr = json.loads(files["fresh_review_ref"].read_text(encoding="utf-8"))
        except Exception:
            errors.append("FRESH_REVIEW_UNREADABLE")
        else:
            if (fr.get("kind") != chain_gates.FRESH_KIND
                    or fr.get("verdict") != "ACCEPT"
                    or fr.get("review_scope") != "PA_CHAIN_LOCAL"
                    or fr.get("independent_principal") is not False
                    or fr.get("p0_8_authority") is not False
                    or fr.get("signed") is not False):
                errors.append("FRESH_REVIEW_RECEIPT_INVALID")
    if receipt.get("independent_review", {}).get("status_in_pa_chain") != "NOT_RUN_IN_PA_CHAIN":
        errors.append("INDEPENDENT_REVIEW_OVERCLAIM")
    # Recompute canonical_modules from the sealed call trace.
    trace = receipt.get("module_trace")
    if not isinstance(trace, list) or not trace:
        errors.append("MODULE_TRACE_MISSING")
    else:
        trace_digest = hashlib.sha256(
            json.dumps(trace, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        if trace_digest != receipt.get("module_trace_digest"):
            errors.append("MODULE_TRACE_DIGEST_MISMATCH")
        modules = sorted({str(x.get("module")) for x in trace if isinstance(x, dict)})
        if modules != receipt.get("canonical_modules"):
            errors.append("CANONICAL_MODULES_MISMATCH")
    if "install_receipt_ref" in files:
        try:
            inst = json.loads(files["install_receipt_ref"].read_text(encoding="utf-8"))
            readback = inst.get("readback")
            if inst.get("kind") != "PAASES_INSTALL_RECEIPT" \
                    or not isinstance(readback, list) \
                    or not readback or any(x.get("ok") is not True for x in readback):
                errors.append("INSTALL_READBACK_INVALID")
        except Exception:
            errors.append("INSTALL_RECEIPT_UNREADABLE")
    if receipt.get("claim_ceiling") != "TEST_ENV_ONLY":
        errors.append("CLAIM_CEILING_INVALID")
    if receipt.get("host_authenticity_verified") is not False:
        errors.append("HOST_ATTESTATION_OVERCLAIM")
    return {"ok": not errors, "errors": sorted(set(errors)),
            "claim_ceiling": "TEST_ENV_ONLY"}


def compile_bundle_from_dict(sources: dict, out: Path) -> dict:
    tmp = out.parent / ".sources.json"
    write_json(tmp, sources)
    try:
        return compile_bundle(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)


def _product_root() -> Path:
    return Path(__file__).resolve().parents[2]
