"""P2 CLI dispatcher (invoked by ``aes p2 <command>``)."""
from __future__ import annotations

import json
import tempfile
import subprocess
import uuid
from pathlib import Path
from typing import Any

from ..r21.common import R21Error, canonical_digest, sha256_file, write_json
from . import cli_catalog as cat
from . import entry_truth as et
from . import baseline as bl
from . import readonly_validator as rv
from . import wave3 as w3
from . import tuned as tuned_mod
from . import u1 as u1_mod
from . import lane as lane_mod
from . import p1_wiring as wiring
from . import item_subject as item_mod
from . import direct_harness as dh
from . import installed as installed_mod
from . import circuit_breaker as cb
from . import repair_harness as harness_mod


def _flag(argv: list[str], name: str) -> bool:
    return name in argv


def _opts(argv: list[str]) -> dict[str, Any]:
    out: dict[str, Any] = {"_pos": [], "_multi": {}}
    i = 0
    while i < len(argv):
        tok = argv[i]
        if tok.startswith("--"):
            key = tok[2:]
            if i + 1 < len(argv) and not argv[i + 1].startswith("--"):
                val = argv[i + 1]
                if key in ("path", "allow-host"):
                    out["_multi"].setdefault(key, []).append(val)
                else:
                    out[key] = val
                i += 2
            else:
                out[key] = True
                i += 1
        else:
            out["_pos"].append(tok)
            i += 1
    return out


def _read_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def _res(path: str | Path, ws: Path) -> Path:
    p = Path(path)
    return p if p.is_absolute() else (ws / p)


def _write_if(out: str | None, payload: Any) -> None:
    if out and not _flag(out.split() if isinstance(out, list) else [], "--out"):
        # Caller already passed boolean for --out is handled elsewhere.
        write_json(out, payload)


def _help(command: str) -> dict[str, Any]:
    if command == "help":
        return {
            "ok": True,
            "kind": "AES_P2_CLI_HELP_INDEX",
            "commands": cat.P2_COMMANDS,
            "error_catalog": cat.ERROR_CATALOG,
            "claim_ceiling": "TEST_ENV_ONLY",
        }
    spec = cat.P2_COMMANDS.get(command)
    if spec is None:
        return cat.error_payload("BAD_ARGUMENTS", f"unknown p2 command: {command}")
    return {
        "ok": True,
        "kind": "AES_P2_CLI_HELP",
        "command": command,
        **spec,
        "error_catalog": {k: cat.ERROR_CATALOG[k] for k in spec["errors"]},
        "claim_ceiling": "TEST_ENV_ONLY",
    }


def _run(command: str, argv: list[str], workspace_root: Path) -> dict[str, Any]:
    opts = _opts(argv)
    multi = opts["_multi"]
    if command == "entry-truth":
        root = Path(opts.get("workspace-root") or workspace_root)
        if _flag(argv, "--write"):
            doc = et.write_entry_truth(root)
            return {"ok": True, "kind": "AES_P2_ENTRY_TRUTH_WRITE", "doc": doc}
        res = et.verify_single_entry_truth(root)
        res["exit_code"] = 0 if res.get("ok") else 3
        return res
    if command == "baseline":
        if not opts.get("input"):
            return cat.error_payload("BAD_ARGUMENTS", "--input is required")
        measurements = _read_json(_res(opts["input"], workspace_root))
        src_receipt = opts.get("source-receipt")
        raw_log = opts.get("raw-log")
        doc = bl.build_convergence_baseline(
            measurements, source=str(opts.get("source") or "unknown"),
            source_receipt_path=_res(src_receipt, workspace_root) if src_receipt else None,
            raw_log_path=_res(raw_log, workspace_root) if raw_log else None,
            root=workspace_root)
        if opts.get("out"):
            write_json(_res(opts["out"], workspace_root), doc)
        return {"ok": True, "kind": "AES_P2_CONVERGENCE_BASELINE_RESULT", "baseline": doc}
    if command == "validate-readonly":
        root = _res(opts.get("root") or "AES", workspace_root).resolve()
        target = str(opts.get("target") or "r23-ambp")
        out_path = opts.get("out")
        if target in ("r23-ambp", "ambp-r23"):
            from ..r23 import ambp_r23
            fn = lambda _out: ambp_r23.validate_package(root)  # noqa: E731
        elif target in ("touch-surface", "touch"):
            from ..r23 import touch_surface as ts
            fn = lambda _out: ts.classify_changes(root, base_ref="HEAD")  # noqa: E731
        else:
            return cat.error_payload("BAD_ARGUMENTS", "unknown --target")
        try:
            res = rv.run_readonly_validator(root, fn, output_path=out_path)
        except rv.ReadonlyViolation as exc:
            return cat.error_payload("PROTECTED_WRITE_REFUSED", str(exc))
        res["exit_code"] = 0 if res.get("ok") else 3
        return res
    if command == "chore-classify":
        kind = str(opts.get("kind") or "")
        paths = list(multi.get("path") or [])
        receipt = w3.classify_chore(
            kind, paths,
            after_closeout=not _flag(argv, "--before-closeout"),
            request_version_bump=_flag(argv, "--request-version-bump"),
            operation=opts.get("operation"),
        )
        receipt["exit_code"] = 0 if receipt.get("ok") else 3
        return receipt
    if command == "claim-verify":
        if not opts.get("doc") or not opts.get("receipts"):
            return cat.error_payload("BAD_ARGUMENTS", "--doc and --receipts are required")
        doc_path = _res(opts["doc"], workspace_root)
        rec_dir = _res(opts["receipts"], workspace_root)
        receipts = {}
        if rec_dir.is_dir():
            for p in rec_dir.glob("*.json"):
                r = _read_json(p)
                if isinstance(r, dict) and r.get("claim_id"):
                    receipts[r["claim_id"]] = r
        elif rec_dir.is_file():
            r = _read_json(rec_dir)
            receipts = {r.get("claim_id"): r} if isinstance(r, dict) else {}
        acc_dir = opts.get("acceptances")
        acceptances = None
        if acc_dir:
            acceptances = _res(acc_dir, workspace_root)
        else:
            default_acc = workspace_root / "AES/evidence/p2/gate-acceptances"
            if default_acc.is_dir():
                acceptances = default_acc
        res = w3.verify_claim_document_strict(
            doc_path.read_text(encoding="utf-8"),
            receipts, subject_digest=opts.get("subject-digest"),
            acceptances=acceptances, root=workspace_root)
        res["exit_code"] = 0 if res.get("ok") else 3
        return res
    if command == "finding-reconcile":
        if not opts.get("lanes") or not opts.get("register"):
            return cat.error_payload("BAD_ARGUMENTS", "--lanes and --register are required")
        lanes_doc = _read_json(_res(opts["lanes"], workspace_root))
        lanes = lanes_doc.get("lanes") if isinstance(lanes_doc, dict) and "lanes" in lanes_doc else lanes_doc
        reg_doc = _read_json(_res(opts["register"], workspace_root))
        rows = reg_doc.get("findings") if isinstance(reg_doc, dict) and "findings" in reg_doc else reg_doc
        declared = int(opts["declared-count"]) if opts.get("declared-count") is not None else None
        res = w3.reconcile_findings_exact(
            lanes, rows, declared_count=declared, root=workspace_root)
        res["exit_code"] = 0 if res.get("gate_pass") else 3
        return res
    if command == "tuned-build":
        required = ("bline", "model", "provider", "harness", "paired-eval", "rollback")
        missing = [k for k in required if not opts.get(k)]
        if missing:
            return cat.error_payload("BAD_ARGUMENTS", "missing: " + ",".join(missing))
        policy_caps = opts.get("policy-caps")
        task_need = opts.get("task-need")
        if isinstance(policy_caps, str):
            policy_caps = json.loads(policy_caps) if policy_caps.strip().startswith("[") else policy_caps.split(",")
        if isinstance(task_need, str):
            task_need = json.loads(task_need) if task_need.strip().startswith("[") else task_need.split(",")
        health_caps = opts.get("health-caps")
        if isinstance(health_caps, str):
            health_caps = json.loads(health_caps) if health_caps.strip().startswith("[") else health_caps.split(",")
        reasoning_task = None
        if opts.get("reasoning-task"):
            reasoning_task = _read_json(_res(opts["reasoning-task"], workspace_root))
        else:
            reasoning_task = {"need": list(task_need or ["read", "structured_output"])}
        from .. import full_scope
        aes_root = Path(opts.get("root") or (workspace_root / "AES")).resolve()
        subject_digest = opts.get("subject-digest") or \
            full_scope._subject_from_root(aes_root)[0]
        pkg = tuned_mod.build_tuned_package(
            bline_closure=_read_json(_res(opts["bline"], workspace_root)),
            model_entry=_read_json(_res(opts["model"], workspace_root)),
            provider=_read_json(_res(opts["provider"], workspace_root)),
            harness=_read_json(_res(opts["harness"], workspace_root)),
            policy_caps=list(policy_caps or ["read", "tool_calls", "structured_output", "reasoning", "text"]),
            task_need=list(task_need or ["read", "structured_output"]),
            health_caps=list(health_caps or ["text", "structured_output", "reasoning", "tool_calls"]),
            paired_eval=_read_json(_res(opts["paired-eval"], workspace_root)),
            rollback=_read_json(_res(opts["rollback"], workspace_root)),
            reasoning_policy=_read_json(_res(opts["reasoning-policy"], workspace_root)) if opts.get("reasoning-policy")
            else {"default": "medium", "permanent_high": False, "tiers": ["low", "medium", "high", "max"]},
            root=workspace_root,
            reasoning_task=reasoning_task,
            subject_digest=str(subject_digest),
        )
        if opts.get("out"):
            write_json(_res(opts["out"], workspace_root), pkg)
        pkg["exit_code"] = 0 if pkg.get("ok") else 3
        return pkg
    if command == "u1-channel":
        ckrs = opts.get("ckrs-root")
        ckrs_path = _res(ckrs, workspace_root) if ckrs else workspace_root / "AES-CKRS"
        res = u1_mod.bridge_channel_decision(ckrs_path)
        res["ok"] = bool(res.get("configured"))
        res["exit_code"] = 0 if res["ok"] else 4
        return res
    if command == "u1-fetch":
        if _flag(argv, "--self-test"):
            class _R:
                status = 200
                headers = {"content-type": "text/plain"}
                def read(self, n=-1): return b"self-test-ok"
                def geturl(self): return "https://example.test/ok"
                def __enter__(self): return self
                def __exit__(self, *a): return False
            fetcher = u1_mod.SafeHttpGetFetcher(
                allowed_hosts=["example.test"], max_bytes=1024, timeout_s=5,
                resolver=lambda h, p: [(2, 1, 6, "", ("93.184.216.34", 443))],
                opener=lambda req, t, ip: _R())
            res = fetcher.fetch("https://example.test/ok", operator_fed=True)
            res["self_test"] = True
            res["ok"] = bool(res.get("ok") and res.get("method") == "GET"
                             and res.get("u1_hit_claimed") is False
                             and res.get("redirect_followed") is False
                             and res.get("credentials_sent") is False)
            res["exit_code"] = 0 if res["ok"] else 3
            return res
        if not opts.get("url") or not multi.get("allow-host"):
            return cat.error_payload("BAD_ARGUMENTS", "--url and --allow-host are required")
        try:
            fetcher = u1_mod.SafeHttpGetFetcher(
                allowed_hosts=list(multi["allow-host"]),
                max_bytes=int(opts.get("max-bytes") or u1_mod.DEFAULT_MAX_BYTES),
                timeout_s=float(opts.get("timeout") or u1_mod.DEFAULT_TIMEOUT_S),
            )
            res = fetcher.fetch(str(opts["url"]))
        except u1_mod.U1FetchError as exc:
            return cat.error_payload("BAD_ARGUMENTS", str(exc))
        res["exit_code"] = 0 if res.get("ok") else 3
        return res
    if command == "lane-slice":
        if not opts.get("input"):
            return cat.error_payload("BAD_ARGUMENTS", "--input is required")
        inp = _read_json(_res(opts["input"], workspace_root))
        res = lane_mod.build_lane_slice_p2(**inp, root=workspace_root)
        if opts.get("out"):
            write_json(_res(opts["out"], workspace_root), res)
        return {"ok": True, "kind": "AES_P2_LANE_SLICE_RESULT", "slice": res}
    if command == "lane-measure":
        if not opts.get("observations"):
            return cat.error_payload("BAD_ARGUMENTS", "--observations is required")
        obs = _read_json(_res(opts["observations"], workspace_root))
        baseline = opts.get("baseline")
        res = lane_mod.measure_cached_reread(
            obs,
            baseline_measurement=_res(baseline, workspace_root) if baseline else None,
            root=workspace_root)
        if opts.get("out"):
            write_json(_res(opts["out"], workspace_root), res)
        res["exit_code"] = 0 if (res.get("ok") and res.get("meets_reduction_target")) else 3
        return res
    if command == "p1-gate":
        return _p1_gate(opts, argv, workspace_root)
    if command == "item-subject":
        root = Path(opts.get("root") or workspace_root / "AES")
        doc = item_mod.build_item_subject_dag(root)
        if opts.get("out"):
            write_json(_res(opts["out"], workspace_root), doc)
        return {"ok": True, "kind": "AES_P2_ITEM_SUBJECT_RESULT",
                "dag_digest": doc["dag_digest"], "item_count": len(doc["items"])}
    if command == "breaker-inspect":
        if not opts.get("work-order-dir"):
            return cat.error_payload("BAD_ARGUMENTS", "--work-order-dir is required")
        res = cb.inspect_state(_res(opts["work-order-dir"], workspace_root))
        if res.get("ok") is False:
            res["reason_code"] = res.get("code")
        res["exit_code"] = 0 if res.get("ok") else 3
        return res
    if command == "breaker-record":
        required = ("work-order-dir", "round-id", "findings")
        missing = [k for k in required if not opts.get(k)]
        if missing:
            return cat.error_payload(
                "BAD_ARGUMENTS", "missing: " + ",".join(missing)
            )
        doc = _read_json(_res(opts["findings"], workspace_root))
        if isinstance(doc, dict) and "blocking_findings" in doc:
            findings = doc.get("blocking_findings") or []
            blocking_total = doc.get(
                "blocking_total", opts.get("blocking-total")
            )
            repair_kind_before = doc.get(
                "repair_kind_before", opts.get("repair-kind-before")
            )
            probe_batch_result = doc.get(
                "probe_batch_result", opts.get("probe-batch-result")
            )
        else:
            findings = doc
            blocking_total = opts.get("blocking-total")
            repair_kind_before = opts.get("repair-kind-before")
            probe_batch_result = opts.get("probe-batch-result")
        if blocking_total is not None:
            try:
                blocking_total = int(blocking_total)
            except (TypeError, ValueError):
                return cat.error_payload(
                    "BAD_ARGUMENTS", "--blocking-total must be an integer"
                )
        res = cb.record_review_round(
            _res(opts["work-order-dir"], workspace_root),
            round_id=str(opts["round-id"]),
            blocking_findings=findings if isinstance(findings, list) else [],
            work_order_id=opts.get("work-order-id"),
            ticket_id=opts.get("ticket-id"),
            blocking_total=blocking_total,
            repair_kind_before=repair_kind_before,
            probe_batch_result=probe_batch_result,
        )
        res["exit_code"] = 0 if res.get("ok") else 3
        return res
    if command == "breaker-admit":
        required = ("work-order-dir", "blocking-id", "finding", "strategy-class")
        missing = [k for k in required if not opts.get(k)]
        if missing:
            return cat.error_payload(
                "BAD_ARGUMENTS", "missing: " + ",".join(missing)
            )
        finding = _read_json(_res(opts["finding"], workspace_root))
        deputy_ruling = None
        if opts.get("deputy-ruling"):
            deputy_ruling = _read_json(
                _res(opts["deputy-ruling"], workspace_root)
            )
        harness_result = harness_mod.run_harness_repair(
            _res(opts["work-order-dir"], workspace_root),
            blocking_id=str(opts["blocking-id"]),
            finding=finding,
            strategy_class=str(opts["strategy-class"]),
            action=None,
            deputy_ruling=deputy_ruling,
            action_id=opts.get("action-id"),
        )
        res = dict(harness_result.get("admission") or {})
        res["ok"] = harness_result.get("admission_allowed") is True
        res["admission_allowed"] = harness_result.get("admission_allowed")
        res["action_executed"] = harness_result.get("action_executed")
        res["harness_result"] = harness_result
        res["exit_code"] = 0 if res["ok"] else 3
        return res
    if command == "breaker-unlock":
        required = (
            "work-order-dir",
            "deputy-ruling",
            "mechanism-change",
            "review-pass",
            "probe-batch-plan",
        )
        missing = [k for k in required if not opts.get(k)]
        if missing:
            return cat.error_payload(
                "BAD_ARGUMENTS", "missing: " + ",".join(missing)
            )
        res = cb.half_open_unlock(
            _res(opts["work-order-dir"], workspace_root),
            deputy_ruling=_read_json(
                _res(opts["deputy-ruling"], workspace_root)
            ),
            mechanism_change=_read_json(
                _res(opts["mechanism-change"], workspace_root)
            ),
            review_pass=_read_json(_res(opts["review-pass"], workspace_root)),
            probe_batch_plan=_read_json(
                _res(opts["probe-batch-plan"], workspace_root)
            ),
        )
        if res.get("ok") is False:
            res["reason_code"] = res.get("code")
        res["exit_code"] = 0 if res.get("ok") else 3
        return res
    if command == "examples":
        top = []
        try:
            from ..cli import build_parser
            p = build_parser()
            for action in p._actions:
                if hasattr(action, "choices") and isinstance(action.choices, dict):
                    top = sorted(action.choices)
                    break
        except Exception:
            top = []
        if str(opts.get("format") or "md") == "json":
            return {"ok": True, "kind": "AES_P2_CLI_EXAMPLES",
                    "top_level_commands": top, "commands": cat.P2_COMMANDS,
                    "error_catalog": cat.ERROR_CATALOG, "claim_ceiling": "TEST_ENV_ONLY"}
        return {"ok": True, "kind": "AES_P2_CLI_EXAMPLES_MD",
                "markdown": cat.render_markdown(top), "claim_ceiling": "TEST_ENV_ONLY"}
    return cat.error_payload("BAD_ARGUMENTS", f"unknown p2 command: {command}")


def _p1_gate(opts: dict[str, Any], argv: list[str], workspace_root: Path) -> dict[str, Any]:
    aes_root = Path(opts.get("root") or workspace_root / "AES").resolve()
    from .. import full_scope
    subject, file_count = full_scope._subject_from_root(aes_root)
    oracle = canonical_digest({"oracle": "p2-cli-selfcheck"})
    scope = canonical_digest({"scope": "p1-wiring"})
    policy = canonical_digest({"policy": "p1-wiring"})
    checks: dict[str, Any] = {}
    errors: list[str] = []
    with tempfile.TemporaryDirectory(prefix="aes_p2_p1gate_") as td:
        tdp = Path(td)
        # Small throwaway repo for the two-stage/invalidation wiring check.
        mini = tdp / "mini"
        (mini / "src").mkdir(parents=True)
        (mini / "tests").mkdir()
        (mini / "docs").mkdir()
        (mini / "src" / "a.py").write_text("VALUE = 1\n", encoding="utf-8")
        (mini / "tests" / "test_a.py").write_text("import src.a\n", encoding="utf-8")
        (mini / "docs" / "n.md").write_text("doc\n", encoding="utf-8")
        git_env = dict(**__import__("os").environ)
        subprocess.run(["git", "-c", f"safe.directory={mini.resolve()}", "-C", str(mini),
                        "init", "-q"], check=True, env=git_env)
        subprocess.run(["git", "-c", f"safe.directory={mini.resolve()}", "-C", str(mini),
                        "config", "user.email", "p2@example.invalid"], check=True, env=git_env)
        subprocess.run(["git", "-c", f"safe.directory={mini.resolve()}", "-C", str(mini),
                        "config", "user.name", "p2"], check=True, env=git_env)
        subprocess.run(["git", "-c", f"safe.directory={mini.resolve()}", "-C", str(mini),
                        "add", "-A"], check=True, env=git_env)
        subprocess.run(["git", "-c", f"safe.directory={mini.resolve()}", "-C", str(mini),
                        "commit", "-q", "-m", "base"], check=True, env=git_env)
        mini_head = subprocess.run(
            ["git", "-c", f"safe.directory={mini.resolve()}", "-C", str(mini),
             "rev-parse", "HEAD"], capture_output=True, text=True, check=True,
            env=git_env).stdout.strip()
        from ..r23 import trust_anchors as ta
        anchor_dir = tdp / "anchors"
        anchor_dir.mkdir()
        ta.write_pinned_json("touch-surface-baseline.json", {
            "schema_version": 1,
            "kind": "AES_PEV3_TOUCH_SURFACE_TRUSTED_BASELINE",
            "baseline_ref": mini_head, "baseline_commit": mini_head,
            "baseline_tree_digest": "",
            "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        }, anchor_dir=anchor_dir)
        # Wave 1: cache reuse + stale subject rejection + invalidation closure + two-stage gate.
        calls = {"n": 0}
        def runner():
            calls["n"] += 1
            return {"kind": "AES_P2_SELFTEST_RECEIPT", "verdict": "PASS",
                    "subject_digest": subject, "oracle_digest": oracle,
                    "scope_digest": scope}
        first = wiring.receipt_cache_get_or_run(
            Path(td) / "cache", check_id="p1-wire-cache",
            subject_digest=subject, oracle_digest=oracle,
            scope_digest=scope, policy_digest=policy, runner=runner)
        second = wiring.receipt_cache_get_or_run(
            Path(td) / "cache", check_id="p1-wire-cache",
            subject_digest=subject, oracle_digest=oracle,
            scope_digest=scope, policy_digest=policy, runner=runner)
        stale = wiring.receipt_cache_get_or_run(
            Path(td) / "cache", check_id="p1-wire-cache",
            subject_digest=subject, oracle_digest=oracle,
            scope_digest=scope, policy_digest=policy, runner=runner,
            stale_subject_digest="0" * 64)
        closure = wiring.invalidation_closure(mini, ["src/a.py"])
        old_anchors = ta.ANCHORS_DIR
        ta.ANCHORS_DIR = anchor_dir
        try:
            ts_gate = wiring.two_stage_gate(
                mini, base_ref="HEAD", subject_digest=subject,
                oracle_digest=oracle, scope_digest=scope,
                light_runner=lambda _p: {"ok": True})
        finally:
            ta.ANCHORS_DIR = old_anchors
        wave1_ok = bool(
            first.get("ok") and second.get("cache_hit") is True
            and stale.get("stale_subject_rejected") is True
            and closure.get("closure_digest") and ts_gate.get("ok"))
        checks["wave1"] = {
            "ok": wave1_ok, "cache_runs": calls["n"],
            "cache_hit_second": second.get("cache_hit"),
            "stale_subject_rejected": stale.get("stale_subject_rejected"),
            "invalidation_closure_digest": closure.get("closure_digest"),
            "two_stage_mode": ts_gate.get("mode"),
        }
        if not wave1_ok:
            errors.append("P1_WAVE1_WIRING_FAILED")
        # Wave 2: closed schema + fuzz + floor/family breaker.
        schema = {
            "type": "object", "additionalProperties": False,
            "required": ["id", "severity"],
            "properties": {"id": {"type": "string"}, "severity": {"type": "string"}},
        }
        closed = wiring.closed_schema_gate(schema, {"id": "F1", "severity": "ADVISORY"})
        closed_neg = wiring.closed_schema_gate(schema, {"id": "F1", "severity": "ADVISORY", "extra": 1})
        family_dir = Path(td) / "work-order-cb-selftest"
        wf = wiring.wave2_review_gate([{
            "id": "ADV-1", "class": "style", "severity": "ERROR",
            "validity": "VERIFIED", "evidence_ref": "evidence/style.txt",
            "invariant_id": "INV-P2", "rule_id": "RULE-P2",
            "downgrade_to": "ADVISORY", "reason_code": "WORDING_ONLY",
            "reviewer": "reviewer-p2",
        }], work_order_dir=family_dir, work_order_id="P2-SELFTEST",
            round_id="P2-ROUND-1", fuzz_cases=12)
        blocked = {
            "id": "SEC-P2", "class": "security", "severity": "ERROR",
            "validity": "VERIFIED", "evidence_ref": "evidence/sec.txt",
            "blocking_id": "B-P2", "invariant_id": "INV-P2-BREAKER",
            "rule_id": "RULE-P2-BREAKER", "control_point": "p2-cli-selftest",
            "failure_mode": "FAIL_OPEN", "mechanism_root_cause_named": False,
        }
        for idx in range(1, 4):
            wf_blocked = wiring.wave2_review_gate(
                [blocked], work_order_dir=family_dir,
                work_order_id="P2-SELFTEST", round_id=f"P2-B-{idx}",
                repair_kind_before="INSTANCE" if idx > 1 else "INITIAL",
                fuzz_cases=2)
        trip_check = cb.admit_repair(
            family_dir, blocking_id="B-P2", finding=blocked,
            strategy_class="INSTANCE", action_id="p2-selftest-admit")
        wave2_ok = bool(
            closed.get("ok") and not closed_neg.get("ok") and wf.get("ok")
            and wf_blocked.get("ok") is False
            and trip_check.get("allowed") is False
            and trip_check.get("code") == "CIRCUIT_BREAKER_TRIPPED")
        checks["wave2"] = {
            "ok": wave2_ok, "closed_schema_positive": closed.get("ok"),
            "closed_schema_negative_rejected": not closed_neg.get("ok"),
            "fuzz_failed_cases": (wf.get("fuzz") or {}).get("failed_cases"),
            "advisory_preserved": len(wf.get("evaluations") or []) == 1
            and (wf.get("evaluations") or [{}])[0].get("disposition") == "ADVISORY",
            "breaker_tripped_after_3_blocking_rounds": trip_check.get("allowed") is False,
            "breaker_reasons": trip_check.get("reasons"),
        }
        if not wave2_ok:
            errors.append("P1_WAVE2_WIRING_FAILED")
        # Budget: pre-action reserve + charge + idempotency.
        budget_ok = False
        budget_detail: dict[str, Any] = {}
        try:
            with wiring.BudgetGate(aes_root, ":memory:") as bg:
                r1 = bg.begin(mission_id="M-P2-GATE", unit="tool_calls",
                              amount=1, charge_id="p2-budget-1", now=1.0)
                r2 = bg.begin(mission_id="M-P2-GATE", unit="tool_calls",
                              amount=1, charge_id="p2-budget-1", now=1.5)
                ch = bg.finish("p2-budget-1", 1, now=2.0)
                ch2 = bg.finish("p2-budget-1", 1, now=2.5)
                budget_ok = bool(r1.get("allowed") and r1.get("state") == "RESERVED"
                                 and r2.get("idempotent") is True
                                 and ch.get("state") == "CHARGED"
                                 and ch2.get("idempotent") is True)
                budget_detail = {"reserve_state": r1.get("state"),
                                 "reserve_idempotent": r2.get("idempotent"),
                                 "charge_state": ch.get("state"),
                                 "charge_idempotent": ch2.get("idempotent")}
        except Exception as exc:  # noqa: BLE001
            budget_detail = {"error": f"{type(exc).__name__}:{exc}"}
        checks["budget"] = {"ok": budget_ok, **budget_detail}
        if not budget_ok:
            errors.append("P1_BUDGET_WIRING_FAILED")
        # AE-P1-03: protected verifier context + raw per-item recomputation.
        item_ok = False
        item_detail: dict[str, Any] = {}
        try:
            (mini / "core").mkdir(exist_ok=True)
            ctx_doc = item_mod.build_verifier_context_doc()
            ctx_p = mini / item_mod.VERIFIER_CONTEXT_REL
            ctx_p.write_text(
                json.dumps(ctx_doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8", newline="\n")
            pin_p = mini / item_mod.VERIFIER_PIN_REL
            pin_doc = json.loads(pin_p.read_text(encoding="utf-8-sig")) if pin_p.is_file() else {}
            pin_doc.update({
                "schema_version": 1, "kind": "AES_P2_DELIVERY_PIN",
                "verifier_context_sha256": sha256_file(ctx_p),
            })
            pin_p.write_text(json.dumps(pin_doc, indent=2, sort_keys=True) + "\n",
                             encoding="utf-8", newline="\n")
            rec = item_mod.make_verifier_item_receipt("src/a.py", root=mini)
            good = item_mod.verify_item_verifier_receipt(rec, root=mini)
            forged = dict(rec)
            forged["verifier_principal"] = forged.get("author_principal")
            forged.pop("receipt_digest", None)
            forged["receipt_digest"] = canonical_digest(forged)
            forged_res = item_mod.verify_item_verifier_receipt(forged, root=mini)
            (mini / "src/a.py").write_text("VALUE = 999\n", encoding="utf-8")
            stale = item_mod.verify_item_verifier_receipt(rec, root=mini)
            real_ctx = item_mod.load_verifier_context(aes_root)
            item_ok = bool(
                good.get("ok") is True
                and forged_res.get("ok") is False
                and stale.get("ok") is False
                and real_ctx.get("ok") is True
            )
            item_detail = {
                "positive_ok": good.get("ok"),
                "forged_same_principal_rejected": not forged_res.get("ok"),
                "stale_after_change_rejected": not stale.get("ok"),
                "real_context_ok": real_ctx.get("ok"),
                "real_context_errors": real_ctx.get("errors"),
                "recomputed_item_subject_digest": good.get("recomputed_item_subject_digest"),
            }
        except Exception as exc:  # noqa: BLE001
            item_detail = {"error": f"{type(exc).__name__}:{exc}"}
        checks["item_subject_verifier"] = {"ok": item_ok, **item_detail}
        if not item_ok:
            errors.append("P1_ITEM_SUBJECT_VERIFIER_FAILED")
        three_site = installed_mod.three_site_version_disposition(workspace_root, aes_root)
        checks["three_site_disposition"] = {
            "ok": three_site.get("parity_claimed") is False,
            "parity_claimed": three_site.get("parity_claimed"),
            "drift_count": len(three_site.get("drift") or []),
        }
        checks["review_harness_pin"] = {
            "ok": dh.PINNED_HARNESS["model"] == "deepseek-v4.1-flash"
            and dh.PINNED_HARNESS["read_only"] is True,
            "label": dh.PINNED_HARNESS["label"],
        }
    return {
        "schema_version": 1,
        "kind": "AES_P2_P1_WIRING_GATE_RESULT",
        "ok": not errors,
        "errors": errors,
        "subject_digest": subject,
        "file_count": file_count,
        "checks": checks,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
        "exit_code": 0 if not errors else 3,
    }


def run_p2_command(command: str, argv: list[str], *, workspace_root: str | Path) -> dict[str, Any]:
    ws = Path(workspace_root).resolve()
    if command == "help" or _flag(argv, "--help") or _flag(argv, "-h"):
        return _help(command)
    try:
        return _run(command, argv, ws)
    except R21Error as exc:
        return cat.error_payload("VERIFICATION_FAILED", f"{exc.code}: {exc.message}")
    except Exception as exc:  # noqa: BLE001
        return cat.error_payload("INTERNAL_FAILURE", f"{type(exc).__name__}:{exc}")


__all__ = ["run_p2_command"]
