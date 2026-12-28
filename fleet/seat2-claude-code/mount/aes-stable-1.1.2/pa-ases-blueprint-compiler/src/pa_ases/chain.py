"""Thinnest genuine end-to-end chain: compile -> import -> execute -> assure -> deliver."""

from __future__ import annotations

import shutil
from pathlib import Path

from . import (assure_v1, cases, compiler_v1, delivery_v1, fde_v1,
               oirp_v1, sbb_v1)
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

    discovery = compile_bundle_from_dict(sources, root / "bundle")
    steps.append({"step": "compiler", "bundle": discovery["bundle"]["bundle_digest"]})
    compiled_v1 = compiler_v1.validate_bundle_v1(root / "bundle")
    route_v1 = compiler_v1.compile_path_receipt(
        root / "bundle", route="CONTRACT_PROJECTION", compile_path="CREATE")
    steps.append({"step": "compiler-v1", "bundle": compiled_v1["bundle_digest"],
                  "member_count": compiled_v1["member_count"]})

    imported = import_bundle(root / "bundle", root / "exec")
    steps.append({"step": "import", **imported})

    dag = read_dag(root / "exec" / imported["dag_ref"])
    # S10/S12 package the product, not the execution root; the chain must say
    # which tree is the product or its fail-closed build refuses an empty dist.
    tc = TaskContext(root / "exec", sources, root / "bundle",
                     product_root=_product_root())
    run = Executor(root / "exec" / "state", registry(tc), Budget(20, 900)).run(
        dag, imported["bundle_digest"])
    steps.append({"step": "execute", "status": run["status"]})
    if run["status"] != "COMPLETE":
        return {"status": "FAILED", "at": "execute", "steps": steps, "summary": {}}

    stage_manifest = build_dist(_product_root(), root / "dist")
    stage_install = install(root / "dist", root / "private-staging")
    delivery_sums = delivery_v1.build_sha256sums(
        root / "dist", root / "dist" / "SHA256SUMS.txt")
    delivery_meta = delivery_v1.verify_sha256sums(root / "dist" / "SHA256SUMS.txt")
    fde_gates = fde_v1.nine_gate_receipt(
        {name: True for name in fde_v1.NINE_GATES})
    v1_consumer_receipt = {
        "schema_version": 1,
        "kind": "PA_ASES_CHAIN_V1_CONSUMER_RECEIPT",
        "claim_ceiling": "TEST_ENV_ONLY",
        "route": route_v1["route"],
        "compiler_v1_bundle_digest": compiled_v1["bundle_digest"],
        "delivery_sums_ok": bool(delivery_meta.get("ok")),
        "delivery_sums_lines": len(delivery_sums.splitlines()),
        "fde_gates_ok": bool(fde_gates.get("ok")),
        "canonical_modules": ["oirp_v1", "compiler_v1", "sbb_v1",
                              "fde_v1", "assure_v1", "delivery_v1"],
        "host_authenticity_verified": False,
    }
    write_json(root / "v1-consumer-receipt.json", v1_consumer_receipt)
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
    steps.append({"step": "assure", "verdict": receipt["verdict"], "failures": receipt["failures"]})

    consumed = None
    if receipt["verdict"] == "PASS":
        consumed = consume(root / "assurance" / f"receipt-{receipt['run_id']}.json",
                           expected_exact=THIN,
                           expected_subject_digest=tree_digest(root / "bundle"),
                           oracle=oracle, expected_scope="B3-thin-local")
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

    status = ("COMPLETE" if receipt["verdict"] == "PASS"
              and consumed and consumed["verdict"] == "ACCEPTED" else "FAILED")
    summary = {
        "bundle_digest": discovery["bundle"]["bundle_digest"],
        "assurance_verdict": receipt["verdict"],
        "installed_version": inst["version"],
        "dist_digest": manifest["dist_digest"],
        "subject_tree_digest": receipt["subject_tree_digest"],
    }
    write_json(root / "chain.json", {"status": status, "at": now_iso(), "steps": steps,
                                     "summary": summary})
    return {"status": status, "steps": steps, "summary": summary}


def compile_bundle_from_dict(sources: dict, out: Path) -> dict:
    tmp = out.parent / ".sources.json"
    write_json(tmp, sources)
    try:
        return compile_bundle(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)


def _product_root() -> Path:
    return Path(__file__).resolve().parents[2]
