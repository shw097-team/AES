"""Build P2 additive evidence artifacts from real execution and pinned inputs."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
AES = ROOT / "AES"
CON = Path(__file__).resolve().parents[1]
EV = AES / "evidence/p2"
EX = CON / "examples"
sys.path.insert(0, str(AES / "src"))

from aes import full_scope  # noqa: E402
from aes.p2 import baseline as bl  # noqa: E402
from aes.p2 import cli_catalog as cc  # noqa: E402
from aes.p2 import direct_harness as dh  # noqa: E402
from aes.p2 import entry_truth as et  # noqa: E402
from aes.p2 import installed as inst  # noqa: E402
from aes.p2 import item_subject as IS  # noqa: E402
from aes.p2 import lane as lane_mod  # noqa: E402
from aes.p2 import p1_wiring as wiring  # noqa: E402
from aes.p2 import readonly_validator as rv  # noqa: E402
from aes.p2 import tuned as tuned_mod  # noqa: E402
from aes.p2 import u1 as u1_mod  # noqa: E402
from aes.p2 import wave3 as w3  # noqa: E402
from aes.r21 import governance as gov  # noqa: E402
from aes.r21.common import canonical_digest, seal, sha256_file, write_json  # noqa: E402
from aes.r23 import (  # noqa: E402
    ambp_r23, four_gates as fg, residual_ledger as rl_mod, signing,
    transition_points as tp,
)
from aes.r23 import trust_anchors, trust_root_slice as trs  # noqa: E402


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def rel_ws(path: Path) -> str:
    return path.resolve().relative_to(ROOT.resolve()).as_posix()


def write_tsv(path: Path, header: list[str], rows: list[list[Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(header)
        for r in rows:
            w.writerow(r)


def measure_session_rollout(path: Path) -> dict[str, Any]:
    first = last = None
    tools = 0
    lines = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        lines += 1
        try:
            d = json.loads(line)
        except Exception:
            continue
        ts = d.get("timestamp")
        if ts:
            first = first or ts
            last = ts
        if d.get("type") == "response_item":
            pt = (d.get("payload") or {}).get("type")
            if pt in ("function_call", "custom_tool_call"):
                tools += 1
    wall = 0.0
    if first and last:
        def parse(t):
            return datetime.fromisoformat(t.replace("Z", "+00:00"))
        wall = round((parse(last) - parse(first)).total_seconds(), 3)
    return {
        "source": str(path),
        "source_sha256": sha256_file(path),
        "lines": lines,
        "first_ts": first,
        "last_ts": last,
        "wall_seconds": wall,
        "tool_calls": tools,
    }


def build_t00() -> None:
    rows = [
        ["AE-P1-01", "Wave 1 evidence invalidation/receipt reuse/two-stage gate",
         "P1 backlog DISPOSITIONED_P1 had no current wiring", "S",
         "P2 wired in aes.p2.p1_wiring + aes p2 p1-gate + item_subject; tests/test_p2_p1_wiring.py, tests/test_p2_p1_residuals.py"],
        ["AE-P1-02", "Wave 2 closed generation/family breaker/severity floor/fuzz",
         "P1 helper existed only in r21 legacy tests", "S",
         "P2 wired in p1_wiring.closed_schema_gate/wave2_review_gate; negative mutants + fuzz tests"],
        ["AE-P1-03", "Per-item subject DAG / protected verifier recompute / item signoff",
         "P1 only had file touch-surface and whole-subject digest", "S",
         "P2 item_subject.py: raw per-item subject/artifact recompute, pinned verifier context, verify_item_verifier_receipt rejects forged/same-principal/stale, aes p2 p1-gate wires it"],
        ["AE-P1-04", "Signing ACL/reviewer/guardian chain",
         "Owner UAC gate; preverified package refreshed; no elevation", "S",
         "P2 preverified package + phase0 + direct harness registration; UAC remains Owner gate"],
        ["AE-P1-05", "BudgetLedger pre-action reserve/charge across retries/subagents",
         "P1 calibration existed; current run facade did not wire reserve/charge", "S",
         "P2 BudgetGate uses existing BudgetLedger + calibrated caps; persisted DB cross-run overrun tests"],
        ["AE-P1-06", "AMBP r23 compilation/Gate A",
         "Done in P1; role binding R11-M2 hardened in P2", "S",
         "P2 role check in ambp_r23.validate_package; existing Gate A evidence retained"],
        ["Wave0", "Entry truth single indicator / convergence baseline / validator readonly",
         "P1 left legacy r21 CURRENT only; no root operational pointer", "S/M",
         "P2 entry_truth.py, baseline.py, readonly_validator.py + tests; root CURRENT-STATUS.json"],
        ["AE-P2-01", "Wave 3 chore lane / gate-generated claims / finding reconciliation",
         "P1 legacy had only caller-asserted acceptance and format-only finding proof", "S/M",
         "P2 wave3.py: protected-path chore refusal, Gate-V recomputed claim binding, exact count/proof resolution"],
        ["AE-P2-02", "B-line premise + model-chain ruling + AES Tuned package",
         "No separately named B-line closure existed; supplemental verification added", "S",
         "P2 tuned.py + real T02 paired data + capability intersection + provider pin + rollback; active routing unchanged"],
        ["AE-P2-03", "U1/bridge channel + safe GET fetcher + evidence metrics",
         "Local CKRS bridge was mislabeled CONFIGURED CKRS_U1; no network safety wrapper", "S/M",
         "P2 u1.py: bridge acknowledged NOT U1 HIT, HTTPS GET-only, DNS pin, SSRF/redirect/size/timeout, receipt chain, metrics"],
        ["AE-P2-04", "Lane slicing / cached re-read / CLI examples / context tiering",
         "P1 helpers not wired to current CLI; context grade caller-trusted", "M/S",
         "P2 lane.py + cli_catalog.py + aes p2 CLI; fail-up context grades, 440k measured baseline, compact returns"],
        ["T06", "P1 residuals R11-M1/M2/M3 + R-P1-01/03/05 non-owner parts",
         "R11 findings open at P1 close; UAC/remote/Orca remain Owner gates", "S/M",
         "P2 fixes 3 findings with negative tests; direct harness registered; prepackage refreshed; residuals retained"],
        ["T07", "Four transition points + Wave 5 exclusion",
         "P1 guard manifest existed; must remain closed", "S",
         "P2 verifies manifest and all guard functions; Wave 5 eval explicitly deferred/out of scope"],
        ["T11", "Conditional push tail (Owner 2026-12-29 pre-authorization)",
         "Remote push previously forbidden; Owner amendment allows non-force push only if four preconditions pass", "S",
         "P2 precheck: five conditions met + external PASS/blocking=0 + clean secret scan + remote facts (visibility/owner/branch); any mismatch -> HOLD; private push never claims public_release"],
        ["T12", "One-shot UAC elevation tail (Owner 2026-12-29 amendment)",
         "UAC previously forbidden; Owner allows one tail elevation after final subject seal", "S",
         "P2 trust-root prepackage re-verified for final subject; sealed then one UAC wait; Owner absent -> sealed HOLD residual; after elevation admin receipt + ACL readback + negative test"],
        ["T13", "Orca V5 not done; direct harness formal closure/re-registration of R-P1-03",
         "Owner 2026-12-29 direction", "M",
         "Orca GUI not opened; direct harness registration retained; R-P1-03 owner amendment recorded without altering frozen P1 ledger bytes"],
        ["T14", "TASKS immediate sync and mechanical ledger/artifact reconciliation",
         "Owner 2026-12-29 direction", "M",
         "TASKS.tsv synced to actual state; closeout reconciliation cross-checks ledger, evidence, pin, tag, zip, readback"],
        ["Wave5", "Private eval set / pass^k / preamble budget / semantic mutants",
         "Explicitly deferred by Owner scope", "—",
         "EXCLUDED_DEFERRED_TO_LATER_PHASE (not claimed complete)"],
    ]
    write_tsv(CON / "SCOPE-RECONCILIATION.tsv",
              ["item_id", "item", "finding", "grade", "p2_disposition_and_evidence"], rows)
    shutil.copyfile(CON / "SCOPE-RECONCILIATION.tsv", EV / "SCOPE-RECONCILIATION.tsv")
    audit = {
        "schema_version": 1,
        "kind": "AES_P2_P1_DISPOSITION_AUDIT",
        "created_at": now(),
        "p1_backlog_rows_checked": 22,
        "p1_disposition_claim": "AE-P1-01..06 marked DISPOSITIONED_P1 in P1-BACKLOG.tsv/JSON",
        "finding": "DISPOSITIONED_P1 was paperwork for AE-P1-01..05; only AE-P1-06 was wired on current surface at P1 convergence.",
        "p2_must_pass_added": [
            "current CLI aes p2 p1-gate wires receipt cache, invalidation closure, two-stage gate, wave2 controls, budget reserve/charge",
            "item subject DAG with raw per-item recomputation, pinned verifier context, verify_item_verifier_receipt wired into aes p2 p1-gate",
            "R11-M1/M2/M3 fixed with negative tests",
            "direct harness registration and refreshed preverified package",
        ],
        "items": {
            rid: {"status": status, "evidence": ev, "notes": notes}
            for rid, _title, status, _grade, notes in rows[:6]
            for ev in ["AES/src/aes/p2/p1_wiring.py;AES/src/aes/p2/item_subject.py;AES/tests/test_p2_p1_wiring.py"]
        },
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    audit["audit_digest"] = canonical_digest(audit)
    write_json(EV / "P1-DISPOSITION-AUDIT.json", audit)


def build_t01(args) -> dict[str, Any]:
    EX.mkdir(parents=True, exist_ok=True)
    handoff_stub = CON / "HANDOFF.md"
    if not handoff_stub.is_file():
        handoff_stub.write_text(
            "# HANDOFF — AES P2 升級修補施工（施工中）\n\n"
            "- Ticket: `AES-P2-UPGRADE-2026-12-29-01`\n"
            "- Claim ceiling: `TEST_ENV_ONLY`\n"
            "- Status: IN_PROGRESS (final closeout will update this file)\n"
            "- P2 evidence root: `AES/evidence/p2/`\n",
            encoding="utf-8", newline="\n")
    # Entry truth pointer (single root indicator).
    et_doc = et.write_entry_truth(ROOT, overwrite=True)
    et_verify = et.verify_single_entry_truth(ROOT)
    write_json(EV / "ENTRY-TRUTH.json", {"doc": et_doc, "verify": et_verify})
    # Example baseline fixtures for CLI smoke.
    example_meas = {
        "wall_seconds": 12.5, "tool_calls": 7,
        "blocking_severity_distribution": {"blocking": 0, "major": 1, "minor": 2},
        "reseal_count": 1, "reseal_seconds": 2.25,
    }
    write_json(EX / "BASELINE-INPUT.json", example_meas)
    write_json(EX / "BASELINE-SOURCE.json", {"kind": "EXAMPLE_ONLY", "measured": True})
    (EX / "BASELINE-RAW.log").write_text("example raw log for CLI smoke\n", encoding="utf-8")
    # Real P2 baseline: session rollout measurements + reseal metrics + review distribution.
    rollout = Path(args.session_rollout) if args.session_rollout else None
    if rollout and rollout.is_file():
        sess = measure_session_rollout(rollout)
    else:
        sess = {"wall_seconds": None, "tool_calls": None, "source": None,
                "source_sha256": None, "first_ts": None, "last_ts": None}
    reseal_p = EV / "RESEAL-METRICS.json"
    reseal = read_json(reseal_p) if reseal_p.is_file() else {}
    severity = args.blocking_severity or None
    if severity and Path(severity).is_file():
        sev_doc = read_json(Path(severity))
        counts = sev_doc.get("counts") or {}
    else:
        counts = {"blocking": 0, "major": 1, "minor": 2,
                  "source": "P1_ROUND11_FINDINGS_BASELINE_INITIAL"}
    measurements = {
        "wall_seconds": sess.get("wall_seconds"),
        "tool_calls": sess.get("tool_calls"),
        "blocking_severity_distribution": {k: v for k, v in counts.items()
                                           if isinstance(v, int)},
        "reseal_count": reseal.get("reseal_count"),
        "reseal_seconds": reseal.get("last_reseal_seconds"),
    }
    src_receipt = EV / "BASELINE-SOURCE-RECEIPT.json"
    raw_log = EV / "BASELINE-RAW-MEASUREMENT.log"
    write_json(src_receipt, {
        "schema_version": 1,
        "kind": "AES_P2_CONVERGENCE_BASELINE_SOURCE",
        "session_rollout": sess,
        "reseal_metrics": reseal,
        "severity_counts": measurements["blocking_severity_distribution"],
        "note": "Session tool calls/wall measured from the current Codex rollout; no fabricated zeros.",
        "claim_ceiling": "TEST_ENV_ONLY",
    })
    raw_log.write_text(
        f"session_rollout={sess.get('source')}\n"
        f"session_sha256={sess.get('source_sha256')}\n"
        f"tool_calls={sess.get('tool_calls')}\n"
        f"wall_seconds={sess.get('wall_seconds')}\n"
        f"reseal_count={reseal.get('reseal_count')}\n"
        f"last_reseal_seconds={reseal.get('last_reseal_seconds')}\n"
        f"review_findings={json.dumps(measurements['blocking_severity_distribution'], sort_keys=True)}\n",
        encoding="utf-8", newline="\n")
    baseline = bl.build_convergence_baseline(
        measurements, source="p2-session-rollout-and-reseal",
        source_receipt_path=src_receipt, raw_log_path=raw_log, root=ROOT)
    write_json(EV / "CONVERGENCE-BASELINE.json", baseline)
    # Validator read-only report on the real AES package validator.
    ro = rv.run_readonly_validator(
        AES, lambda _out: ambp_r23.validate_package(AES), output_path=None)
    write_json(EV / "READONLY-VALIDATOR-REPORT.json", {
        "schema_version": 1, "kind": "AES_P2_WAVE0_READONLY_REPORT",
        "created_at": now(), "entry_truth_ok": et_verify.get("ok"),
        "baseline_ok": baseline.get("ok"),
        "readonly_validator": ro,
        "claim_ceiling": "TEST_ENV_ONLY",
    })
    return {"entry_truth": et_verify, "baseline": baseline, "readonly": ro}


def build_t02() -> dict[str, Any]:
    chore_ok = w3.classify_chore("zip", ["evidence/p2/delivery.zip"])
    chore_ok_c = w3.classify_chore(
        "closeout", ["construction/AES-P2-UPGRADE-2026-12-29-01/CLOSEOUT-REPORT.md"])
    chore_bad = w3.classify_chore("readme", ["README.md"])
    claim_neg = []
    for text in ("RELEASED without marker\n", "ACCEPT without marker\n"):
        r = w3.verify_claim_document_strict(text, {})
        claim_neg.append({"text": text.strip(), "ok": r["ok"],
                          "reason_code": r["reason_code"]})
    unbound = gov.emit_claim_receipt(
        {"verdict": "PASS", "subject_digest": "a" * 64,
         "receipt_digest": "b" * 64, "acceptance_digest": "c" * 64,
         "claim_ceiling": "TEST_ENV_ONLY"},
        claim_id="CLM-EV-UNBOUND", subject_digest="a" * 64,
        scope_digest="d" * 64, oracle_digest="e" * 64, plan_digest="f" * 64)
    unbound_res = w3.verify_claim_document_strict(
        "RELEASED " + gov.render_claim_marker(unbound) + "\n",
        {unbound["claim_id"]: unbound}, subject_digest="a" * 64)
    forged_accept = gov.emit_claim_receipt(
        {"verdict": "PASS", "subject_digest": "a" * 64,
         "receipt_digest": "b" * 64, "acceptance_digest": "c" * 64,
         "claim_ceiling": "TEST_ENV_ONLY"},
        claim_id="CLM-EV-FORGED-GATE-ACCEPT", subject_digest="a" * 64,
        scope_digest="d" * 64, oracle_digest="e" * 64, plan_digest="f" * 64)
    forged_accept["gate_acceptance_digest"] = canonical_digest(
        {"forged": "unpinned-gate-acceptance"})
    forged_accept = seal(
        {k: v for k, v in forged_accept.items() if k != "digest"}, digest_key="digest")
    forged_accept_res = w3.verify_claim_document_strict(
        "RELEASED " + gov.render_claim_marker(forged_accept) + "\n",
        {forged_accept["claim_id"]: forged_accept}, subject_digest="a" * 64)
    with tempfile.TemporaryDirectory(prefix="p2_w3_ev_") as td:
        tdp = Path(td)
        (tdp / "evidence").mkdir()
        f1 = tdp / "evidence/f1.txt"
        f1.write_text("finding proof evidence\n", encoding="utf-8")
        h1 = sha256_file(f1)
        lanes = {"lane-a": ["F1"]}
        rows = [{"id": "F1", "disposition": "FIXED",
                 "evidence_path": "evidence/f1.txt", "evidence_digest": h1}]
        found_ok = w3.reconcile_findings_exact(
            lanes, rows, declared_count=1, root=tdp)
        found_drop = w3.reconcile_findings_exact(
            lanes, [], declared_count=1, root=tdp)
        bad_rows = [dict(rows[0], evidence_digest="0" * 64)]
        found_bad = w3.reconcile_findings_exact(
            lanes, bad_rows, declared_count=1, root=tdp)
    summary = {
        "schema_version": 1,
        "kind": "AES_P2_WAVE3_EVIDENCE",
        "created_at": now(),
        "chore": {
            "zip_ok": chore_ok["ok"], "zip_version_bump": chore_ok["version_bump"],
            "zip_full_seal": chore_ok["full_seal"],
            "closeout_ok": chore_ok_c["ok"],
            "shipped_readme_refused": (not chore_bad["ok"]) and (
                "PROTECTED_SURFACE_CHORE_REFUSED" in chore_bad["errors"]),
        },
        "claims": {
            "handwritten_negative": claim_neg,
            "unbound_marker_rejected": (not unbound_res["ok"]) and
            unbound_res["reason_code"] == "CLAIM_NOT_GATE_GENERATED",
            "forged_gate_acceptance_rejected": (not forged_accept_res["ok"]) and
            forged_accept_res["reason_code"] == "CLAIM_NOT_GATE_GENERATED",
        },
        "findings": {
            "exact_positive_ok": found_ok["gate_pass"],
            "dropped_finding_fails": not found_drop["gate_pass"],
            "fake_proof_fails": not found_bad["gate_pass"],
        },
        "unit_test_refs": [
            "tests/test_p2_wave3.py::test_gate_bound_claim_and_handwritten_claims_fail",
            "tests/test_p2_wave3.py::test_finding_reconcile_exact_count_and_resolvable_proof",
        ],
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    write_json(EV / "WAVE3-EVIDENCE.json", summary)
    return summary


def build_t03() -> dict[str, Any]:
    t02 = ROOT / "construction/SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01/evidence/T02"
    role_files = [
        ("task_receipt", t02 / "T02-TASK-RECEIPT.json"),
        ("dual_run_diff", t02 / "DUAL-RUN-DIFF.json"),
        ("brief", t02 / "dual-run/run/brief.md"),
        ("direct_envelope", t02 / "seat2-cli/decision-envelope.json"),
        ("direct_stdout", t02 / "seat2-cli/seat2-direct.stdout.txt"),
        ("direct_settings", t02 / "seat2-cli/claude-config/settings.json"),
        ("orca_envelope", t02 / "seat2-orca/decision-envelope.json"),
        ("orca_stdout", t02 / "seat2-orca/stdout.txt"),
        ("orca_exec_receipt", t02 / "seat2-orca/exec-receipt.json"),
        ("orca_settings", t02 / "seat2-orca/claude-config-155339667718/settings.json"),
    ]
    files = [f for _role, f in role_files]
    for f in files:
        if not f.is_file():
            raise FileNotFoundError(f"missing B-line source evidence: {f}")
    raw_refs = [{"path": rel_ws(f), "sha256": sha256_file(f), "role": role}
                for role, f in role_files]
    paired = tuned_mod.build_paired_eval_from_raw_refs(raw_refs, root=ROOT)
    paired["route_labeling_note"] = (
        "The key 'router' holds the available comparison/fallback harness "
        "(T02 Orca terminal path) because no active local router A/B exists "
        "in this environment; router remains fallback-only.")
    write_json(EV / "PAIRED-EVAL.json", paired)
    derived = tuned_mod.derive_bline_premises(raw_refs, root=ROOT)
    if derived.get("ok") is not True:
        raise RuntimeError("B-line premises not derivable from raw T02 evidence: "
                           + repr(derived.get("errors")))
    premises = derived["premises"]
    write_json(EV / "BLINE-PREMISE-DERIVATION.json", {
        "schema_version": 1,
        "kind": "AES_P2_BLINE_PREMISE_DERIVATION",
        "created_at": now(),
        "derived_from": "T02 raw evidence files (hashes verified)",
        "premises": premises,
        "raw_files_verified": derived.get("raw_files_verified"),
        "raw_file_sha256": derived.get("raw_file_sha256"),
        "evidence": derived.get("evidence"),
        "errors": derived.get("errors"),
        "ok": derived.get("ok"),
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    })
    supplemental = {
        "ok": bool(derived.get("ok")),
        "source_ticket": "SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01 T02",
        "source_ticket_closed": True,
        "separate_blined_ticket_found": False,
        "premise_resolution": "SUPPLEMENTAL_REAL_PAIRWISE_DATA_FROM_SWF_T02",
        "direct_official": bool(premises["direct_official"]),
        "same_brief": bool(premises["same_brief"]),
        "same_subject": bool(premises["same_subject"]),
        "same_model_gate": bool(premises["same_model_gate"]),
        "read_only_enforced": bool(premises["read_only_enforced"]),
        "paired_raw_present": bool(premises["paired_raw_present"]),
        "paired_eval_claim_scope": "DESCRIPTIVE_ONLY",
        "independent_review_required": True,
        "route_labeling_note": paired["route_labeling_note"],
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    closure = {
        "schema_version": 1,
        "kind": "AES_BLINE_VALIDATION_CLOSURE",
        "created_at": now(),
        "status": "CLOSED_TEST_ENV_ONLY",
        "source_ticket": "SWNF-GENIE-L1L2-L3-FLEET-2026-12-28-01 T02",
        "direct_official": bool(premises["direct_official"]),
        "same_brief": bool(premises["same_brief"]),
        "same_subject": bool(premises["same_subject"]),
        "same_model_gate": bool(premises["same_model_gate"]),
        "read_only_enforced": bool(premises["read_only_enforced"]),
        "paired_raw_present": bool(premises["paired_raw_present"]),
        "raw_refs": raw_refs,
        "supplemental_validation": supplemental,
        "premise_derivation_method": "DERIVED_FROM_RAW_T02_FILES_NOT_DECLARED_BOOLEANS",
        "limitations": [
            "No separately named B-line closure receipt existed; this closure is supplemental verification from the closed T02 dual run plus model capability observations.",
            "Router-specific A/B was not available; router conservatively remains fallback-only.",
        ],
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    closure["closure_digest"] = canonical_digest(closure)
    closure_check = tuned_mod.verify_bline_closure(closure, root=ROOT)
    if closure_check.get("ok") is not True:
        raise RuntimeError("B-line closure verification failed: "
                           + repr(closure_check.get("errors")))
    write_json(EV / "BLINE-VALIDATION-CLOSURE.json", closure)
    # Model entry and provider pin from observed Go catalog.
    model_src = ROOT / "fleet/seat2-claude-code/evidence/sources/observed-go-model-deepseek-v4.1-flash.json"
    model = read_json(model_src)
    write_json(EV / "MODEL-ENTRY.json", model)
    provider = {
        "provider_id": "OpenCode Go",
        "endpoint": "https://opencode.ai/inference/go/anthropic",
        "model_id": model.get("id"),
        "canonical_model_id": model.get("canonical_id"),
        "capabilities": ["structured_output", "reasoning", "tool_calls", "text"],
        "receipt_sha256": sha256_file(EV / "MODEL-ENTRY.json"),
        "source_ref": rel_ws(model_src),
        "source_sha256": sha256_file(model_src),
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    write_json(EV / "PROVIDER-PIN.json", provider)
    settings_path = ROOT / "fleet/seat2-claude-code/claude/profile-readonly/settings.json"
    settings = read_json(settings_path)
    refs = [{"path": rel_ws(settings_path), "sha256": sha256_file(settings_path)}]
    harness_reg = dh.build_direct_harness_registration(
        settings, wrapper_version="2.1.314",
        token_source="env:OPENCODE_API_KEY", source_refs=refs)
    write_json(EV / "DIRECT-REVIEW-HARNESS.json", harness_reg)
    harness = {
        "harness": "Claude Code 2.1.314 read-only direct CLI",
        "capabilities": ["read", "glob", "grep", "structured_output",
                         "reasoning", "tool_calls", "text"],
        "registration_digest": harness_reg.get("registration_digest"),
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    write_json(EV / "HARNESS-READONLY.json", harness)
    rollback = {
        "reversible": True,
        "router_preserved": True,
        "credential_migration": False,
        "current_route": "direct_official_cli",
        "fallback_route": "router_fallback",
        "rollback_plan": "Revert routing profile to previous direct state; router code preserved; no credential migration; no active routing change in this package.",
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    write_json(EV / "ROLLBACK.json", rollback)
    reasoning = {
        "default": "medium",
        "permanent_high": False,
        "tiers": ["low", "medium", "high", "max"],
        "policy": "TASK_POLICY_REQUIRED_FOR_HIGH_OR_MAX",
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    write_json(EV / "REASONING-POLICY.json", reasoning)
    need = ["structured_output", "reasoning", "tool_calls", "text"]
    subject_digest_now, _subject_count_now = full_scope._subject_from_root(AES)
    pkg = tuned_mod.build_tuned_package(
        bline_closure=closure, model_entry=model, provider=provider,
        harness=harness, policy_caps=need, task_need=need,
        health_caps=need, paired_eval=paired, rollback=rollback,
        reasoning_policy=reasoning, root=ROOT,
        subject_digest=subject_digest_now,
        reasoning_task={"need": need, "requested_effort": "high"})
    write_json(EV / "TUNED-PACKAGE.json", pkg)
    decision = {
        "schema_version": 1,
        "kind": "AES_P2_MODEL_CHAIN_DECISION_CANDIDATE",
        "created_at": now(),
        "status": "CANDIDATE_PENDING_OWNER_ACCEPTANCE",
        "official_route": "direct_official_cli",
        "router_role": "FALLBACK_ONLY",
        "active_routing_changed": False,
        "authority_changed": False,
        "owner_acceptance": "PENDING",
        "formal_qualification_claimed": False,
        "tuned_package_digest": pkg.get("package_digest"),
        "subject_digest": subject_digest_now,
        "subject_digest_checked": True,
        "bline_closure_digest": closure.get("closure_digest"),
        "paired_eval_digest": (paired.get("score") or {}).get("paired_eval_digest"),
        "independent_review_status": "PENDING_EXTERNAL_REVIEW",
        "limitations": [
            "Not a formal qualification; TEST_ENV_ONLY descriptive evaluation.",
            "Router-specific A/B not measured; router remains fallback-only.",
            "parallel/code_mode unverified and not admitted.",
        ],
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write_json(EV / "MODEL-CHAIN-DECISION.json", decision)
    return {"closure": closure, "paired": paired, "tuned": pkg, "decision": decision}


def build_t04() -> dict[str, Any]:
    ckrs = ROOT / "AES-CKRS"
    channel = u1_mod.bridge_channel_decision(ckrs)
    # Local bounded HTTP safety exercise with an explicit stub provider (no network).
    class _Resp:
        status = 200
        headers = {"content-type": "text/plain"}
        def read(self, n=-1): return b"p2-u1-local-stub-body"
        def geturl(self): return "https://example.test/ok"
        def __enter__(self): return self
        def __exit__(self, *a): return False
    store_root = EV / "U1-EVIDENCE-STORE"
    store = u1_mod.PersistentEvidenceStore(store_root)
    fetcher = u1_mod.SafeHttpGetFetcher(
        allowed_hosts=["example.test"], max_bytes=1024, timeout_s=5,
        resolver=lambda h, p: [(2, 1, 6, "", ("93.184.216.34", 443))],
        opener=lambda req, t, ip: _Resp())
    rec = fetcher.fetch(
        "https://example.test/ok", store=store, ref_id="u1-local-stub-1",
        operator_fed=True)
    rec["provider_mode"] = "LOCAL_STUB_NO_NETWORK"
    rec["network_used"] = False
    ledger = u1_mod.U1ReceiptLedger(EV / "U1-FETCH-RECEIPTS.jsonl")
    if ledger.path.exists():
        ledger.path.unlink()
    ledger.append(rec)
    chain = ledger.verify_chain()
    negatives = []
    def attempt(label, fn, expect):
        try:
            out = fn()
            code = out.get("error_code") if isinstance(out, dict) else None
            ok = code == expect
        except Exception as exc:
            code = getattr(exc, "code", type(exc).__name__)
            ok = code == expect
        negatives.append({"case": label, "expected": expect, "observed": code, "ok": ok})
    attempt("host_not_allowlisted", lambda: fetcher.fetch("https://evil.test/ok"),
            "HOST_NOT_IN_ALLOWLIST")
    attempt("http_rejected", lambda: fetcher.fetch("http://example.test/ok"),
            "SCHEME_NOT_ALLOWED_HTTPS_ONLY")
    attempt("credential_userinfo", lambda: fetcher.fetch("https://u:p@example.test/ok"),
            "URL_CREDENTIALS_FORBIDDEN")
    def ssrf():
        f = u1_mod.SafeHttpGetFetcher(
            allowed_hosts=["example.test"],
            resolver=lambda h, p: [(2, 1, 6, "", ("169.254.169.254", 443))],
            opener=lambda req, t, ip: _Resp())
        return f.fetch("https://example.test/ok")
    attempt("ssrf_metadata_ip", ssrf, "SSRF_PRIVATE_OR_LOCAL_IP_BLOCKED")
    def oversized():
        class Big(_Resp):
            def read(self, n=-1): return b"x" * 2048
        f = u1_mod.SafeHttpGetFetcher(
            allowed_hosts=["example.test"], max_bytes=16,
            resolver=lambda h, p: [(2, 1, 6, "", ("93.184.216.34", 443))],
            opener=lambda req, t, ip: Big())
        return f.fetch("https://example.test/ok")
    attempt("response_too_large", oversized, "RESPONSE_TOO_LARGE")
    def redir():
        class R(_Resp):
            status = 302
        f = u1_mod.SafeHttpGetFetcher(
            allowed_hosts=["example.test"],
            resolver=lambda h, p: [(2, 1, 6, "", ("93.184.216.34", 443))],
            opener=lambda req, t, ip: R())
        return f.fetch("https://example.test/ok")
    attempt("redirect_blocked", redir, "REDIRECT_BLOCKED")
    attempt("non_443_port_blocked",
            lambda: fetcher.fetch("https://example.test:8443/ok"),
            "PORT_NOT_ALLOWED")
    def ssrf_ipv6_ula():
        f = u1_mod.SafeHttpGetFetcher(
            allowed_hosts=["example.test"],
            resolver=lambda h, p: [(2, 1, 6, "", ("fc00::1", 443))],
            opener=lambda req, t, ip: _Resp())
        return f.fetch("https://example.test/ok")
    attempt("ssrf_ipv6_ula", ssrf_ipv6_ula, "SSRF_PRIVATE_OR_LOCAL_IP_BLOCKED")
    for hname in ("X-Auth-Token", "Api-Key", "Private-Token"):
        attempt("credential_header_" + hname.lower().replace("-", "_"),
                lambda hname=hname: fetcher.fetch(
                    "https://example.test/ok", headers={hname: "value"}),
                "CREDENTIAL_HEADERS_FORBIDDEN")
    attempt("unsafe_header_custom",
            lambda: fetcher.fetch("https://example.test/ok",
                                  headers={"X-Custom": "value"}),
            "UNSAFE_HEADER_FORBIDDEN")
    for qname in ("access_token", "api_key", "X-Amz-Signature"):
        attempt("query_credential_" + qname.lower().replace("-", "_"),
                lambda qname=qname: fetcher.fetch(
                    f"https://example.test/ok?{qname}=secretvalue"),
                "QUERY_CREDENTIALS_FORBIDDEN")
    # Write operator-fed manifest inside evidence store.
    flags = {}
    for p in store_root.rglob("*"):
        if p.is_file() and p.name not in ("index.json", "operator-fed-manifest.json"):
            flags[p.relative_to(store_root).as_posix()] = True
    write_json(store_root / "operator-fed-manifest.json", {"files": flags})
    dir_metrics = u1_mod.measure_evidence_directory(store_root)
    p1_metrics = u1_mod.measure_evidence_directory(AES / "evidence/p1-pev3")
    report = {
        "schema_version": 1,
        "kind": "AES_P2_U1_CHANNEL_REPORT",
        "created_at": now(),
        "bridge_channel": channel,
        "safe_fetcher_positive_receipt": rec,
        "safe_fetcher_negative_matrix": negatives,
        "receipt_ledger": chain,
        "evidence_store_metrics": store.metrics(),
        "evidence_directory_metrics": dir_metrics,
        "p1_evidence_directory_metrics": p1_metrics,
        "operator_fed_disclosure": {
            "u1_store_operator_fed_ratio": dir_metrics.get("operator_fed_ratio"),
            "note": "The one recorded safe-fetcher self-test receipt was operator-invoked with local stub; network_used=false; not a U1 HIT.",
        },
        "u1_hit_claimed": False,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write_json(EV / "U1-CHANNEL-REPORT.json", report)
    return report


def build_t05() -> dict[str, Any]:
    # Real read-only provider lane execution (raw stdout + provider token usage).
    lane_slice_input_path = CON / "evidence/T05/LANE-SLICE-INPUT.json"
    raw_lane_path = EV / "LANE-PROVIDER-RAW.stdout.json"
    if not lane_slice_input_path.is_file():
        raise FileNotFoundError(lane_slice_input_path)
    if not raw_lane_path.is_file():
        raise FileNotFoundError(raw_lane_path)
    slice_input = read_json(lane_slice_input_path)
    write_json(EX / "SLICE-INPUT.json", slice_input)
    proof = lane_mod.build_lane_provider_proof(
        raw_lane_path, root=ROOT, slice_input=slice_input)
    proof_check = lane_mod.verify_lane_provider_proof(proof, root=ROOT)
    if proof_check.get("ok") is not True or proof["observation"]["quality_pass"] is not True \
            or proof["observation"]["fidelity_pass"] is not True:
        raise RuntimeError("real provider lane proof invalid: "
                           + json.dumps(proof_check, ensure_ascii=False))
    sl = proof["slice"]
    write_json(EX / "SLICE-OUT.json", sl)
    write_json(EV / "LANE-SLICE.json", sl)
    obs_path = EV / "LANE-PROVIDER-PROOF.json"
    write_json(obs_path, proof)
    write_json(EX / "LANE-PROVIDER-PROOF.json", proof)
    old_synth = EV / "LANE-HARNESS-OBSERVATION.json"
    if old_synth.exists():
        old_synth.unlink()
    # 440k measured baseline receipt.
    audit_src = ROOT / "source/AUDIT/AES工程收斂與鏈路優化_CKRS鑑定_2026-12-26.md"
    baseline_440 = {
        "schema_version": 1,
        "kind": "AES_P2_CACHED_REREAD_BASELINE",
        "baseline_cached_read_per_call": 440000,
        "source_ref": rel_ws(audit_src),
        "source_sha256": sha256_file(audit_src),
        "source_locator": "line 31: per-call cached re-read ~440k tokens",
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    write_json(EX / "BASELINE-440K.json", baseline_440)
    obs = [{
        "lane_proof": proof,
        "source_ref": rel_ws(obs_path),
        "source_sha256": sha256_file(obs_path),
    }]
    write_json(EX / "LANE-OBS.json", obs)
    meas = lane_mod.measure_cached_reread(
        obs, baseline_measurement=baseline_440, root=ROOT)
    meas["observation_source"] = {
        "ref": rel_ws(obs_path),
        "sha256": sha256_file(obs_path),
        "harness": "Claude Code 2.1.314 read-only direct CLI via OpenCode Go",
        "model": "deepseek-v4.1-flash",
        "calls": proof["provider_usage"]["calls"],
        "token_measurement_method": "PROVIDER_REPORTED_TOKEN_USAGE",
        "raw_stdout_ref": "AES/evidence/p2/LANE-PROVIDER-RAW.stdout.json",
        "raw_stdout_sha256": proof["raw_stdout_sha256"],
        "note": "Real read-only lane call through pinned direct harness; quality/fidelity computed from actual lane return and real files; cached_read_tokens is provider usage.cache_read_input_tokens.",
    }
    if not (meas.get("ok") and meas.get("meets_reduction_target")):
        raise RuntimeError("lane measurement not reduced: " + json.dumps(meas, ensure_ascii=False))
    write_json(EX / "LANE-MEASURE.json", meas)
    write_json(EV / "LANE-CACHED-REREAD-MEASUREMENT.json", meas)
    # Context sensitivity matrix derived from actual source/gate scans.
    cases = []
    with tempfile.TemporaryDirectory(prefix="aes_p2_ctx_") as td:
        tdp = Path(td)
        (tdp / "docs").mkdir(parents=True)
        (tdp / "src/aes/r23").mkdir(parents=True)
        (tdp / "docs/plain.md").write_text("# plain documentation\n", encoding="utf-8")
        (tdp / "docs/runtime-loaded.md").write_text("# loaded by runtime\n", encoding="utf-8")
        (tdp / "docs/gate-loaded.md").write_text("# loaded by gate\n", encoding="utf-8")
        (tdp / "docs/secret.md").write_text(
            "-----BEGIN PRIVATE KEY-----\nnot-a-real-key\n", encoding="utf-8")
        (tdp / "src/aes/runtime_mod.py").write_text(
            'DOC_PATH = "docs/runtime-loaded.md"\n', encoding="utf-8")
        (tdp / "src/aes/r23/four_gates.py").write_text(
            'DOC_PATH = "docs/gate-loaded.md"\n', encoding="utf-8")
        for label, doc_path in (
            ("derived_plain_doc", "docs/plain.md"),
            ("derived_runtime_loaded_doc", "docs/runtime-loaded.md"),
            ("derived_gate_loaded_doc", "docs/gate-loaded.md"),
            ("derived_secret_doc", "docs/secret.md"),
            ("derived_unknown_path", "unknown/dir/blob.bin"),
        ):
            cases.append({"label": label,
                          **lane_mod.context_sensitivity(doc_path, root=tdp)})
    for label, doc_path in (
        ("real_gate_runtime_code", "src/aes/cli.py"),
        ("real_governed_doc", "README.md"),
        ("real_standalone_doc", "docs/REUSE-DECISIONS.md"),
        ("real_policy_doc", "AMBP/governance/PRIVATE-ENOUGH-STANDARD-v3.md"),
        ("real_governance_manifest", "AMBP/governance/FOUR-TRANSITION-POINTS.json"),
    ):
        cases.append({"label": label,
                      **lane_mod.context_sensitivity(doc_path, root=AES)})
    matrix = {
        "schema_version": 1,
        "kind": "AES_P2_CONTEXT_SENSITIVITY_MATRIX",
        "created_at": now(),
        "derivation": "ACTUAL_SOURCE_GATE_MANIFEST_REFERENCE_SCAN_NOT_CALLER_FLAGS",
        "cases": cases,
        "claim_ceiling": "TEST_ENV_ONLY",
    }
    write_json(EV / "CONTEXT-SENSITIVITY-MATRIX.json", matrix)
    # CLI examples markdown with all top-level commands.
    from aes.cli import build_parser
    parser = build_parser()
    top = []
    for action in parser._actions:
        if hasattr(action, "choices") and isinstance(action.choices, dict):
            top = sorted(action.choices)
            break
    md = cc.render_markdown(top)
    (EV / "CLI-EXAMPLES.md").write_text(md, encoding="utf-8", newline="\n")
    (EX / "CLI-EXAMPLES.md").write_text(md, encoding="utf-8", newline="\n")
    # claim-verify NEGATIVE fixture: generic claim receipt + forged 64-hex
    # gate_acceptance_digest + reseal MUST fail as CLAIM_NOT_GATE_GENERATED.
    rec = gov.emit_claim_receipt(
        {"verdict": "PASS", "subject_digest": "a" * 64,
         "receipt_digest": "b" * 64, "acceptance_digest": "c" * 64,
         "claim_ceiling": "TEST_ENV_ONLY"},
        claim_id="CLM-P2-EXAMPLE", subject_digest="a" * 64,
        scope_digest="d" * 64, oracle_digest="e" * 64, plan_digest="f" * 64)
    rec["gate_acceptance_digest"] = canonical_digest(
        {"forged": "unpinned-gate-acceptance-not-in-store"})
    rec = seal({k: v for k, v in rec.items() if k != "digest"}, digest_key="digest")
    write_json(EX / "receipts/CLM-P2-EXAMPLE.json", rec)
    (EX / "CLAIM.md").write_text(
        "# Negative claim fixture\n\n"
        "This receipt carries a forged 64-hex gate_acceptance_digest that does not resolve "
        "to any pinned sealed Gate-V acceptance. The strict gate must return ok=false / "
        "CLAIM_NOT_GATE_GENERATED.\n"
        f"RELEASED {gov.render_claim_marker(rec)}\n", encoding="utf-8", newline="\n")
    write_json(EX / "CLAIM-EXPECTED.json", {
        "schema_version": 1,
        "kind": "AES_P2_CLAIM_NEGATIVE_FIXTURE_EXPECTATION",
        "expect_ok": False,
        "expected_reason_code": "CLAIM_NOT_GATE_GENERATED",
        "forged_gate_acceptance_digest": rec["gate_acceptance_digest"],
        "claim_ceiling": "TEST_ENV_ONLY",
    })
    # finding-reconcile smoke fixtures.
    ev_file = EX / "finding-evidence.txt"
    ev_file.write_text("finding disposition proof example\n", encoding="utf-8")
    write_json(EX / "lanes.json", {"lanes": {"lane-a": ["F1"]}})
    write_json(EX / "register.json", {"findings": [{
        "id": "F1", "disposition": "FIXED",
        "evidence_path": "construction/AES-P2-UPGRADE-2026-12-29-01/examples/finding-evidence.txt",
        "evidence_digest": sha256_file(ev_file)}]})
    return {"slice": sl, "measurement": meas, "matrix": matrix}


def build_t06() -> dict[str, Any]:
    # R11-M1/M2/M3 fixes + residual non-owner work.
    repair = {
        "schema_version": 1,
        "kind": "AES_P2_P1_RESIDUAL_REPAIR",
        "created_at": now(),
        "R11-M1": {
            "severity": "major",
            "status": "FIXED_WITH_NEGATIVE_TESTS",
            "fix": "touch_surface.build_semantic_empty_evidence recomputes normalized content hashes from git baseline/worktree; validate_downgrade rejects non-recomputed evidence and binds digest into countersign payload.",
            "tests": ["tests/test_p2_p1_residuals.py::test_r11_m1_forged_semantic_empty_evidence_is_recomputed",
                      "tests/test_pev3_touch_surface.py::test_downgrade_countersign_rules_and_expiry"],
        },
        "R11-M2": {
            "severity": "minor", "status": "FIXED_WITH_NEGATIVE_TESTS",
            "fix": "ambp_r23.validate_package pins identity-anchor role == INDEPENDENT_SPEC_VERIFIER and receipt verifier role equal to anchor role.",
            "tests": ["tests/test_p2_p1_residuals.py::test_r11_m2_ambp_verifier_identity_role_is_validated"],
        },
        "R11-M3": {
            "severity": "minor", "status": "FIXED_WITH_NEGATIVE_TESTS",
            "fix": "four_gates.load_owner_trust_store rejects invalid rows, empty principal and malformed PEM at load time.",
            "tests": ["tests/test_p2_p1_residuals.py::test_r11_m3_owner_trust_store_rejects_empty_principal_and_bad_pem"],
        },
        "AE-P1-03": {
            "severity": "blocking_audit_gap", "status": "FIXED_WITH_NEGATIVE_TESTS",
            "fix": "item_subject recomputes per-item subject/artifact digest from raw tree; protected verifier context is pinned in core/p2-delivery-pin.json; verify_item_verifier_receipt rejects forged/same-principal/stale receipts; aes p2 p1-gate wires the check.",
            "tests": ["tests/test_p2_p1_wiring.py::test_item_subject_dag_invalidation_and_protected_verifier_recompute"],
        },
        "R-P1-01": {
            "level": "M", "deadline": "2027-01-15", "status": "NON_OWNER_SHAPE_HARDENED_REMAINS_ACCEPTED_UNTIL",
            "progress": "verifier role binding and identity pin hardened; OS-principal separation remains Owner UAC boundary",
        },
        "R-P1-03": {
            "level": "M", "deadline": "2027-01-15", "status": "DIRECT_HARNESS_REGISTERED_ORCA_V5_NOT_DONE_OWNER_AMENDMENT",
            "progress": "Claude Code/OpenCode Go/DeepSeek V4.1 Flash 1214 read-only harness formally registered; Owner 2026-12-29: Orca V5 not done, close/re-register R-P1-03 via direct harness",
        },
        "R-P1-05": {
            "level": "M", "deadline": "2027-01-15", "status": "PREPACKAGE_REFRESHED_REMAINS_ACCEPTED_UNTIL",
            "progress": "preverified install package refreshed with real source hashes/backups and phase0 read-only verification; UAC elevation not executed",
        },
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write_json(EV / "P1-RESIDUAL-REPAIR.json", repair)
    # AE-P1-03 protected verifier recompute evidence on the current surface.
    item_ctx = IS.load_verifier_context(AES)
    item_id = "src/aes/p2/item_subject.py"
    item_rec = IS.make_verifier_item_receipt(item_id, root=AES)
    item_ver = IS.verify_item_verifier_receipt(
        item_rec, root=AES, expected_item_id=item_id)
    forged_item = dict(item_rec)
    forged_item["verifier_principal"] = forged_item["author_principal"]
    forged_item.pop("receipt_digest", None)
    forged_item["receipt_digest"] = canonical_digest(forged_item)
    forged_item_res = IS.verify_item_verifier_receipt(forged_item, root=AES)
    stale_item = dict(item_rec)
    stale_item["item_subject_digest"] = "0" * 64
    stale_item.pop("receipt_digest", None)
    stale_item["receipt_digest"] = canonical_digest(stale_item)
    stale_item_res = IS.verify_item_verifier_receipt(stale_item, root=AES)
    unsigned_item = {k: v for k, v in item_rec.items()
                     if k not in ("signature", "signature_algorithm",
                                  "signature_key_id", "receipt_digest")}
    unsigned_item["receipt_digest"] = canonical_digest(unsigned_item)
    unsigned_item_res = IS.verify_item_verifier_receipt(unsigned_item, root=AES)
    if not (item_ctx.get("ok") and item_ver.get("ok")
            and not forged_item_res.get("ok") and not stale_item_res.get("ok")
            and not unsigned_item_res.get("ok")):
        raise RuntimeError("AE-P1-03 item verifier evidence failed: "
                           + json.dumps({"ctx": item_ctx, "ver": item_ver,
                                         "forged": forged_item_res,
                                         "stale": stale_item_res,
                                         "unsigned": unsigned_item_res},
                                        ensure_ascii=False))
    write_json(EV / "ITEM-SUBJECT-VERIFIER.json", {
        "schema_version": 1,
        "kind": "AES_P2_ITEM_SUBJECT_VERIFIER_EVIDENCE",
        "created_at": now(),
        "item_id": item_id,
        "verifier_context": {
            "ok": item_ctx.get("ok"),
            "context_digest": (item_ctx.get("context") or {}).get("context_digest"),
            "context_sha256": item_ctx.get("context_sha256"),
            "verifier_principal": (item_ctx.get("context") or {}).get("verifier_principal"),
            "author_principal": (item_ctx.get("context") or {}).get("author_principal"),
        },
        "receipt": item_rec,
        "positive_verification": item_ver,
        "forged_same_principal_rejected": (not forged_item_res.get("ok")) and (
            "MAKER_CHECKER_SAME_PRINCIPAL" in (forged_item_res.get("errors") or [])),
        "forged_same_principal_result": forged_item_res,
        "stale_item_subject_rejected": (not stale_item_res.get("ok")) and any(
            "ITEM_SUBJECT_STALE_OR_MISMATCH" in e for e in (stale_item_res.get("errors") or [])),
        "stale_item_subject_result": stale_item_res,
        "unsigned_forged_expected_principal_rejected": (
            not unsigned_item_res.get("ok")) and (
            "ITEM_RECEIPT_VERIFIER_SIGNATURE_INVALID" in
            (unsigned_item_res.get("errors") or [])),
        "unsigned_forged_result": unsigned_item_res,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    })
    # Owner 2026-12-29 amendment: Orca V5 not done; direct harness formally
    # closes/re-registers R-P1-03. P1 ledger bytes are frozen and its event
    # private key was ephemeral/not retained, so this records the Owner
    # amendment without mutating the signed P1 ledger chain.
    pre = rl_mod.load_preauth(AES / "AMBP/governance/RESIDUAL-PREAUTH.json")
    led = rl_mod.ResidualLedger(
        AES / "AMBP/governance/RESIDUAL-LEDGER.jsonl", preauth=pre)
    ledger_chain = led.validate_chain()
    ledger_state = led.state()
    r03 = ledger_state.get("R-P1-03") or {}
    amend = {
        "schema_version": 1,
        "kind": "AES_P2_RESIDUAL_OWNER_AMENDMENT",
        "created_at": now(),
        "owner_instruction_date": "2026-12-29",
        "owner_instruction": "Orca V5 不做，以 direct harness 正式化關閉/改登記 R-P1-03",
        "ledger_file": "AMBP/governance/RESIDUAL-LEDGER.jsonl",
        "ledger_chain_ok": ledger_chain.get("ok"),
        "ledger_head_hash": ledger_chain.get("head_hash"),
        "ledger_event_count": ledger_chain.get("event_count"),
        "ledger_r_p1_03_status": r03.get("status"),
        "ledger_mutation": "NONE_FROZEN_P1_LEDGER_BYTES_UNCHANGED",
        "ledger_append_not_performed_reason": (
            "P1 ledger event private key was ephemeral and not retained; P1 "
            "ledger/preauth bytes are frozen, so no forged or re-signed event "
            "is appended. Owner amendment is recorded additively in P2 evidence "
            "and applied to P2 closeout accounting."),
        "amendments": [{
            "residual_id": "R-P1-03",
            "previous_ledger_status": r03.get("status"),
            "amended_status": "OWNER_RE_REGISTERED_CLOSED_DIRECT_HARNESS_FORMALIZED",
            "basis": ("Owner 2026-12-29: Orca V5 is not done; the direct "
                      "read-only Claude Code/OpenCode Go/DeepSeek V4.1 Flash 1214 "
                      "harness is formally registered."),
            "direct_harness_registration_ref": "evidence/p2/DIRECT-REVIEW-HARNESS.json",
            "orca_v5_done": False,
            "closed_for_p2_accounting": True,
        }],
        "effective_active_residuals": ["R-P1-01", "R-P1-04", "R-P1-05"],
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    amend["amendment_digest"] = canonical_digest(amend)
    write_json(EV / "RESIDUAL-OWNER-AMENDMENT.json", amend)
    # Preverified install package (no elevation).
    pf = trs.canonical_preflight(AES, check_tree_parity=True, check_pyc=True)
    ops = []
    for op_id, rel in (
        ("P2-OP-01", "bootstrap/run_custody_worker.py"),
        ("P2-OP-02", "core/AES.lock.json"),
        ("P2-OP-03", "core/p2-delivery-pin.json"),
        ("P2-OP-04", "src/aes/r23/trust_root_slice.py"),
        ("P2-OP-05", "core/OWNER_POLICY.lock.json"),
    ):
        src = AES / rel
        ops.append({
            "op_id": op_id, "source": rel,
            "source_sha256": sha256_file(src) if src.is_file() else None,
            "target": "C:/ProgramData/AES/p2/" + rel.replace("/", "_"),
            "backup_target": "C:/ProgramData/AES/p2/backup/" + rel.replace("/", "_"),
            "requires_admin": True,
            "expected_pre_hash": None,
            "expected_post_hash": sha256_file(src) if src.is_file() else None,
        })
    pkg = trs.build_preverified_install_package(
        AES, operations=ops, preflight=pf, now=now())
    phase0 = trs.phase0_check(pkg, AES)
    pkg_report = {
        "schema_version": 1,
        "kind": "AES_P2_TRUST_PREPACKAGE_REPORT",
        "created_at": now(),
        "preflight_ok": pf.get("ok"),
        "preflight_digest": pf.get("preflight_digest"),
        "preflight_failed_checks": pf.get("failed_checks"),
        "package": pkg,
        "phase0": phase0,
        "uac_elevations_executed": 0,
        "rollback_plan": "Restore each target from backup_target; phase0 read-only check must pass before any write; UAC is an Owner permission gate.",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write_json(EV / "P2-TRUST-PREPACKAGE-REPORT.json", pkg_report)
    # Installed fingerprint e2e (requires p2-delivery-pin/release zip).
    if not (AES / "core/p2-delivery-pin.json").is_file():
        raise RuntimeError("build_p2_release.py must run before installed e2e")
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "p2_installed_e2e", AES / "scripts/p2_installed_fingerprint_e2e.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    e2e = mod.run(workspace=ROOT, out=EV / "INSTALLED-FINGERPRINT-E2E.json")
    return {"repair": repair, "prepackage": pkg_report, "e2e": e2e}


def build_t07() -> dict[str, Any]:
    manifest = read_json(AES / "AMBP/governance/FOUR-TRANSITION-POINTS.json")
    v = tp.verify_transition_manifest(manifest)
    checks = {
        "opa_shadow_ok": tp.guard_opa_enforce("shadow")["ok"],
        "opa_enforce_blocked": tp.guard_opa_enforce("enforce")["ok"] is False,
        "cedar_runtime_blocked": tp.guard_cedar_runtime(runtime_install=True)["ok"] is False,
        "cedar_offline_ok": tp.guard_cedar_runtime(runtime_install=False)["ok"] is True,
        "aikd_facts_only_m_ok": tp.guard_aikd_use(
            "facts_only", {"semantic_pass": False, "local_unverified": True})["ok"],
        "aikd_local_unverified_decision_blocked": tp.guard_aikd_use(
            "decision", {"local_unverified": True})["ok"] is False,
        "hermes_policy_write_blocked": tp.guard_hermes_policy_write(
            "hermes", "active-policy.json")["ok"] is False,
    }
    doc = {
        "schema_version": 1,
        "kind": "AES_P2_TRANSITION_GUARD_RECEIPT",
        "created_at": now(),
        "manifest_digest": manifest.get("manifest_digest"),
        "manifest_verify": v,
        "checks": checks,
        "all_ok": bool(v.get("ok") and all(checks.values())),
        "cross_point_activation": "OWNER_GATE_REQUIRED_NOT_TRIGGERED",
        "wave5_eval_set": "EXCLUDED_DEFERRED_TO_LATER_PHASE",
        "wave5_policy": "No Wave5 eval/pass^k/preamble/semantic-mutant work performed in this ticket.",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    write_json(EV / "TRANSITION-GUARD-RECEIPT.json", doc)
    return doc


def build_t08_freeze() -> dict[str, Any]:
    subject, count = full_scope._subject_from_root(AES)
    pre = {
        "schema_version": 1,
        "kind": "AES_P2_PRE_REVIEW_CLOSURE",
        "created_at": now(),
        "subject_digest": subject,
        "file_count": count,
        "p2_revision": "2026.12.29-p2-upgrade",
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    pre["closure_digest"] = canonical_digest(pre)
    pre_path = EV / "P2-PRE-REVIEW-CLOSURE.json"
    write_json(pre_path, pre)
    closure_body = {
        "schema_version": 1, "kind": "AES_P2_CLOSURE", "ok": True,
        "created_at": now(), "subject_digest": subject, "file_count": count,
        "p2_revision": "2026.12.29-p2-upgrade",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "note": "P2 additive closure; historical tags/ZIPs/evidence bytes untouched.",
    }
    closure_body["closure_digest"] = canonical_digest(closure_body)
    fr = trs.freeze_before_review(
        AES, subject_digest=subject, self_check_path=pre_path,
        freeze_path=EV / "P2-FREEZE-BEFORE-REVIEW.json",
        file_count=count, now=now())
    if not fr.get("ok"):
        raise RuntimeError("freeze failed: " + str(fr))
    closure_body["freeze_digest"] = fr["freeze_digest"]
    closure_body.pop("closure_digest")
    closure_body["closure_digest"] = canonical_digest(closure_body)
    write_json(EV / "P2-CLOSURE.json", closure_body)
    verify = trs.verify_freeze_binding(
        fr["freeze"], root=AES, current_subject_digest=subject,
        current_file_count=count)
    doc = {"pre_closure": pre, "freeze": fr["freeze"],
           "freeze_digest": fr["freeze_digest"], "verify": verify,
           "subject_digest": subject, "file_count": count}
    write_json(EV / "P2-FREEZE-VERIFY.json", doc)
    write_json(EV / "P2-SUBJECT.json", {
        "subject_digest": subject, "file_count": count,
        "freeze_digest": fr["freeze_digest"], "created_at": now(),
        "claim_ceiling": "TEST_ENV_ONLY",
    })
    # Refresh entry truth after the final closure/freeze/subject are written.
    et_doc = et.write_entry_truth(ROOT, overwrite=True)
    et_verify = et.verify_single_entry_truth(ROOT)
    write_json(EV / "ENTRY-TRUTH.json", {"doc": et_doc, "verify": et_verify})
    return doc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--session-rollout", default=None)
    ap.add_argument("--blocking-severity", default=None)
    ap.add_argument("--skip-installed-e2e", action="store_true")
    args = ap.parse_args(argv)
    EV.mkdir(parents=True, exist_ok=True)
    EX.mkdir(parents=True, exist_ok=True)
    build_t00()
    t01 = build_t01(args)
    t02 = build_t02()
    t03 = build_t03()
    t04 = build_t04()
    t05 = build_t05()
    if args.skip_installed_e2e:
        t06 = {"skipped_installed_e2e": True}
    else:
        t06 = build_t06()
    t07 = build_t07()
    freeze = build_t08_freeze()
    summary = {
        "ok": True,
        "kind": "AES_P2_ARTIFACT_BUILD_SUMMARY",
        "created_at": now(),
        "subject_digest": freeze["subject_digest"],
        "file_count": freeze["file_count"],
        "baseline_ok": t01["baseline"].get("ok"),
        "readonly_ok": t01["readonly"].get("ok"),
        "wave3_ok": all([
            t02["chore"]["zip_ok"], t02["chore"]["closeout_ok"],
            t02["chore"]["shipped_readme_refused"],
            t02["claims"]["unbound_marker_rejected"],
            t02["claims"]["forged_gate_acceptance_rejected"],
            t02["findings"]["exact_positive_ok"],
            t02["findings"]["dropped_finding_fails"],
            t02["findings"]["fake_proof_fails"],
        ]),
        "tuned_ok": t03["tuned"].get("ok"),
        "u1_bridge_acknowledged": bool(t04["bridge_channel"].get("bridge_acknowledged")),
        "u1_negatives_ok": all(x["ok"] for x in t04["safe_fetcher_negative_matrix"]),
        "lane_reduction_ok": bool(t05["measurement"].get("ok")),
        "transition_ok": t07["all_ok"],
    }
    write_json(EV / "ARTIFACT-BUILD-SUMMARY.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
