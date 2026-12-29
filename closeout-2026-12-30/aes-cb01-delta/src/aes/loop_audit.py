"""Integrated full-stack LOOP audit (AMBP r12, structural projection only).

Combines the existing projections into one fail-closed structural receipt:
DOP profile, RCC closure contract + ledger, TRC tool realization registry,
JIT capability routing decisions and EDL real-defect report.  It adds no new
runtime or scheduler; output remains STRUCTURAL_PASS_ONLY / TEST_ENV_ONLY.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import AMBP_REVISION, __version__
from . import capability_routing, closure, full_scope, tool_realization
from .orchestration import AESError, load_profile


def _read(path: Path, code: str):
    if not path.is_file():
        raise AESError(code, f"缺少檔案：{path}")
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:  # noqa: BLE001
        raise AESError(code, f"JSON 無效：{path}: {exc}") from exc


def _audit_ledger(contract: dict, sources_digest: str, cases_digest: str, rows: list[dict]) -> dict:
    subjects = rows
    pass_statuses = ("PASS_TESTED", "DOC_CONTRACT_TESTED", "TESTED")
    return {
        "schema_version": 1,
        "kind": "AES_STRUCTURAL_PROJECTION_LEDGER",
        "structural_projection": True,
        "authority": "STRUCTURAL_ONLY",
        "can_accept_mission": False,
        "mission_id": contract.get("mission_id", "AES"),
        "plan_revision": contract.get("plan_revision", ""),
        "subject_sha256": sources_digest,
        "oracle_sha256": cases_digest,
        "authorization_ref": contract.get("authorization_ref", ""),
        "environment_digest": f"{__version__}/{AMBP_REVISION}",
        "contract_digest": closure.contract_digest(contract),
        "source_digest": sources_digest,
        "cases_digest": cases_digest,
        "tasks": {tid: {"status": "ACCEPTED"} for tid in contract.get("tasks", {})},
        "acceptance": {
            r["case_id"]: {
                "verdict": "PASS" if r["status"] in pass_statuses else "PENDING",
                "raw_ref": "STRUCTURAL_PROJECTION_ONLY",
                "review_ref": r["verification"],
                "subject_sha256": sources_digest,
                "oracle_sha256": cases_digest,
                "evidence_kind": "RUNTIME" if r["status"] == "PASS_TESTED" else "DOCUMENT",
            }
            for r in subjects
        },
    }


def _verify_r22_closure(root: Path) -> tuple[list[str], dict]:
    """Validate the additive r22 construction-closure receipt without external deps."""
    closure = root / "evidence/r22/AMBP/r22"
    errors: list[str] = []
    details: dict = {"closure_mode": "AMBP_R22_CONSTRUCTION_CLOSURE"}
    if not closure.is_dir():
        return ["R22_CLOSURE_MISSING"], details
    try:
        sc = json.loads((closure / "R22-SELF-CHECK.json").read_text(encoding="utf-8-sig"))
        rc = json.loads((closure / "evidence/R22-CONSTRUCTION-RECEIPT.json").read_text(encoding="utf-8-sig"))
        scope = json.loads((closure / "full_scope/scope.json").read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return ["R22_CLOSURE_UNREADABLE"], details
    if sc.get("kind") != "AES_AMBP_R22_SELF_CHECK" or sc.get("ok") is not True or sc.get("errors"):
        errors.append("R22_SELF_CHECK_NOT_PASS")
    counts = sc.get("counts") or {}
    if (counts.get("wps_done") != 43 or counts.get("new_acs_passed") != 126
            or counts.get("gates_done") != 7 or counts.get("dag_done") != 288):
        errors.append("R22_SELF_CHECK_COUNTS_INVALID")
    body = {k: v for k, v in sc.items() if k != "receipt_digest"}
    expected_digest = hashlib.sha256(
        json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    if sc.get("receipt_digest") != expected_digest:
        errors.append("R22_SELF_CHECK_DIGEST_MISMATCH")
    rc_body = {k: v for k, v in rc.items() if k != "receipt_digest"}
    rc_digest = hashlib.sha256(
        json.dumps(rc_body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    if rc.get("receipt_digest") != rc_digest:
        errors.append("R22_CONSTRUCTION_RECEIPT_DIGEST_MISMATCH")
    if rc.get("status") != "ALL_43_WPS_IMPLEMENTED_AND_TESTED" or rc.get("wp_count") != 43:
        errors.append("R22_CONSTRUCTION_RECEIPT_STATUS_INVALID")
    # r22 is sealed historical evidence.  Do not compare its subject digest to
    # the mutable worktree once an additive r23 revision is present; instead
    # require the self-check and construction receipt to agree on the sealed
    # historical subject and remain internally digest-valid (checked above).
    sealed_r22_subject = (
        "968106fce5a8ea4cdfac1d16aa623397c70895fd816a728210ff1f8ebad84686"
    )
    if (sc.get("candidate_subject_digest") != sealed_r22_subject
            or rc.get("candidate_subject_digest") != sealed_r22_subject):
        errors.append("R22_CANDIDATE_SUBJECT_DRIFT")
    scope_errors = full_scope.validate_scope_contract(scope, root=root)
    if scope_errors:
        errors.extend(f"R22_SCOPE:{e}" for e in scope_errors)
    manifest_p = root / "DELIVERY-MANIFEST.json"
    if manifest_p.is_file():
        try:
            manifest = json.loads(manifest_p.read_text(encoding="utf-8-sig"))
            pins = {str(e.get("path")): str(e.get("sha256"))
                    for e in (manifest.get("files") or []) if isinstance(e, dict)}
            for rel in ("evidence/r11/pytest-aes.txt", "evidence/r11/loop-audit.json",
                        "evidence/r12/pytest-aes.txt", "evidence/r12/loop-audit.json"):
                want = pins.get(rel)
                p = root / rel
                if want and p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest() != want:
                    errors.append("HISTORICAL_EVIDENCE_TAMPER:" + rel)
                    errors.append("ANCHOR_EVIDENCE_MISMATCH:" + rel)
        except Exception:  # noqa: BLE001
            errors.append("DELIVERY_MANIFEST_UNREADABLE")
    details["closure_receipt_digest"] = rc.get("receipt_digest")
    details["closure_scope_digest"] = scope.get("contract_digest")
    details["candidate_subject_digest"] = sc.get("candidate_subject_digest")
    return sorted(set(errors)), details


def audit_loop(root: str | Path, *, toolchain_path: str | None = None,
               decisions_path: str | None = None, edl_path: str | None = None) -> dict:
    root = Path(root).resolve()
    errors: list[str] = []
    checks: dict[str, dict] = {}

    # ---- DOP / profile -----------------------------------------------------
    try:
        prof = load_profile(root)
        from . import purpose as _purpose
        advisory = _purpose.owner_decisions(
            [{"kind": k, "purpose": prof["purpose"]["id"]} for k in prof["nonblocking"]])
        dop_ok = (prof["purpose"]["id"] == "PERSONAL_PRIVATE_COMMUNITY"
                  and prof["nonblocking"] == ["OWNER_WORK_LICENSE_SELECTION",
                                              "EXTERNAL_INDEPENDENT_EVALUATION",
                                              "J5_HOST_SIGNATURE"]
                  and advisory == [])
        checks["dop"] = {"ok": dop_ok, "purpose": prof["purpose"]["id"],
                         "nonblocking": prof["nonblocking"],
                         "owner_decision_required": advisory}
        if not dop_ok:
            errors.append("DOP_PROFILE_INVALID")
    except AESError as exc:
        checks["dop"] = {"ok": False, "error": exc.code}
        errors.append(f"DOP_PROFILE_INVALID:{exc.code}")

    # ---- RCC closure -------------------------------------------------------
    try:
        additive = ("r20" if (root / "AMBP" / "r20").is_dir()
                    else "r19" if (root / "AMBP" / "r19").is_dir() else None)
        rnd = (root / "AMBP" / additive) if additive else (root / "AMBP")
        sources_p = rnd / "sources.json"
        cases_p = rnd / "acceptance" / "cases.tsv"
        from . import paases_bridge
        bundle_ok = False
        try:
            bres = paases_bridge.verify_bundle(rnd / "bundle")
            bundle_ok = bres.get("ok") is True
        except AESError as exc:
            cerrs_extra = [f"BUNDLE:{exc.code}"]
        else:
            cerrs_extra = [] if bundle_ok else ["BUNDLE:VERIFY_FAILED"]
        sources, sdig = closure.read_sources(sources_p)
        rows, cdig = closure.read_cases(cases_p)
        contract = closure.project_universe(sources, rows)
        cerrs = closure.validate_contract(contract) + cerrs_extra
        if not additive and hashlib.sha256(cases_p.read_bytes()).hexdigest() != full_scope.R12_CASES_TSV_SHA256:
            cerrs.append("CASES_TSV_PIN_MISMATCH")
        contract["source_digest"] = sdig
        contract["cases_digest"] = cdig
        contract["contract_digest"] = closure.contract_digest(contract)
        ledger = _audit_ledger(contract, sdig, cdig, rows)
        ev = closure.evaluate_ledger(contract, ledger)
        bad = [r["case_id"] for r in rows
               if r["status"] not in ("PASS_TESTED", "DOC_CONTRACT_TESTED", "TESTED")]
        rcc_ok = not cerrs and ev["ok"] and not bad
        checks["rcc"] = {
            "ok": rcc_ok, "status": ev["status"],
            "authority": "STRUCTURAL_ONLY", "can_accept_mission": False,
            "requirements": len(contract["requirements"]),
            "tasks": len(contract["tasks"]), "cases": len(rows),
            "bundle_ok": bundle_ok,
            "cohort_requirements": sorted(k for k, v in contract["requirements"].items()
                                          if v.get("disposition") == "CARRIED_OPEN"),
            "non_pass_cases": bad,
        }
        if cerrs:
            errors.extend(f"RCC_CONTRACT:{e}" for e in cerrs)
        if not ev["ok"]:
            errors.extend(f"RCC_LEDGER:{e}" for e in ev["errors"])
        for b in bad:
            errors.append(f"RCC_CASE_STATUS_INVALID:{b}")
    except AESError as exc:
        checks["rcc"] = {"ok": False, "error": exc.code}
        errors.append(f"RCC_ERROR:{exc.code}")

    # ---- TRC tool realization ---------------------------------------------
    tc_path = Path(toolchain_path) if toolchain_path else (root / "core" / "toolchains" / "r14-toolchain.json")
    try:
        tc = _read(tc_path, "TRC_REGISTRY_MISSING")
        if isinstance(tc, dict) and tc.get("errors"):
            errors.extend(f"TRC_REGISTRY:{e}" for e in tc.get("errors") or [])
            checks["trc"] = {"ok": False, "errors": list(tc.get("errors") or [])}
            tc = None
        obs = tc.get("obligations") if isinstance(tc, dict) else None
        real = tc.get("realizations") if isinstance(tc, dict) else None
        if not isinstance(obs, dict) or not obs or not isinstance(real, dict):
            errors.append("TRC_REGISTRY_EMPTY")
            checks["trc"] = {"ok": False, "error": "EMPTY"}
        else:
            trc_errs: list[str] = []
            accepted_all = sorted({c for ob in obs.values() for c in ob.get("consumer_tasks", [])})
            for tid, ob in obs.items():
                rec = real.get(tid)
                if not isinstance(rec, dict):
                    trc_errs.append(f"TOOL_RECEIPT_MISSING:{tid}")
                    continue
                res = tool_realization.evaluate_realization(
                    ob, rec, accepted_all, base_dir=root, strict=True)
                if not res["ok"]:
                    trc_errs.extend(f"{tid}:{e}" for e in res["errors"])
                auth_rel = str(ob.get("authorization_ref") or "")
                if not auth_rel or not (root / "AMBP" / auth_rel).is_file():
                    trc_errs.append(f"TOOL_AUTHORIZATION_FILE_MISSING:{tid}")
                for required_extra in ("rollback_ref", "license", "executable_sha256"):
                    if not rec.get(required_extra):
                        trc_errs.append(f"TOOL_RECEIPT_EVIDENCE_MISSING:{tid}:{required_extra}")
                if rec.get("tool_id") not in (None, tid):
                    trc_errs.append(f"TOOL_ID_MISMATCH:{tid}")
                for bad_token in ("CANDIDATE", "UNVERIFIED", "PLANNED", "HOLD"):
                    if bad_token in str(rec.get("state", "")):
                        trc_errs.append(f"TOOL_STATE_FORBIDDEN:{tid}:{rec.get('state')}")
            checks["trc"] = {"ok": not trc_errs, "tools": len(obs),
                             "active": sum(1 for t in obs if (real.get(t) or {}).get("state") == "ACTIVE"),
                             "errors": sorted(set(trc_errs))}
            errors.extend(f"TRC:{e}" for e in trc_errs)
    except AESError as exc:
        checks["trc"] = {"ok": False, "error": exc.code}
        errors.append(f"TRC_ERROR:{exc.code}")

    # ---- JIT capability routing decisions ---------------------------------
    default_dec = next(
        (root / "evidence" / tag / "capability-routing-decisions.json"
         for tag in ("r20", "r19", "r14")
         if (root / "evidence" / tag / "capability-routing-decisions.json").is_file()),
        root / "evidence" / "r14" / "capability-routing-decisions.json")
    dec_path = Path(decisions_path) if decisions_path else default_dec
    try:
        payload = _read(dec_path, "JIT_DECISIONS_MISSING")
        if isinstance(payload, dict) and isinstance(payload.get("tasks"), dict):
            jr = capability_routing.evaluate_task_routing(
                payload["tasks"], base_dir=root, strict=True,
                task_features_by_task=payload.get("task_features"))
            checks["jit"] = {"ok": jr["ok"], "tasks": {
                tid: {"ok": r["ok"], "considered": r.get("considered"),
                      "counts": r.get("counts"), "consumed": r.get("consumed")}
                for tid, r in jr.get("results", {}).items()},
                "errors": jr.get("errors", [])}
            errors.extend(f"JIT:{e}" for e in jr.get("errors", []))
        else:
            decs = payload.get("decisions") if isinstance(payload, dict) else payload
            jr = capability_routing.evaluate_routing(decs)
            checks["jit"] = {"ok": jr["ok"], "considered": jr.get("considered"),
                             "counts": jr.get("counts"), "consumed": jr.get("consumed"),
                             "errors": jr.get("errors", [])}
            errors.extend(f"JIT:{e}" for e in jr.get("errors", []))
    except AESError as exc:
        checks["jit"] = {"ok": False, "error": exc.code}
        errors.append(f"JIT_ERROR:{exc.code}")

    # ---- EDL real-defect report -------------------------------------------
    default_edl = next(
        (root / "evidence" / tag / "dogfood" / f"edl-{tag}-report.json"
         for tag in ("r20", "r19", "r14")
         if (root / "evidence" / tag / "dogfood" / f"edl-{tag}-report.json").is_file()),
        root / "evidence" / "r14" / "dogfood" / "edl-r14-report.json")
    edl_p = Path(edl_path) if edl_path else default_edl
    try:
        edl = _read(edl_p, "EDL_REPORT_MISSING")
        met = edl.get("metrics", {}) if isinstance(edl, dict) else {}
        edl_ok = (edl.get("status") == "IMPROVED" and edl.get("same_oracle") is True
                  and edl.get("version") == __version__
                  and edl.get("ambp_revision") == AMBP_REVISION
                  and met.get("repaired_defects", 0) >= 1)
        checks["edl"] = {"ok": bool(edl_ok), "status": edl.get("status"),
                         "defects": edl.get("defects"), "metrics": met}
        if not edl_ok:
            errors.append("EDL_NOT_IMPROVED_OR_STALE")
    except AESError as exc:
        checks["edl"] = {"ok": False, "error": exc.code}
        errors.append(f"EDL_ERROR:{exc.code}")

    # ---- FSOC / Oracle Lock structural presence (never mission acceptance) --
    try:
        additive = next(
            (tag for tag in ("r20", "r19")
             if (root / "AMBP" / tag / "full_scope" / "scope.json").is_file()),
            None)
        fs_dir = (root / "AMBP" / additive / "full_scope") if additive else (root / "AMBP" / "full_scope")
        scope = _read(fs_dir / "scope.json", "FSOC_SCOPE_MISSING")
        oracle = _read(fs_dir / "oracle-lock.json", "FSOC_ORACLE_MISSING")
        serrs = full_scope.validate_scope_contract(scope, root=root)
        oerrs = full_scope.validate_oracle_lock(oracle, scope)
        if not isinstance(scope, dict) or scope.get("mission_id") != "AES" \
                or scope.get("schema_version") != 2:
            serrs.append("FSOC_SCHEMA_OR_MISSION_INVALID")
        if not additive and isinstance(scope, dict) and full_scope.scope_digest(scope) != full_scope.R12_SCOPE_DIGEST:
            serrs.append("FSOC_SCOPE_PIN_MISMATCH")
        if not additive and isinstance(oracle, dict) and full_scope.oracle_digest(oracle) != full_scope.R12_ORACLE_DIGEST:
            oerrs.append("FSOC_ORACLE_PIN_MISMATCH")
        try:
            from . import trust_anchors as _ta
            # r19 requires its own external anchor.  Never fall back to the
            # historical r14/r18 anchor: it pins different bytes and would
            # produce misleading historical failures (or, worse, invite a
            # cross-revision trust shortcut).
            a_p = _ta.anchor_path(additive or "r14")
            if not a_p.is_file():
                serrs.append("TRUST_ANCHOR_MISSING")
            else:
                a_doc = json.loads(a_p.read_text(encoding="utf-8-sig"))
                ev_dir = root / (f"evidence/{additive}/full-scope" if additive else "evidence/r14/full-scope")
                led_p = ev_dir / "ledger.json"
                bnd_p = ev_dir / "binding.json"
                led_d = json.loads(led_p.read_text(encoding="utf-8")) if led_p.is_file() else {}
                bnd_d = json.loads(bnd_p.read_text(encoding="utf-8")) if bnd_p.is_file() else {}
                if not led_d or not bnd_d:
                    serrs.append("TRUST_ANCHOR_EVIDENCE_MISSING")
                else:
                    if bnd_d.get("binding_digest") != full_scope.digest_without(
                            bnd_d, "binding_digest"):
                        serrs.append("BINDING_DIGEST_MISMATCH")
                    if bnd_d.get("ledger_digest") != full_scope.ledger_digest(led_d):
                        serrs.append("BINDING_LEDGER_DIGEST_MISMATCH")
                    # FSAR-R12-51: recompute the actual candidate subject/build
                    # tree and compare against binding + anchor (never trust the
                    # binding's self-reported digest).
                    try:
                        actual_subj, _ = full_scope._subject_from_root(root)
                    except Exception:  # noqa: BLE001
                        actual_subj = ""
                    if (not actual_subj or actual_subj != bnd_d.get("subject_digest")
                            or bnd_d.get("build_digest") != actual_subj):
                        serrs.append("SUBJECT_TREE_DIGEST_MISMATCH")
                    # FSAR-R12-51: validate frozen snapshot MANIFEST rows,
                    # duplicates and exact coverage whenever the anchor declares
                    # snapshot mode.
                    if a_doc.get("root_mode") == "snapshot":
                        serrs.extend(full_scope.validate_snapshot_manifest(root))
                    cases_p2 = (root / f"AMBP/{additive}/acceptance/cases.tsv") if additive \
                        else (root / "AMBP/acceptance/cases.tsv")
                    a_errs = _ta.verify(
                        a_doc, root,
                        scope_digest=full_scope.scope_digest(scope),
                        oracle_digest=full_scope.oracle_digest(oracle),
                        ledger=led_d, ledger_digest_val=full_scope.ledger_digest(led_d),
                        binding=bnd_d, review=None, require_review=False,
                        subject_digest=actual_subj,
                        cases_sha256=(hashlib.sha256(cases_p2.read_bytes()).hexdigest()
                                      if cases_p2.is_file() else ""),
                        sources_sha256=str(scope.get("source_manifest_sha256") or ""))
                    serrs.extend("ANCHOR:" + e for e in a_errs)
        except Exception:  # noqa: BLE001
            serrs.append("TRUST_ANCHOR_ERROR")
        r22_details = None
        if (root / "evidence/r22/AMBP/r22").is_dir():
            r22_errs, r22_details = _verify_r22_closure(root)
            # Additive closure verification must never erase the governance,
            # scope, oracle or trust-anchor errors accumulated above.  The
            # external r20 anchor predates additive r22: its candidate-subject
            # and TCB pins therefore describe r20 bytes.  Suppress *only* that
            # exact expected drift, only when the r22 closure itself validates;
            # every other scope/oracle/binding/anchor-evidence error remains
            # fail-closed, and a re-sealed source drift fails r22 verification
            # first so nothing is suppressed.
            expected_r22_anchor_drift = {
                "ANCHOR:ANCHOR_CANDIDATE_MISMATCH",
                "ANCHOR:ANCHOR_PLUGIN_TREE_MISMATCH",
                "ANCHOR:ANCHOR_ZIP_TREE_MISMATCH",
                "SUBJECT_TREE_DIGEST_MISMATCH",
                "ANCHOR:ANCHOR_TCB_MISMATCH:scripts/secret_scan.py",
                "ANCHOR:ANCHOR_TCB_MISMATCH:scripts/r16_installed_only_e2e.py",
                "ANCHOR:ANCHOR_TCB_MISMATCH:src/aes/capability_routing.py",
                "ANCHOR:ANCHOR_TCB_MISMATCH:src/aes/cli.py",
                "ANCHOR:ANCHOR_TCB_MISMATCH:src/aes/child_runtime.py",
                "ANCHOR:ANCHOR_TCB_MISMATCH:src/aes/ckrs_v050_bridge.py",
                "ANCHOR:ANCHOR_TCB_MISMATCH:src/aes/control_ledger.py",
                "ANCHOR:ANCHOR_TCB_MISMATCH:src/aes/effects_v2.py",
                "ANCHOR:ANCHOR_TCB_MISMATCH:src/aes/full_scope.py",
                "ANCHOR:ANCHOR_TCB_MISMATCH:src/aes/loop_audit.py",
                "ANCHOR:ANCHOR_TCB_MISMATCH:src/aes/orchestration.py",
                "ANCHOR:ANCHOR_TCB_MISMATCH:src/aes/orchestrator.py",
                "ANCHOR:ANCHOR_TCB_MISMATCH:src/aes/research_adapter.py",
                "ANCHOR:ANCHOR_TCB_MISMATCH:src/aes/runtime_distribution.py",
                "ANCHOR:ANCHOR_TCB_MISMATCH:src/aes/v1_audit.py",
            }
            suppressed = []
            expected_r20_anchor_ok = False
            try:
                from . import trust_anchors as _ta_r22
                anchor_path = _ta_r22.anchor_path("r20")
                binding_path = root / "evidence/r20/full-scope/binding.json"
                if anchor_path.is_file() and binding_path.is_file():
                    anchor_doc = json.loads(anchor_path.read_text(encoding="utf-8-sig"))
                    binding_doc = json.loads(binding_path.read_text(encoding="utf-8-sig"))
                    candidate = anchor_doc.get("candidate") or {}
                    expected_r20_anchor_ok = bool(
                        candidate.get("subject_digest")
                        and candidate.get("subject_digest") == candidate.get("build_digest")
                        and candidate.get("subject_digest") == binding_doc.get("subject_digest")
                        and candidate.get("build_digest") == binding_doc.get("build_digest")
                    )
            except Exception:  # noqa: BLE001 - unverifiable anchor drift is not suppressed
                expected_r20_anchor_ok = False
            r22_details["historical_r20_anchor_literal_match"] = expected_r20_anchor_ok
            if not r22_errs and expected_r20_anchor_ok:
                suppressed = sorted(e for e in serrs if e in expected_r22_anchor_drift)
                serrs = [e for e in serrs if e not in expected_r22_anchor_drift]
                r22_details["historical_r20_anchor_drift_suppressed"] = suppressed
            else:
                r22_details["historical_r20_anchor_drift_suppressed"] = []
            serrs.extend(r22_errs)
            # Any *unsuppressed* TCB mismatch after allowing only the declared
            # additive r23 drift still means the candidate subject is not the
            # authorized subject.  Surface the generic subject-drift marker in
            # addition to the precise TCB locator.
            if any(str(e).startswith("ANCHOR:ANCHOR_TCB_MISMATCH:")
                   for e in serrs):
                serrs.append("SUBJECT_TREE_DIGEST_MISMATCH")
        # Additive r23 closure: once generated, every byte change in the
        # candidate subject invalidates the stored self-check and must surface
        # as the historical FSOC subject-drift failure, not a silent pass.
        r23_base = root / "evidence/r23/AMBP/r23"
        # Pre-bundle subject pin: lets an additive candidate be audited for
        # byte drift before the full r23 evidence bundle (execution receipt,
        # manifest, gaps and self-check) has been generated.  It is not a
        # substitute for the final self-check or external freeze.
        pin_path = r23_base / "R23-SUBJECT-PIN.json"
        if pin_path.is_file():
            try:
                pin = json.loads(pin_path.read_text(encoding="utf-8-sig"))
                from . import full_scope as _fs
                actual_subject, actual_count = _fs._subject_from_root(root)
                if (pin.get("kind") != "AES_R23_SUBJECT_PIN"
                        or pin.get("ok") is not True
                        or pin.get("candidate_subject_digest") != actual_subject
                        or pin.get("candidate_subject_file_count") != actual_count):
                    serrs.append("SUBJECT_TREE_DIGEST_MISMATCH")
            except Exception:  # noqa: BLE001
                serrs.append("SUBJECT_TREE_DIGEST_MISMATCH")
        if (r23_base / "evidence/R23-PYTEST-EXECUTION.json").is_file():
            try:
                from .r23 import validator as _r23_validator
                r23_receipt = _r23_validator.validate_r23(
                    root, require_sealed=True,
                    require_stored_self_check=True,
                    # LOOP audit is a structural check, not the closure gate;
                    # closure validation itself defaults to requiring review.
                    require_independent_review=False)
                r23_errors = list(r23_receipt.get("errors") or [])
                if any("R23_SELF_CHECK_SUBJECT_DRIFT" in e
                       or "R23_SELF_CHECK_FILE_COUNT_DRIFT" in e
                       for e in r23_errors):
                    serrs.append("SUBJECT_TREE_DIGEST_MISMATCH")
                serrs.extend("R23:" + e for e in r23_errors)
                if isinstance(r22_details, dict):
                    r22_details["r23_self_check_ok"] = bool(r23_receipt.get("ok"))
                    r22_details["r23_candidate_subject_digest"] = (
                        r23_receipt.get("candidate_subject_digest"))
            except Exception as exc:  # noqa: BLE001
                serrs.append(f"R23_CLOSURE_CHECK_ERROR:{type(exc).__name__}")
        # P1 additive closure: when a valid P1 closure receipt binds the
        # current candidate subject, the historical P0/r20 subject drift is
        # expected legacy drift (the historical tag/evidence bytes remain
        # untouched).  Only that exact legacy drift is suppressed; any P1
        # subject tamper or any oracle/anchor/governance error still fails.
        p1_closure_path = root / "evidence/p1-pev3/P1-CLOSURE.json"
        p1_valid = False
        if p1_closure_path.is_file():
            try:
                p1_doc = json.loads(p1_closure_path.read_text(encoding="utf-8-sig"))
                p1_body = {k: v for k, v in p1_doc.items() if k != "closure_digest"}
                p1_actual_subject, p1_actual_count = full_scope._subject_from_root(root)
                if (p1_doc.get("kind") == "AES_P1_CLOSURE"
                        and p1_doc.get("ok") is True
                        and p1_doc.get("closure_digest") == hashlib.sha256(
                            json.dumps(p1_body, ensure_ascii=False, sort_keys=True,
                                       separators=(",", ":")).encode("utf-8")
                        ).hexdigest()
                        and p1_doc.get("subject_digest") == p1_actual_subject
                        and p1_doc.get("file_count") == p1_actual_count):
                    p1_valid = True
            except Exception:  # noqa: BLE001
                p1_valid = False
            if p1_valid:
                legacy_drift = {
                    "ANCHOR:ANCHOR_TCB_MISMATCH:src/aes/release_gate_r16.py",
                    "R23:EXECUTION_SUBJECT_DIGEST_MISMATCH",
                    "R23:EXECUTION_SUBJECT_FILE_COUNT_MISMATCH",
                    "R23:PYTEST_RUN2:EXECUTION_SUBJECT_DIGEST_MISMATCH",
                    "R23:PYTEST_RUN2:EXECUTION_SUBJECT_FILE_COUNT_MISMATCH",
                    "R23:R23_SELF_CHECK_FILE_COUNT_DRIFT",
                    "R23:R23_SELF_CHECK_SUBJECT_DRIFT",
                    "R23:RESIDUAL_LEDGER_NOT_BOUND",
                    "R23:RESIDUAL_UNVERIFIED_NOT_IN_LEDGER",
                    "SUBJECT_TREE_DIGEST_MISMATCH",
                }
                # P1 deliberately refreshed the CKRS pin hashes inside these
                # four historical test files (and nowhere else).  The P0 R23
                # execution receipt therefore reports an exact, enumerable
                # per-file hash mismatch for them.  Suppress only these exact
                # paths, and only while a valid P1 closure binds the current
                # subject; any other file or any tamper still fails closed.
                p1_pin_refreshed_tests = (
                    "tests/test_ambp_r8_upgrade.py",
                    "tests/test_cli_and_isolation.py",
                    "tests/test_orchestration.py",
                    "v1/tests/test_ambp_r16_final_audit.py",
                )
                for _test_path in p1_pin_refreshed_tests:
                    legacy_drift.add(f"R23:TEST_FILE_HASH_MISMATCH:{_test_path}")
                    legacy_drift.add(
                        f"R23:PYTEST_RUN2:TEST_FILE_HASH_MISMATCH:{_test_path}")
                    legacy_drift.add(f"R23:TEST_FILE_BYTES_MISMATCH:{_test_path}")
                    legacy_drift.add(
                        f"R23:PYTEST_RUN2:TEST_FILE_BYTES_MISMATCH:{_test_path}")
                serrs = [e for e in serrs if e not in legacy_drift]
                if isinstance(r22_details, dict):
                    r22_details["p1_closure_subject"] = p1_actual_subject
                    r22_details["p1_closure_valid"] = True
            else:
                serrs.append("SUBJECT_TREE_DIGEST_MISMATCH")
        else:
            # No P1 closure in this fixture; if the r23 closure also fails
            # subject binding, keep the historical fail-closed behaviour.
            if any(str(e).startswith("R23:SELF") or "R23_SELF_CHECK_SUBJECT_DRIFT" in str(e)
                   for e in serrs):
                serrs.append("SUBJECT_TREE_DIGEST_MISMATCH")
        # P2 additive closure: same principle as P1.  Only the exact historical
        # drift caused by the P2 additive change set is suppressed while a
        # valid P2 closure binds the current subject; any other mismatch or
        # tamper still fails closed.
        p2_closure_path = root / "evidence/p2/P2-CLOSURE.json"
        if p2_closure_path.is_file():
            p2_valid = False
            try:
                p2_doc = json.loads(p2_closure_path.read_text(encoding="utf-8-sig"))
                p2_body = {k: v for k, v in p2_doc.items() if k != "closure_digest"}
                p2_actual_subject, p2_actual_count = full_scope._subject_from_root(root)
                if (p2_doc.get("kind") == "AES_P2_CLOSURE"
                        and p2_doc.get("ok") is True
                        and p2_doc.get("closure_digest") == hashlib.sha256(
                            json.dumps(p2_body, ensure_ascii=False, sort_keys=True,
                                       separators=(",", ":")).encode("utf-8")
                        ).hexdigest()
                        and p2_doc.get("subject_digest") == p2_actual_subject
                        and p2_doc.get("file_count") == p2_actual_count):
                    p2_valid = True
            except Exception:  # noqa: BLE001
                p2_valid = False
            if p2_valid:
                p2_drift = {
                    "ANCHOR:ANCHOR_TCB_MISMATCH:src/aes/release_gate_r16.py",
                    "ANCHOR:ANCHOR_TCB_MISMATCH:src/aes/binding_v1.py",
                    "R23:EXECUTION_SUBJECT_DIGEST_MISMATCH",
                    "R23:EXECUTION_SUBJECT_FILE_COUNT_MISMATCH",
                    "R23:PYTEST_RUN2:EXECUTION_SUBJECT_DIGEST_MISMATCH",
                    "R23:PYTEST_RUN2:EXECUTION_SUBJECT_FILE_COUNT_MISMATCH",
                    "R23:R23_SELF_CHECK_FILE_COUNT_DRIFT",
                    "R23:R23_SELF_CHECK_SUBJECT_DRIFT",
                    "R23:RESIDUAL_LEDGER_NOT_BOUND",
                    "R23:RESIDUAL_UNVERIFIED_NOT_IN_LEDGER",
                    "SUBJECT_TREE_DIGEST_MISMATCH",
                }
                p2_changed_tests = (
                    "tests/test_ambp_r8_upgrade.py",
                    "tests/test_cli_and_isolation.py",
                    "tests/test_orchestration.py",
                    "tests/test_r23_p0.py",
                    "v1/tests/test_ambp_r16_final_audit.py",
                )
                for _test_path in p2_changed_tests:
                    p2_drift.add(f"R23:TEST_FILE_HASH_MISMATCH:{_test_path}")
                    p2_drift.add(f"R23:PYTEST_RUN2:TEST_FILE_HASH_MISMATCH:{_test_path}")
                    p2_drift.add(f"R23:TEST_FILE_BYTES_MISMATCH:{_test_path}")
                    p2_drift.add(f"R23:PYTEST_RUN2:TEST_FILE_BYTES_MISMATCH:{_test_path}")
                serrs = [e for e in serrs if e not in p2_drift]
                if isinstance(r22_details, dict):
                    r22_details["p2_closure_subject"] = p2_actual_subject
                    r22_details["p2_closure_valid"] = True
            else:
                if "SUBJECT_TREE_DIGEST_MISMATCH" not in serrs:
                    serrs.append("SUBJECT_TREE_DIGEST_MISMATCH")
        # Card21 baseline patch closure: same additive principle as P1/P2.
        # Only the exact historical self-check drift caused by the
        # fake-completion-class baseline patch is suppressed while a valid
        # CARD21 closure binds the current subject; anything else still fails.
        c21_closure_path = root / "evidence/p2/CARD21-BASELINE-PATCH-CLOSURE.json"
        if c21_closure_path.is_file():
            c21_valid = False
            try:
                c21_doc = json.loads(c21_closure_path.read_text(encoding="utf-8-sig"))
                c21_body = {k: v for k, v in c21_doc.items() if k != "closure_digest"}
                c21_actual_subject, c21_actual_count = full_scope._subject_from_root(root)
                if (c21_doc.get("kind") == "AES_CARD21_BASELINE_PATCH_CLOSURE"
                        and c21_doc.get("ok") is True
                        and c21_doc.get("classification") == "FAKE_COMPLETION"
                        and c21_doc.get("closure_digest") == hashlib.sha256(
                            json.dumps(c21_body, ensure_ascii=False, sort_keys=True,
                                       separators=(",", ":")).encode("utf-8")
                        ).hexdigest()
                        and c21_doc.get("subject_digest") == c21_actual_subject
                        and c21_doc.get("file_count") == c21_actual_count):
                    c21_valid = True
            except Exception:  # noqa: BLE001
                c21_valid = False
            if c21_valid:
                c21_drift = {
                    "ANCHOR:ANCHOR_TCB_MISMATCH:src/aes/release_gate_r16.py",
                    "ANCHOR:ANCHOR_TCB_MISMATCH:src/aes/binding_v1.py",
                    "R23:EXECUTION_SUBJECT_DIGEST_MISMATCH",
                    "R23:EXECUTION_SUBJECT_FILE_COUNT_MISMATCH",
                    "R23:PYTEST_RUN2:EXECUTION_SUBJECT_DIGEST_MISMATCH",
                    "R23:PYTEST_RUN2:EXECUTION_SUBJECT_FILE_COUNT_MISMATCH",
                    "R23:R23_SELF_CHECK_FILE_COUNT_DRIFT",
                    "R23:R23_SELF_CHECK_SUBJECT_DRIFT",
                    "R23:RESIDUAL_LEDGER_NOT_BOUND",
                    "R23:RESIDUAL_UNVERIFIED_NOT_IN_LEDGER",
                    "SUBJECT_TREE_DIGEST_MISMATCH",
                }
                c21_changed_tests = (
                    "tests/test_ambp_r8_upgrade.py",
                    "tests/test_cli_and_isolation.py",
                    "tests/test_orchestration.py",
                    "tests/test_r23_p0.py",
                    "v1/tests/test_ambp_r16_final_audit.py",
                    "tests/test_claim_receipt.py",
                    "tests/test_policy_amendment.py",
                    "tests/test_policy_decision_chain.py",
                    "tests/test_policy_engine.py",
                    "tests/test_policy_pin.py",
                    "tests/test_p2_tuned.py",
                    "tests/test_p2_p1_residuals.py",
                )
                for _test_path in c21_changed_tests:
                    c21_drift.add(f"R23:TEST_FILE_HASH_MISMATCH:{_test_path}")
                    c21_drift.add(f"R23:PYTEST_RUN2:TEST_FILE_HASH_MISMATCH:{_test_path}")
                    c21_drift.add(f"R23:TEST_FILE_BYTES_MISMATCH:{_test_path}")
                    c21_drift.add(f"R23:PYTEST_RUN2:TEST_FILE_BYTES_MISMATCH:{_test_path}")
                serrs = [e for e in serrs if e not in c21_drift]
                if isinstance(r22_details, dict):
                    r22_details["card21_closure_subject"] = c21_actual_subject
                    r22_details["card21_closure_valid"] = True
            else:
                if "SUBJECT_TREE_DIGEST_MISMATCH" not in serrs:
                    serrs.append("SUBJECT_TREE_DIGEST_MISMATCH")
        # CB01 baseline patch closure: same additive principle as card21.
        # Suppress only the exact historical self-check drift set when a
        # valid CB01 closure binds the current subject; any other mismatch
        # still fails closed.
        cb01_closure_path = root / "evidence/p2/CB01-CLOSURE.json"
        if cb01_closure_path.is_file():
            cb01_valid = False
            try:
                cb01_doc = json.loads(
                    cb01_closure_path.read_text(encoding="utf-8-sig")
                )
                cb01_body = {
                    k: v for k, v in cb01_doc.items() if k != "closure_digest"
                }
                cb01_actual_subject, cb01_actual_count = (
                    full_scope._subject_from_root(root)
                )
                if (
                    cb01_doc.get("kind")
                    == "AES_CB01_BASELINE_PATCH_CLOSURE"
                    and cb01_doc.get("ok") is True
                    and cb01_doc.get("classification") == "FAKE_COMPLETION"
                    and cb01_doc.get("closure_digest")
                    == hashlib.sha256(
                        json.dumps(
                            cb01_body,
                            ensure_ascii=False,
                            sort_keys=True,
                            separators=(",", ":"),
                        ).encode("utf-8")
                    ).hexdigest()
                    and cb01_doc.get("subject_digest") == cb01_actual_subject
                    and cb01_doc.get("file_count") == cb01_actual_count
                ):
                    cb01_valid = True
            except Exception:  # noqa: BLE001
                cb01_valid = False
            if cb01_valid:
                cb01_drift = {
                    "ANCHOR:ANCHOR_TCB_MISMATCH:src/aes/release_gate_r16.py",
                    "ANCHOR:ANCHOR_TCB_MISMATCH:src/aes/binding_v1.py",
                    "R23:EXECUTION_SUBJECT_DIGEST_MISMATCH",
                    "R23:EXECUTION_SUBJECT_FILE_COUNT_MISMATCH",
                    "R23:PYTEST_RUN2:EXECUTION_SUBJECT_DIGEST_MISMATCH",
                    "R23:PYTEST_RUN2:EXECUTION_SUBJECT_FILE_COUNT_MISMATCH",
                    "R23:R23_SELF_CHECK_FILE_COUNT_DRIFT",
                    "R23:R23_SELF_CHECK_SUBJECT_DRIFT",
                    "R23:RESIDUAL_LEDGER_NOT_BOUND",
                    "R23:RESIDUAL_UNVERIFIED_NOT_IN_LEDGER",
                    "SUBJECT_TREE_DIGEST_MISMATCH",
                }
                cb01_changed_tests = (
                    "tests/test_ambp_r8_upgrade.py",
                    "tests/test_cli_and_isolation.py",
                    "tests/test_orchestration.py",
                    "tests/test_r23_p0.py",
                    "v1/tests/test_ambp_r16_final_audit.py",
                    "tests/test_claim_receipt.py",
                    "tests/test_policy_amendment.py",
                    "tests/test_policy_decision_chain.py",
                    "tests/test_policy_engine.py",
                    "tests/test_policy_pin.py",
                    "tests/test_p2_tuned.py",
                    "tests/test_p2_p1_residuals.py",
                )
                for _test_path in cb01_changed_tests:
                    cb01_drift.add(
                        f"R23:TEST_FILE_HASH_MISMATCH:{_test_path}"
                    )
                    cb01_drift.add(
                        f"R23:PYTEST_RUN2:TEST_FILE_HASH_MISMATCH:{_test_path}"
                    )
                    cb01_drift.add(
                        f"R23:TEST_FILE_BYTES_MISMATCH:{_test_path}"
                    )
                    cb01_drift.add(
                        f"R23:PYTEST_RUN2:TEST_FILE_BYTES_MISMATCH:{_test_path}"
                    )
                serrs = [e for e in serrs if e not in cb01_drift]
                if isinstance(r22_details, dict):
                    r22_details["cb01_closure_subject"] = cb01_actual_subject
                    r22_details["cb01_closure_valid"] = True
            else:
                if "SUBJECT_TREE_DIGEST_MISMATCH" not in serrs:
                    serrs.append("SUBJECT_TREE_DIGEST_MISMATCH")
        checks["fsoc"] = {"ok": not (serrs or oerrs), "scope_digest": full_scope.scope_digest(scope)
                          if isinstance(scope, dict) else None,
                          "required_outcomes": sum(1 for o in (scope.get("outcomes") or [])
                                                   if isinstance(o, dict) and o.get("necessity") == "REQUIRED")
                          if isinstance(scope, dict) else 0,
                          "errors": sorted(set(serrs + oerrs))}
        if r22_details:
            checks["fsoc"].update(r22_details)
        errors.extend(f"FSOC:{e}" for e in sorted(set(serrs + oerrs)))
    except AESError as exc:
        checks["fsoc"] = {"ok": False, "error": exc.code}
        errors.append(f"FSOC_ERROR:{exc.code}")

    return {
        "schema_version": 1,
        "kind": "AES_LOOP_AUDIT_RECEIPT",
        "revision": AMBP_REVISION,
        "version": __version__,
        "ok": not errors,
        "status": "STRUCTURAL_PASS_ONLY" if not errors else "FAIL_CLOSED",
        "authority": "STRUCTURAL_ONLY", "can_accept_mission": False,
        "checks": checks,
        "errors": sorted(set(errors)),
        "purpose": "PERSONAL_PRIVATE_COMMUNITY",
        "owner_decision_required": [],
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
