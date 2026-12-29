import json
import subprocess
from pathlib import Path

import pytest

from aes.p2 import item_subject as IS
from aes.p2 import p1_wiring as W
from aes.p2 import circuit_breaker as CB
from aes.r21.common import R21Error, canonical_digest, seal, sha256_file
from aes.r23 import trust_anchors as TA

AES_ROOT = Path(__file__).resolve().parents[1]


def _git(root: Path, *args: str) -> str:
    cp = subprocess.run(
        ["git", "-c", f"safe.directory={root.resolve()}", "-C", str(root), *args],
        capture_output=True, text=True, encoding="utf-8")
    assert cp.returncode == 0, cp.stderr
    return cp.stdout


def _mini_repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "src" / "pkg").mkdir(parents=True)
    (root / "tests").mkdir()
    (root / "docs" / "prose").mkdir(parents=True)
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "t@example.invalid")
    _git(root, "config", "user.name", "t")
    (root / "src" / "pkg" / "a.py").write_text("VALUE = 1\n", encoding="utf-8")
    (root / "src" / "pkg" / "b.py").write_text("from pkg import a\n", encoding="utf-8")
    (root / "tests" / "test_a.py").write_text(
        "from pkg import a\n\ndef test_a(): assert a.VALUE == 1\n", encoding="utf-8")
    (root / "docs" / "prose" / "note.md").write_text("doc\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    return root


def test_receipt_cache_subject_bound_reuse_and_stale_reject(tmp_path):
    calls = {"n": 0}
    subject = "a" * 64
    oracle = "b" * 64
    scope = "c" * 64
    policy = "d" * 64

    def runner():
        calls["n"] += 1
        return seal({
            "kind": "AES_P2_TEST_RECEIPT", "verdict": "PASS",
            "subject_digest": subject, "oracle_digest": oracle,
            "scope_digest": scope, "claim_ceiling": "TEST_ENV_ONLY",
        }, digest_key="receipt_digest")

    first = W.receipt_cache_get_or_run(
        tmp_path / "cache", check_id="wire-1", subject_digest=subject,
        oracle_digest=oracle, scope_digest=scope, policy_digest=policy, runner=runner)
    second = W.receipt_cache_get_or_run(
        tmp_path / "cache", check_id="wire-1", subject_digest=subject,
        oracle_digest=oracle, scope_digest=scope, policy_digest=policy, runner=runner)
    assert first["cache_hit"] is False and calls["n"] == 1
    assert second["cache_hit"] is True and calls["n"] == 1
    assert second["ok"] is True
    # A differing subject cannot reuse the old cache entry.
    other = W.receipt_cache_get_or_run(
        tmp_path / "cache", check_id="wire-1", subject_digest="e" * 64,
        oracle_digest=oracle, scope_digest=scope, policy_digest=policy, runner=runner)
    assert other["cache_hit"] is False and calls["n"] == 2
    stale = W.receipt_cache_get_or_run(
        tmp_path / "cache", check_id="wire-1", subject_digest=subject,
        oracle_digest=oracle, scope_digest=scope, policy_digest=policy,
        runner=runner, stale_subject_digest="0" * 64)
    assert stale["stale_subject_rejected"] is True and stale["ok"] is False
    # Stale/tampered/skip receipts are rejected by the verifier.
    good = second["receipt"]
    assert W.verify_subject_bound_receipt(
        good, subject_digest=subject, oracle_digest=oracle, scope_digest=scope) == []
    old = dict(good, subject_digest="f" * 64)
    assert "OLD_SUBJECT_RECEIPT_REJECTED" in W.verify_subject_bound_receipt(
        old, subject_digest=subject, oracle_digest=oracle, scope_digest=scope)
    tampered = dict(good, verdict="PASS")
    tampered["claim_ceiling"] = "PUBLIC_RELEASE"
    assert "RECEIPT_TAMPERED_OR_UNSEALED" in W.verify_subject_bound_receipt(
        tampered, subject_digest=subject, oracle_digest=oracle, scope_digest=scope)
    skipped = seal(dict(good, status="SKIPPED"), digest_key="receipt_digest")
    assert "RECEIPT_NOT_PASS_OR_SKIPPED" in W.verify_subject_bound_receipt(
        skipped, subject_digest=subject, oracle_digest=oracle, scope_digest=scope)


def test_invalidation_closure_and_two_stage_gate(tmp_path, monkeypatch):
    root = _mini_repo(tmp_path)
    anchor_dir = tmp_path / "anchors"
    _write_sealed_baseline(root, anchor_dir)
    monkeypatch.setattr(TA, "ANCHORS_DIR", anchor_dir)
    closure = W.invalidation_closure(root, ["src/pkg/a.py"])
    assert "src/pkg/a.py" in closure["affected_paths"]
    assert "src/pkg/b.py" in closure["affected_paths"]
    assert closure["affected_tests"] == ["tests/test_a.py"]
    assert closure["force_full"] is False
    (root / "src" / "pkg" / "a.py").write_text(
        "import importlib\nVALUE = 1\ndef f(x): return importlib.import_module(x)\n",
        encoding="utf-8")
    closure2 = W.invalidation_closure(root, ["src/pkg/a.py"])
    assert closure2["force_full"] is True
    # Two-stage gate recomputes: doc-only => LIGHT, code => FULL; caller claim ignored.
    (root / "src" / "pkg" / "a.py").write_text("VALUE = 1\n", encoding="utf-8")
    (root / "docs" / "prose" / "note.md").write_text("doc changed\n", encoding="utf-8")
    light = W.two_stage_gate(
        root, base_ref="HEAD", subject_digest="a" * 64, oracle_digest="b" * 64,
        scope_digest="c" * 64, light_runner=lambda p: {"ok": True})
    assert light["ok"] is True and light["mode"] == "LIGHT"
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "doc")
    (root / "src" / "pkg" / "a.py").write_text("VALUE = 2\n", encoding="utf-8")
    full = W.two_stage_gate(
        root, base_ref="HEAD", subject_digest="a" * 64, oracle_digest="b" * 64,
        scope_digest="c" * 64, full_runner=lambda p: {"ok": True},
        caller_claim={"routing_tier": "LIGHT"})
    assert full["mode"] == "FULL"
    assert full["caller_claim_ignored"] == "LIGHT"
    assert full["ok"] is False
    assert any("CALLER_TIER_IGNORED" in e for e in full["errors"])
    missing_runner = W.two_stage_gate(
        root, base_ref="HEAD", subject_digest="a" * 64, oracle_digest="b" * 64,
        scope_digest="c" * 64)
    assert missing_runner["ok"] is False
    assert "FULL_RUNNER_REQUIRED" in missing_runner["errors"]


def test_two_stage_gate_anchors_base_ref_to_sealed_baseline(tmp_path, monkeypatch):
    root = _mini_repo(tmp_path)
    anchor_dir = tmp_path / "anchors"
    _write_sealed_baseline(root, anchor_dir)
    monkeypatch.setattr(TA, "ANCHORS_DIR", anchor_dir)
    (root / "src/pkg/a.py").write_text("VALUE = 77\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "code change")
    res = W.two_stage_gate(
        root, base_ref="HEAD", subject_digest="a" * 64, oracle_digest="b" * 64,
        scope_digest="c" * 64, full_runner=lambda p: {"ok": True})
    assert res["mode"] == "FULL"
    assert res["base_ref_source"] == "SEALED_TOUCH_BASELINE_PIN"
    assert res["caller_base_ref_ignored"] == "HEAD"
    assert res["ok"] is True
    # A tampered external trust anchor fails closed (no LIGHT bypass).
    TA.write_pinned_json("touch-surface-baseline.json", {
        "schema_version": 1, "kind": "AES_PEV3_TOUCH_SURFACE_TRUSTED_BASELINE",
        "baseline_ref": "HEAD", "baseline_commit": "0" * 40,
        "baseline_tree_digest": "", "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }, anchor_dir=anchor_dir)
    bad = W.two_stage_gate(
        root, base_ref="HEAD", subject_digest="a" * 64, oracle_digest="b" * 64,
        scope_digest="c" * 64, full_runner=lambda p: {"ok": True})
    assert bad["ok"] is False
    assert any("SEALED_TOUCH_BASELINE" in e for e in bad["errors"])


def test_wave2_closed_schema_family_breaker_floor_and_fuzz(tmp_path):
    schema = {
        "type": "object", "additionalProperties": False,
        "required": ["id", "severity"],
        "properties": {"id": {"type": "string"}, "severity": {"type": "string"}},
    }
    assert W.closed_schema_gate(schema, {"id": "x", "severity": "ADVISORY"})["ok"] is True
    assert W.closed_schema_gate(
        schema, {"id": "x", "severity": "ADVISORY", "extra": 1})["ok"] is False
    style = {
        "id": "A1", "class": "style", "severity": "ERROR",
        "validity": "VERIFIED", "evidence_ref": "evidence/a.txt",
        "invariant_id": "INV-A", "rule_id": "RULE-A",
        "downgrade_to": "ADVISORY", "reason_code": "WORDING_ONLY",
        "reviewer": "reviewer-1",
    }
    work_order = tmp_path / "work-order"
    r = W.wave2_review_gate(
        [style], work_order_dir=work_order, work_order_id="WO-P2",
        round_id="ADV-1", fuzz_cases=12)
    assert r["ok"] is True and r["evaluations"][0]["disposition"] == "ADVISORY"
    # A legacy in-memory family-state path cannot silently serve as the gate.
    legacy = W.wave2_review_gate(
        [style], family_state_path=tmp_path / "legacy.json", fuzz_cases=2)
    assert "LEGACY_IN_MEMORY_FAMILY_STATE_NOT_ENFORCED" in legacy["errors"]
    # Protected/security floor cannot be downgraded.  Three blocking rounds
    # trip the persistent breaker; the second round alone does not.
    sec = dict(
        style, id="SEC1", **{"class": "security"}, blocking_id="B-P2",
        control_point="p2.unit-test", failure_mode="FAIL_OPEN",
        mechanism_root_cause_named=False)
    f1 = W.wave2_review_gate(
        [sec], work_order_dir=work_order, work_order_id="WO-P2",
        round_id="SEC-1", repair_kind_before="INITIAL", fuzz_cases=4)
    assert f1["ok"] is False and f1["evaluations"][0]["blocking"] is True
    f2 = W.wave2_review_gate(
        [sec], work_order_dir=work_order, work_order_id="WO-P2",
        round_id="SEC-2", repair_kind_before="INSTANCE", fuzz_cases=4)
    assert f2["breaker"]["ok"] is True
    assert f2["breaker"]["blocking_rounds"]["B-P2"] == 2
    f3 = W.wave2_review_gate(
        [sec], work_order_dir=work_order, work_order_id="WO-P2",
        round_id="SEC-3", repair_kind_before="INSTANCE", fuzz_cases=4)
    assert f3["breaker"]["blocking_rounds"]["B-P2"] == 3
    denied = CB.admit_repair(
        work_order, blocking_id="B-P2", finding=sec,
        strategy_class="INSTANCE", action_id="unit-admit")
    assert denied["allowed"] is False
    assert denied["code"] == "CIRCUIT_BREAKER_TRIPPED"
    assert CB.REASON_SAME_BLOCKING_GE_3 in denied["reasons"]
    # Deterministic fuzz finds seeded mutant counterexample.
    fz = W.wave2_review_gate(
        [], work_order_dir=work_order, work_order_id="WO-P2",
        round_id="FUZZ-ONLY", fuzz_cases=16, fuzz_seed=20261227,
        fuzz_target="manifest_paths_mutant")
    assert fz["fuzz"]["unique_counterexamples"] > 0
    assert "FUZZ_COUNTEREXAMPLES_FOUND" in fz["errors"]


def test_budget_ledger_reserve_charge_cross_run_and_overrun(tmp_path):
    db = tmp_path / "budget.sqlite3"
    with W.BudgetGate(AES_ROOT, db) as bg:
        r1 = bg.begin(mission_id="M-ROOT", unit="tool_calls", amount=10,
                      charge_id="c1", now=1.0)
        assert r1["allowed"] is True and r1["state"] == "RESERVED"
        dup = bg.begin(mission_id="M-ROOT", unit="tool_calls", amount=10,
                       charge_id="c1", now=1.5)
        assert dup["idempotent"] is True
        ch = bg.finish("c1", 9, now=2.0)
        assert ch["state"] == "CHARGED"
        dup_ch = bg.finish("c1", 9, now=2.5)
        assert dup_ch["idempotent"] is True
        # A huge single request over the calibrated cap is held before effect.
        over = bg.begin(mission_id="M-ROOT", unit="tool_calls",
                        amount=10 ** 9, charge_id="c-over", now=3.0)
        assert over.get("overrun") is True
        assert over.get("further_side_effects_allowed") is False
        assert over.get("exception_class") == "BUDGET_OVERRUN"
    # A second process/connection sharing the state DB still sees the overrun.
    with W.BudgetGate(AES_ROOT, db) as bg2:
        blocked = bg2.begin(mission_id="M-CHILD", unit="tool_calls", amount=1,
                            charge_id="c2", parent_mission_id="M-ROOT", now=4.0)
        assert blocked.get("overrun") is True
        assert blocked.get("further_side_effects_allowed") is False


def _write_verifier_context(root: Path) -> dict:
    (root / "core").mkdir(exist_ok=True)
    ctx = IS.build_verifier_context_doc()
    ctx_p = root / IS.VERIFIER_CONTEXT_REL
    ctx_p.write_text(json.dumps(ctx, ensure_ascii=False, indent=2) + "\n",
                     encoding="utf-8", newline="\n")
    pin_p = root / IS.VERIFIER_PIN_REL
    pin_doc = json.loads(pin_p.read_text(encoding="utf-8-sig")) if pin_p.is_file() else {}
    pin_doc.update({
        "schema_version": 1, "kind": "AES_P2_DELIVERY_PIN",
        "verifier_context_sha256": sha256_file(ctx_p),
    })
    pin_p.write_text(json.dumps(pin_doc, indent=2) + "\n", encoding="utf-8", newline="\n")
    return ctx


def _write_sealed_baseline(root: Path, anchor_dir: Path) -> None:
    head = _git(root, "rev-parse", "HEAD").strip()
    TA.write_pinned_json("touch-surface-baseline.json", {
        "schema_version": 1, "kind": "AES_PEV3_TOUCH_SURFACE_TRUSTED_BASELINE",
        "baseline_ref": head, "baseline_commit": head,
        "baseline_tree_digest": "",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
    }, anchor_dir=anchor_dir)


def test_item_subject_dag_invalidation_and_protected_verifier_recompute(tmp_path):
    root = _mini_repo(tmp_path)
    ctx = _write_verifier_context(root)
    dag1 = IS.build_item_subject_dag(root)
    assert dag1["items"]["src/pkg/a.py"]["item_subject_digest"]
    assert "src/pkg/b.py" in dag1["items"]["src/pkg/a.py"]["deps"] or \
        "src/pkg/b.py" in dag1["items"]
    dag1["verdicts"] = {"src/pkg/a.py": "PASS", "src/pkg/b.py": "PASS",
                        "tests/test_a.py": "PASS"}
    # Protected verifier context provides the identity; no caller principals.
    rec = IS.make_verifier_item_receipt("src/pkg/a.py", root=root)
    assert rec["verifier_principal"] == ctx["verifier_principal"]
    assert rec["author_principal"] == ctx["author_principal"]
    assert rec["verifier_principal"] != rec["author_principal"]
    good = IS.verify_item_verifier_receipt(
        rec, root=root, expected_item_id="src/pkg/a.py", current_dag=dag1)
    assert good["ok"] is True, good["errors"]
    assert good["recomputed_item_subject_digest"] == rec["item_subject_digest"]
    # Old caller-asserted recomputed/principal arguments are no longer accepted.
    with pytest.raises(TypeError):
        IS.make_verifier_item_receipt(  # type: ignore[call-arg]
            "src/pkg/a.py", root=root, item_subject_digest="a" * 64,
            verifier_principal="verifier-1", recomputed=True)
    # Forged PASS receipt with caller-chosen verifier principal + recomputed=True.
    forged = dict(rec)
    forged["verifier_principal"] = "caller-verifier"
    forged["recomputed_from_raw"] = True
    forged.pop("receipt_digest")
    forged["receipt_digest"] = canonical_digest(forged)
    forged_res = IS.verify_item_verifier_receipt(forged, root=root)
    assert forged_res["ok"] is False
    assert any("VERIFIER_IDENTITY_MISMATCH" in e for e in forged_res["errors"])
    # A forged receipt carrying the expected verifier principal but no valid
    # verifier signature is rejected (authentication, not string equality).
    unsigned = {k: v for k, v in rec.items()
                if k not in ("signature", "signature_algorithm",
                             "signature_key_id", "receipt_digest")}
    unsigned["receipt_digest"] = canonical_digest(unsigned)
    unsigned_res = IS.verify_item_verifier_receipt(unsigned, root=root)
    assert unsigned_res["ok"] is False
    assert "ITEM_RECEIPT_VERIFIER_SIGNATURE_INVALID" in unsigned_res["errors"]
    # Self-sealed same-principal receipt is rejected.
    same = dict(rec)
    same["verifier_principal"] = same["author_principal"]
    same.pop("receipt_digest")
    same["receipt_digest"] = canonical_digest(same)
    same_res = IS.verify_item_verifier_receipt(same, root=root)
    assert same_res["ok"] is False and "MAKER_CHECKER_SAME_PRINCIPAL" in same_res["errors"]
    # Unverified caller-made receipt with fabricated item subject is rejected.
    caller_made = {
        "schema_version": 1, "kind": "AES_P2_ITEM_VERIFIER_RECEIPT",
        "item_id": "src/pkg/a.py", "item_subject_digest": "a" * 64,
        "artifact_sha256": "b" * 64, "deps": [], "oracle_digest": "",
        "policy_digest": "", "dag_digest": "c" * 64,
        "verifier_principal": "verifier-1", "verifier_key_id": "k1",
        "author_principal": "aes-main", "context_digest": "d" * 64,
        "context_sha256": "e" * 64, "verdict": "PASS",
        "recomputed_from_raw": True, "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    caller_made["receipt_digest"] = canonical_digest(caller_made)
    cm_res = IS.verify_item_verifier_receipt(caller_made, root=root)
    assert cm_res["ok"] is False
    # Mutating the raw file makes the prior receipt stale and rejected.
    (root / "src" / "pkg" / "a.py").write_text("VALUE = 2\n", encoding="utf-8")
    stale = IS.verify_item_verifier_receipt(rec, root=root)
    assert stale["ok"] is False
    assert any("ITEM_SUBJECT_STALE_OR_MISMATCH" in e for e in stale["errors"])
    dag2 = IS.build_item_subject_dag(root)
    inv = IS.invalidate_items(dag1, dag2)
    assert "src/pkg/a.py" in inv["invalidated_items"]
    assert "src/pkg/b.py" in inv["invalidated_items"]
    assert inv["stale_old_verdicts"]
    assert inv["old_verdicts_rejected"] >= 2
    # Dynamic import forces full invalidation.
    (root / "src" / "pkg" / "b.py").write_text(
        "import importlib\nfrom pkg import a\nx = importlib.import_module('x')\n",
        encoding="utf-8")
    dag3 = IS.build_item_subject_dag(root)
    full = IS.invalidate_items(dag2, dag3)
    assert full["force_full"] is True
