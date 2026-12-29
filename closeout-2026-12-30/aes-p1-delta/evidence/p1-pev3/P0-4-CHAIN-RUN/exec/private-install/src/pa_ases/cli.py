"""Command line entry point: python -m pa_ases <command>."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__, cases
from . import (assure_v1, compiler_v1, delivery_v1, fde_v1, oirp_v1,
               sbb_v1)
from .assure import consume, readiness, run_exact_set
from .bundle import import_bundle, validate_bundle
from .bundle_info import summary
from .chain import THIN, run_thin_chain
from .compiler import compile_bundle, revise
from .deliver import (build_dist, install, install_package, rollback,
                      verify_install, verify_install_receipt, verify_package)
from .doctor import run_checks
from .execution import Budget, Executor, read_dag
from .gate import AesGrantGate
from .pte_helpers import Ctx
from .recovery import reconcile
from .tasks import TaskContext, load_registry, registry
from .util import PaAsesError, read_json, write_json


def _print(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def _load_sources(path):
    return read_json(Path(path))


def main(argv=None) -> int:
    exit_code = 0
    ap = argparse.ArgumentParser(prog="pa-ases", description="PA-ASES GPT 首版私人工具")
    ap.add_argument("--version", action="version", version=f"pa-ases {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("compile", help="DISCOVERY + COMPILE 產生四 PACK 與 bundle")
    c.add_argument("--sources", required=True)
    c.add_argument("--out", required=True)

    r = sub.add_parser("revise", help="以 vN 產生 vN+1 候選")
    r.add_argument("--base", required=True)
    r.add_argument("--change", required=True)
    r.add_argument("--out", required=True)

    i = sub.add_parser("import", help="驗證並匯入 bundle")
    i.add_argument("--bundle", required=True)
    i.add_argument("--root", required=True)
    i.add_argument("--approval")
    i.add_argument("--snapshot")
    i.add_argument("--candidate", action="store_true",
                   help="explicit non-formal smoke import; never a formal activation")

    e = sub.add_parser("execute", help="執行原生 DAG 切片")
    e.add_argument("--root", required=True)
    e.add_argument("--sources", required=True)
    e.add_argument("--bundle")
    e.add_argument("--registry", help="專案 TaskRef registry 的 Python 檔案")
    e.add_argument("--max-tasks", type=int, default=12)
    e.add_argument("--max-seconds", type=float, default=3600)
    e.add_argument("--stop-after", type=int)
    e.add_argument("--aes-root", help="strict AES verify-grant root（與 --grant 成對）")
    e.add_argument("--grant", help="strict AES ExecutionGrant JSON（候選）")
    e.add_argument("--gate-timeout", type=float, default=30.0)
    e.add_argument("--approved-state-db", help="trusted approved AES state DB（strict gate 必填）")
    e.add_argument("--approved-aes-root", help="trusted approved AES root（strict gate 必填）")

    s = sub.add_parser("status", help="讀回 checkpoints")
    s.add_argument("--root", required=True)

    bi = sub.add_parser("bundle-info", help="讀回 bundle 摘要")
    bi.add_argument("--bundle", required=True)

    ar = sub.add_parser("assure-readiness", help="切片開工前的 readiness 檢查")
    ar.add_argument("--bundle", required=True)
    ar.add_argument("--oracle", required=True)
    ar.add_argument("--exact", required=True, help="逗號分隔的 required case ID")
    ar.add_argument("--subject", required=True)

    au = sub.add_parser("assure-run", help="在本地執行 thin exact set（TEST_ENV_ONLY）")
    au.add_argument("--root", required=True)
    au.add_argument("--exact", default=",".join(THIN))
    au.add_argument("--scope", default="B3-thin-local")
    au.add_argument("--gate-binding", help="可選：AES grant/lease/attempt 綁定 JSON")

    ac = sub.add_parser("assure-consume", help="消費者獨立重判 receipt")
    ac.add_argument("--receipt", required=True)
    ac.add_argument("--exact", required=True)
    ac.add_argument("--subject", required=True)
    ac.add_argument("--oracle", required=True)
    ac.add_argument("--max-age", type=float, help="拒收超過此秒數的 receipt")
    ac.add_argument("--expect-scope", help="要求 receipt 的 scope 必須等於此值")
    ac.add_argument("--raw-root", default=None)
    ac.add_argument("--expect-grant", default=None)
    ac.add_argument("--expect-lease", default=None)
    ac.add_argument("--expect-attempt", default=None)
    ac.add_argument("--allow-legacy", action="store_true",
                    help="僅供歷史證據：admit a non-run_exact_set generator (verdict still enforced)")

    pa = sub.add_parser("poc0-accept", help="跑 PoC0 P0-01..50 全部案例（本機）")
    pa.add_argument("--root", required=True)
    pa.add_argument("--oracle", required=True)
    pa.add_argument("--product")
    pa.add_argument("--scope", default="B4-poc0-local")

    p = sub.add_parser("poc0", help="PoC0 文件庫")
    p.add_argument("action", choices=["serve", "backup", "restore", "state", "check"])
    p.add_argument("--db", required=True)
    p.add_argument("--out")
    p.add_argument("--backup")
    p.add_argument("--port", type=int, default=8765)

    d = sub.add_parser("deliver", help="私人發行、安裝與回復")
    d.add_argument("action", choices=["build", "install", "rollback", "verify",
                                      "verify-receipt",
                                      "install-package", "verify-package"])
    d.add_argument("--root")
    d.add_argument("--out")
    d.add_argument("--dist")
    d.add_argument("--dest")
    d.add_argument("--source-commit", default="")
    d.add_argument("--release-class", default="candidate",
                   choices=["candidate", "scoped", "full"])
    d.add_argument("--release-gate", default="")
    d.add_argument("--package", default="")
    d.add_argument("--expect-dist-digest", default=None)

    ch = sub.add_parser("chain", help="跑最薄 B3 真鏈")
    ch.add_argument("--root", required=True)
    ch.add_argument("--sources", required=True)

    ca = sub.add_parser("case", help="執行單一 thin case")
    ca.add_argument("--id", required=True)
    ca.add_argument("--workdir", required=True)
    ca.add_argument("--sources")

    ad = sub.add_parser("adapter", help="宿主能力探針")
    ad.add_argument("action", choices=["probe"])
    ad.add_argument("--host", default="codex")
    ad.add_argument("--product")
    ad.add_argument("--out", required=True)

    dr = sub.add_parser("doctor", help="唯讀檢查 handoff 狀態")
    dr.add_argument("--ambp")
    dr.add_argument("--repo")
    dr.add_argument("--private")
    dr.add_argument("--plugin-dist")
    dr.add_argument("--cache")
    dr.add_argument("--out")

    od = sub.add_parser("oirp-discover", help="OIRP DISCOVERY preview（嚴格 role、可 partial）")
    od.add_argument("--sources", required=True)
    od.add_argument("--out", help="輸出 OIRP-ATOMS.jsonl / OIRP-COVERAGE.json 的目錄")

    oc = sub.add_parser("oirp-check", help="OIRP 反向閉合與 admission 檢查")
    oc.add_argument("--sources", required=True)
    oc.add_argument("--out", help="輸出 OIRP-ATOMS.jsonl / OIRP-COVERAGE.json 的目錄")

    rr = sub.add_parser("rca-record", help="記錄 RCA failure evidence 與分診")
    rr.add_argument("--input", required=True, help="RCA failure JSON")
    rr.add_argument("--out", help="寫出 RCA record JSON")

    rh = sub.add_parser("rca-handoff", help="產生最小 RCA fix handoff（不改 oracle）")
    rh.add_argument("--record", required=True, help="先前 rca-record 寫出的 JSON")
    rh.add_argument("--fix", required=True, help="root_cause/fix/rollback/remaining_unknown JSON")
    rh.add_argument("--out", help="寫出 RCA handoff JSON")

    rc = sub.add_parser("reconcile", help="對帳 UNKNOWN 任務並記錄依據")
    rc.add_argument("--root", required=True)
    rc.add_argument("--task", required=True)
    rc.add_argument("--outcome", required=True, choices=["APPLIED", "NOT_APPLIED"])
    rc.add_argument("--evidence", required=True)
    rc.add_argument("--note", default="")

    ov = sub.add_parser("oirp-v1", help="canonical OIRP v1 ingest and digest")
    ov.add_argument("--sources", required=True)
    ov.add_argument("--trusted-evidence", help="host/config trusted pin manifest JSON")
    ov.add_argument("--evidence-root", help="root for raw evidence bytes")
    ov.add_argument("--ledger-store", help="append-only ledger store directory")
    ov.add_argument("--required-locators", help="JSON list of required locators")
    ov.add_argument("--out")

    cv = sub.add_parser("compiler-v1", help="canonical six-payload bundle and compile-path receipt")
    cv.add_argument("--bundle", required=True)
    cv.add_argument("--route", default="CONTRACT_PROJECTION",
                    choices=list(oirp_v1.ROUTE_PATHS))
    cv.add_argument("--compile-path", default="CREATE",
                    choices=list(oirp_v1.COMPILE_PATHS))
    cv.add_argument("--change")
    cv.add_argument("--out")

    sv = sub.add_parser("sbb-v1", help="canonical shared SBB decision validation")
    sv.add_argument("--record", required=True)
    sv.add_argument("--now")

    fv = sub.add_parser("fde-v1", help="canonical bounded RCA or nine-gate receipt")
    fv_group = fv.add_mutually_exclusive_group(required=True)
    fv_group.add_argument("--rca")
    fv_group.add_argument("--gates")
    fv.add_argument("--out")

    dv = sub.add_parser("delivery-v1", help="canonical SHA256SUMS/ZIP install/readback/LKG")
    dv.add_argument("action", choices=["sha256sums", "verify", "install",
                                       "verify-install", "rollback"])
    dv.add_argument("--root")
    dv.add_argument("--sums")
    dv.add_argument("--archive")
    dv.add_argument("--dest")
    dv.add_argument("--expected-version")
    dv.add_argument("--out")

    av = sub.add_parser("assure-v1", help="canonical A1/A2 pytest summary parser")
    av.add_argument("--text-file", required=True)
    av.add_argument("--allowed", action="append", required=True)

    a = ap.parse_args(argv)
    try:
        if a.cmd == "compile":
            _print(compile_bundle(Path(a.sources), Path(a.out))["bundle"])
        elif a.cmd == "revise":
            _print(revise(Path(a.base), read_json(Path(a.change)), Path(a.out)))
        elif a.cmd == "import":
            approval = read_json(Path(a.approval)) if a.approval else None
            snapshot = read_json(Path(a.snapshot)) if a.snapshot else None
            _print(import_bundle(Path(a.bundle), Path(a.root), approval=approval,
                                 snapshot=snapshot,
                                 formal=False if a.candidate else None))
        elif a.cmd == "execute":
            root = Path(a.root)
            strict_gate = None
            if bool(a.aes_root) != bool(a.grant):
                raise PaAsesError("STRICT_GATE_ARGS_REQUIRED",
                                  "--aes-root 與 --grant 必須成對提供")
            if a.aes_root and a.grant:
                strict_gate = AesGrantGate(
                    aes_root=a.aes_root, grant_file=a.grant,
                    state_dir=root / "state", timeout_seconds=a.gate_timeout,
                    approved_state_db=a.approved_state_db,
                    approved_aes_root=a.approved_aes_root)
                strict_gate.verify_startup()
            if not (root / "current.json").is_file():
                # The frozen qualification oracle records exit 1 for "execute
                # before any import" (SRC04:T13).  Keep the observable stable
                # and still fail with a named message instead of a traceback.
                print(json.dumps({"code": "MISSING_MEMBER",
                                  "message_zh": f"尚未匯入 bundle（缺 {root / 'current.json'}）"},
                                 ensure_ascii=False), file=sys.stderr)
                return 1
            current = read_json(root / "current.json")
            if current.get("scope_state") == "HOLD":
                raise PaAsesError("STATE_DENIED", "bundle scope 為 HOLD，不得開始相依施工")
            sources = _load_sources(a.sources)
            dag = read_dag(root / current["dag_ref"])
            tc = TaskContext(root, sources, Path(a.bundle) if a.bundle else None,
                             product_root=Path(__file__).resolve().parents[2])
            task_map = load_registry(Path(a.registry), tc) if a.registry else registry(tc)
            _print(Executor(root / "state", task_map,
                            Budget(a.max_tasks, a.max_seconds),
                            strict_gate=strict_gate).run(
                dag, current["bundle_digest"], stop_after=a.stop_after))
        elif a.cmd == "bundle-info":
            _print(summary(Path(a.bundle)))
        elif a.cmd == "status":
            root = Path(a.root)
            if not (root / "current.json").is_file():
                raise PaAsesError("MISSING_MEMBER",
                                  f"尚未匯入 bundle（缺 {root / 'current.json'}）")
            current = read_json(root / "current.json")
            dag = read_dag(root / current["dag_ref"])
            _print(Executor(root / "state", {}, Budget(0, 0)).status(dag))
        elif a.cmd == "assure-readiness":
            _print(readiness(bundle_dir=Path(a.bundle), oracle_path=Path(a.oracle),
                             exact_ids=[x for x in a.exact.split(",") if x],
                             subject_dir=Path(a.subject),
                             runner_ids=list(cases.RUNNERS)))
        elif a.cmd == "assure-run":
            gate_binding = read_json(Path(a.gate_binding)) if a.gate_binding else None
            receipt = run_local_thin(Path(a.root), [x for x in a.exact.split(",") if x], a.scope,
                                     gate_binding=gate_binding)
            _print(receipt)
            if receipt.get("verdict") != "PASS":
                exit_code = 1
        elif a.cmd == "assure-consume":
            oracle = read_json(Path(a.oracle))
            from .assure import tree_digest
            result = consume(Path(a.receipt), expected_exact=[x for x in a.exact.split(",") if x],
                             expected_subject_digest=tree_digest(Path(a.subject)), oracle=oracle,
                             max_age_seconds=a.max_age, expected_scope=a.expect_scope,
                             allow_legacy=a.allow_legacy,
                             raw_root=Path(a.raw_root) if a.raw_root else None,
                             expected_grant_id=a.expect_grant,
                             expected_lease_id=a.expect_lease,
                             expected_attempt_id=a.expect_attempt)
            _print(result)
            if result.get("verdict") != "ACCEPTED":
                exit_code = 1
        elif a.cmd == "poc0-accept":
            from .poc0_cases import POC0_IDS, RUNNERS as P0
            from .assure import tree_digest as td
            import time as _time
            root = Path(a.root)
            product = Path(a.product) if a.product else Path(__file__).resolve().parents[2]
            oracle = read_json(Path(a.oracle))
            run_dir = root / "runs" / _time.strftime("%Y%m%d-%H%M%S")
            runners = {}
            for cid in POC0_IDS:
                runners[cid] = (lambda cid=cid: P0[cid](Ctx(cid, run_dir, {}, product)))
            _print(run_exact_set(exact_ids=POC0_IDS, runners=runners, oracle=oracle,
                                 subject_dir=product, out_dir=root / "assurance",
                                 raw_dir=root / "assurance" / "raw", scope=a.scope))
        elif a.cmd == "poc0":
            _poc0(a)
        elif a.cmd == "deliver":
            if a.action == "build":
                _print(build_dist(Path(a.root), Path(a.out),
                                  a.source_commit or None))
            elif a.action == "install":
                gate = None
                if a.release_gate:
                    gate = json.loads(Path(a.release_gate).read_text(encoding="utf-8"))
                _print(install(Path(a.dist), Path(a.dest), release_gate=gate,
                               release_class=a.release_class))
            elif a.action == "verify":
                result = verify_install(Path(a.dest))
                _print(result)
                if result.get("ok") is not True:
                    exit_code = 1
            elif a.action == "verify-receipt":
                result = verify_install_receipt(Path(a.dest), a.expect_dist_digest)
                _print(result)
                if result.get("ok") is not True:
                    exit_code = 1
            elif a.action == "install-package":
                if not a.package:
                    raise PaAsesError("MISSING_MEMBER", "install-package 需要 --package")
                _print(install_package(Path(a.package), Path(a.dest),
                                       Path(a.root) if a.root else Path(__file__).resolve().parents[2]))
            elif a.action == "verify-package":
                result = verify_package(Path(a.dest))
                _print(result)
                if result.get("ok") is not True:
                    exit_code = 1
            else:
                _print(rollback(Path(a.dest)))
        elif a.cmd == "chain":
            chain = run_thin_chain(Path(a.root), Path(a.sources))
            _print(chain)
            exit_code = 0 if chain.get("status") == "COMPLETE" else 1
        elif a.cmd == "case":
            sources = read_json(Path(a.sources)) if a.sources else {}
            fn = cases.RUNNERS[a.id]
            _print(fn(Ctx(a.id, Path(a.workdir), sources)))
        elif a.cmd == "adapter":
            from .adapters import write_probe
            product = Path(a.product) if a.product else Path(__file__).resolve().parents[2]
            record = write_probe(product, Path(a.out))
            _print({"host": record["host"], "status": record["status"],
                    "checks": {k: v.get("ok") for k, v in record["checks"].items()}})
        elif a.cmd == "doctor":
            result = run_checks(
                ambp=Path(a.ambp) if a.ambp else None,
                repo=Path(a.repo) if a.repo else None,
                private=Path(a.private) if a.private else None,
                plugin_dist=Path(a.plugin_dist) if a.plugin_dist else None,
                cache=Path(a.cache) if a.cache else None,
            )
            _print(result)
            if a.out:
                try:
                    write_json(Path(a.out), result)
                except OSError as exc:
                    raise PaAsesError(
                        "OUT_WRITE_FAILED",
                        f"無法寫出 --out：{a.out}（{exc}）") from exc
            if result["ok"] is not True:
                exit_code = 1
        elif a.cmd == "oirp-discover":
            from .oirp import oirp_discover, write_oirp
            result = oirp_discover(_load_sources(a.sources))
            if a.out:
                write_oirp(result, Path(a.out))
            _print(result)
        elif a.cmd == "oirp-check":
            from .oirp import oirp_check, write_oirp
            result = oirp_check(_load_sources(a.sources))
            if a.out:
                write_oirp(result, Path(a.out))
            _print(result)
            if result.get("ok") is not True:
                exit_code = 1
        elif a.cmd == "rca-record":
            from .rca import record_failure, write_record
            record = record_failure(read_json(Path(a.input)))
            if a.out:
                write_record(Path(a.out), record)
            _print(record)
        elif a.cmd == "rca-handoff":
            from .rca import minimal_fix_handoff, write_handoff
            record = read_json(Path(a.record))
            fix = read_json(Path(a.fix))
            if not isinstance(fix, dict):
                raise PaAsesError("INVALID_REFERENCE", "fix 必須是 JSON 物件")
            handoff = minimal_fix_handoff(
                record,
                root_cause=fix.get("root_cause"),
                fix_target=fix.get("fix_target"),
                minimal_delta=fix.get("minimal_delta"),
                affected_cases=fix.get("affected_cases"),
                rollback=fix.get("rollback"),
                remaining_unknown=fix.get("remaining_unknown"),
            )
            if a.out:
                write_handoff(Path(a.out), handoff)
            _print(handoff)
            if handoff.get("status") != "VERIFIED":
                exit_code = 1
        elif a.cmd == "reconcile":
            _print(reconcile(Path(a.root) / "state", a.task, a.outcome,
                             a.evidence, a.note))
        elif a.cmd == "oirp-v1":
            te = read_json(Path(a.trusted_evidence)) if a.trusted_evidence else None
            req_locs = (json.loads(Path(a.required_locators).read_text(encoding="utf-8-sig"))
                        if a.required_locators and Path(a.required_locators).is_file()
                        else (json.loads(a.required_locators) if a.required_locators else None))
            result = oirp_v1.ingest_sources(
                _load_sources(a.sources), evidence_root=a.evidence_root,
                trusted_evidence=te, required_locators=req_locs,
                store_dir=a.ledger_store)
            if a.out:
                write_json(Path(a.out), result)
            _print(result)
            if not result.get("ok"):
                exit_code = 1
        elif a.cmd == "compiler-v1":
            change = read_json(Path(a.change)) if a.change else None
            result = compiler_v1.compile_path_receipt(
                Path(a.bundle), route=a.route, compile_path=a.compile_path,
                change=change)
            if a.out:
                write_json(Path(a.out), result)
            _print(result)
        elif a.cmd == "sbb-v1":
            errors = sbb_v1.validate_decision(read_json(Path(a.record)), now=a.now)
            result = {
                "schema_version": 1,
                "kind": "AES_V1_SBB_VALIDATION_RECEIPT",
                "ok": not errors,
                "errors": errors,
                "claim_ceiling": "TEST_ENV_ONLY",
            }
            _print(result)
            if errors:
                exit_code = 1
        elif a.cmd == "fde-v1":
            if a.rca:
                result = fde_v1.validate_rca(read_json(Path(a.rca)))
            else:
                result = fde_v1.nine_gate_receipt(read_json(Path(a.gates)))
            if a.out:
                write_json(Path(a.out), result)
            _print(result)
            if result.get("ok") is not True:
                exit_code = 1
        elif a.cmd == "delivery-v1":
            if a.action == "sha256sums":
                if not a.root:
                    raise PaAsesError("MISSING_MEMBER", "sha256sums 需要 --root")
                text = delivery_v1.build_sha256sums(
                    Path(a.root), Path(a.sums) if a.sums else None)
                result = {
                    "schema_version": 1,
                    "kind": "AES_V1_SHA256SUMS_BUILD_RECEIPT",
                    "ok": True,
                    "files": len([ln for ln in text.splitlines() if ln.strip()]),
                    "sums_path": a.sums,
                    "claim_ceiling": "TEST_ENV_ONLY",
                }
            elif a.action == "verify":
                if not a.sums:
                    raise PaAsesError("MISSING_MEMBER", "verify 需要 --sums")
                result = delivery_v1.verify_sha256sums(Path(a.sums))
            elif a.action == "install":
                if not a.archive or not a.dest:
                    raise PaAsesError("MISSING_MEMBER", "install 需要 --archive 與 --dest")
                result = delivery_v1.install_plugin(
                    Path(a.archive), Path(a.dest),
                    expected_version=a.expected_version)
            elif a.action == "verify-install":
                if not a.dest:
                    raise PaAsesError("MISSING_MEMBER", "verify-install 需要 --dest")
                result = delivery_v1.verify_install(
                    Path(a.dest), expected_version=a.expected_version)
            else:
                if not a.dest:
                    raise PaAsesError("MISSING_MEMBER", "rollback 需要 --dest")
                result = delivery_v1.rollback_install(Path(a.dest))
            if a.out:
                write_json(Path(a.out), result)
            _print(result)
            if result.get("ok") is not True:
                exit_code = 1
        elif a.cmd == "assure-v1":
            text = Path(a.text_file).read_text(encoding="utf-8", errors="replace")
            result = {
                "schema_version": 1,
                "kind": "AES_V1_ASSURE_PARSER_RECEIPT",
                "ok": assure_v1.pytest_summary_allowed(text, a.allowed),
                "allowed": a.allowed,
                "claim_ceiling": "TEST_ENV_ONLY",
            }
            _print(result)
            if not result["ok"]:
                exit_code = 1
        return exit_code
    except PaAsesError as exc:
        print(json.dumps(exc.as_dict(), ensure_ascii=False), file=sys.stderr)
        return 2


def run_local_thin(root: Path, exact: list[str], scope: str, gate_binding: dict | None = None) -> dict:
    oracle_path = root / "assurance" / "oracle.json"
    oracle = read_json(oracle_path)
    runners = {}
    for cid in exact:
        def make(cid=cid):
            return lambda: cases.RUNNERS[cid](Ctx(cid, root / "assurance-runs", {}, root))
        runners[cid] = make()
    return run_exact_set(exact_ids=exact, runners=runners, oracle=oracle,
                         subject_dir=root, out_dir=root / "assurance",
                         raw_dir=root / "assurance" / "raw", scope=scope,
                         gate_binding=gate_binding)


def _poc0(a):
    from .poc0 import maint
    from .poc0.http import serve
    db = Path(a.db)
    if a.action == "serve":
        httpd = serve(db, port=a.port)
        print(f"http://127.0.0.1:{httpd.server_address[1]}/  (Ctrl+C 停止)")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            httpd.server_close()
    elif a.action == "backup":
        _print(maint.backup(db, Path(a.out)))
    elif a.action == "restore":
        _print(maint.restore_to_new(Path(a.backup), db))
    else:
        from .poc0.store import Store
        if a.action == "state":
            _print(Store(db).snapshot_state())
        else:
            result = Store(db).integrity()
            _print(result)
            if result["integrity"] != "ok":
                exit_code = 1


if __name__ == "__main__":
    raise SystemExit(main())
