from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
CLI = PLUGIN_ROOT / "scripts" / "ckrs.py"


def run_cli(*args: str):
    proc = subprocess.run(
        [sys.executable, str(CLI), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        check=False)
    return proc, json.loads(proc.stdout)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest_obj(obj) -> str:
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    return sha(raw)


def direct_receipt(org: str, digest: str, url: str) -> dict:
    receipt = {
        "kind": "DirectU1GetReceipt",
        "issuer": "ckrs_u1_client",
        "receipt_id": f"u1-{org}-{digest[:8]}",
        "method": "GET", "credentials_sent": False, "write_allowed": False,
        "allowlist_verified": True, "public_ip_pinned": True,
        "redirect_private_blocked": True, "origin_verified": True,
        "original_url": url, "content_sha256": digest,
    }
    body = json.dumps(receipt, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")
    receipt["receipt_sha256"] = sha(body)
    return receipt


def source(sid: str, org: str, quality: str, *, acq="DIRECT_U1_GET",
           origin=True, operator_fed=False, mirror_of=None, **extra) -> dict:
    digest = sha(f"{sid}:{org}".encode())
    url = f"https://{org}/doc/{sid}"
    out = {
        "source_id": sid,
        "source_id_digest": digest,
        "url": url,
        "content_sha256": digest,
        "publisher": org,
        "source_quality": {"class": quality},
        "acquisition_class": acq,
        "origin_verified": origin,
        "operator_fed": operator_fed,
        "direct_transport_receipt": (
            direct_receipt(org, digest, url) if acq == "DIRECT_U1_GET" and origin else "ABSENT"),
        "locator": f"file:doc/{sid}.md:1",
        "retrieved_at": "2026-12-17T01:00:00Z",
    }
    if mirror_of:
        out["mirror_of"] = mirror_of
    out.update(extra)
    return out


def test_r5_evidence_operator_fed_and_quality_guards(tmp_path):
    fed = {
        "source_id": "fed1", "url": "https://openid.net/specs/oidc",
        "publisher": "openid.net", "operator_fed": True,
        "acquisition_class": "OPERATOR_FED_NOT_DIRECT_FETCH",
        "source_quality": {"class": "CURRENT_PRIMARY"},
        "locator": "platform:browser.search:1",
        "retrieved_at": "2026-12-17T01:00:00Z",
    }
    d1 = source("d1", "openid.net", "CURRENT_PRIMARY")
    d2 = source("d2", "iana.org", "INDEPENDENT_MEASUREMENT")
    case = {
        "policy_version": "r5", "sources": [fed, d1],
        "claims": [{
            "claim_id": "C-R1", "text": "confidential client SHOULD use nonce",
            "material": True, "jit_triggered": True,
            "claim_type": "normative",
            "support_refs": ["fed1", "d1"],
        }],
    }
    inp = tmp_path / "case.json"
    inp.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "out"
    proc, body = run_cli("evidence-r5-verify", "--input", str(inp), "--out", str(out))
    assert proc.returncode == 0, proc.stderr
    r = body["result"]
    claim = r["claims"][0]
    assert claim["disposition"] != "VERIFIED"
    assert "fed1" in claim["supplementary_unverified_refs"]
    assert any(x.startswith("OPERATOR_FED_EXCLUDED") for x in claim["reasons"])
    assert r["sources"][0]["acquisition_class"] == "OPERATOR_FED_NOT_DIRECT_FETCH"
    assert r["sources"][0]["origin_verified"] is False
    assert r["sources"][0]["direct_transport_receipt"] == "ABSENT"
    assert r["sources"][0]["capture_hash_basis"] == "PLATFORM_EXTRACTED_TEXT"
    assert (out / "r5-evidence-result.json").is_file()

    # Two independent organizations with valid direct receipts and quality
    # declarations verify; same-organization mirror collapses to one upstream.
    good = {"policy_version": "r5", "sources": [d1, d2],
            "claims": [{"claim_id": "C-R1B", "text": "verified claim",
                        "material": True, "jit_triggered": True,
                        "claim_type": "normative",
                        "support_refs": ["d1", "d2"]}],
            "telemetry": {"provenance": "HOST_TELEMETRY", "self_reported": False},
            "ledger_anchor": {"external_anchor": True, "anchor_proof": "tsa:1"}}
    inp2 = tmp_path / "good.json"
    inp2.write_text(json.dumps(good, ensure_ascii=False), encoding="utf-8")
    _, b2 = run_cli("evidence-r5-verify", "--input", str(inp2), "--out", str(tmp_path / "o2"))
    assert b2["result"]["claims"][0]["disposition"] == "VERIFIED"
    assert b2["result"]["claims"][0]["independent_support_count"] == 2
    assert b2["result"]["evidence_class_counts"]
    assert b2["result"]["ledger_anchor_state"] == "ANCHORED"

    mirror = source("d2m", "openid.net", "CURRENT_PRIMARY", mirror_of="d1")
    same_org = {"policy_version": "r5", "sources": [d1, mirror],
                "claims": good["claims"]}
    inp3 = tmp_path / "mirror.json"
    inp3.write_text(json.dumps(same_org, ensure_ascii=False), encoding="utf-8")
    _, b3 = run_cli("evidence-r5-verify", "--input", str(inp3), "--out", str(tmp_path / "o3"))
    assert b3["result"]["claims"][0]["disposition"] != "VERIFIED"

    # Undeclared/partial quality and unanchored formal gate fail closed.
    partial = source("p1", "openid.net", "CURRENT_PRIMARY",
                     source_quality={"class": "CURRENT_PRIMARY", "partial": True})
    case_p = {"policy_version": "r5", "sources": [partial, d2],
              "claims": good["claims"], "gate": True,
              "telemetry": {"provenance": "SELF_REPORTED", "self_reported": True}}
    inp4 = tmp_path / "partial.json"
    inp4.write_text(json.dumps(case_p, ensure_ascii=False), encoding="utf-8")
    _, b4 = run_cli("evidence-r5-verify", "--input", str(inp4), "--out", str(tmp_path / "o4"))
    r4 = b4["result"]
    assert r4["compliant"] is False
    assert "GATE_EXTERNAL_ANCHOR_REQUIRED" in r4["reasons"]
    assert "GATE_HOST_TELEMETRY_REQUIRED" in r4["reasons"]
    assert r4["claims"][0]["disposition"] in ("UNVERIFIED", "INSUFFICIENT")


def test_r5_formal_digest_relabel_and_deferred(tmp_path):
    d1 = source("d1", "openid.net", "CURRENT_PRIMARY")
    d2 = source("d2", "iana.org", "INDEPENDENT_MEASUREMENT")
    case = {
        "policy_version": "r5", "sources": [d1, d2],
        "claims": [
            {"claim_id": "low", "text": "low risk note", "material": False,
             "jit_triggered": False, "support_refs": ["d1"]},
            {"claim_id": "high", "text": "high risk claim", "material": True,
             "jit_triggered": True, "support_refs": ["d1", "d2"]},
        ],
        "telemetry": {"provenance": "HOST_TELEMETRY"},
        "ledger_anchor": {"external_anchor": True, "anchor_proof": "tsa:x"},
    }
    inp = tmp_path / "case.json"
    inp.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "out"
    _, body = run_cli("evidence-r5-verify", "--input", str(inp), "--out", str(out))
    r = body["result"]
    assert r["claims"][0]["disposition"] == "DEFERRED"
    assert r["claims"][1]["disposition"] == "VERIFIED"
    assert r["ledger_anchor_state"] == "ANCHORED"
    # Relabeling a source quality must invalidate the previously frozen digest.
    case["sources"][1]["source_quality"] = {"class": "COMPETITOR"}
    case["formal_digest"] = r["formal_digest"]
    inp_bad = tmp_path / "relabel.json"
    inp_bad.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    _, b2 = run_cli("evidence-r5-verify", "--input", str(inp_bad), "--out", str(tmp_path / "o2"))
    assert b2["result"]["compliant"] is False
    assert "FORMAL_DIGEST_MISMATCH_AFTER_RELABEL" in b2["result"]["reasons"]
    # Local hash-chain without external anchor is only UNANCHORED.
    case.pop("formal_digest")
    case["ledger_anchor"] = {"local_hash_chain": True}
    inp_un = tmp_path / "unanchored.json"
    inp_un.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    _, b3 = run_cli("evidence-r5-verify", "--input", str(inp_un), "--out", str(tmp_path / "o3"))
    assert b3["result"]["ledger_anchor_state"] == "UNANCHORED"


def test_r5_budget_tracks(tmp_path):
    def check(payload):
        p = tmp_path / "b.json"
        p.write_text(json.dumps(payload), encoding="utf-8")
        return run_cli("budget-track-check", "--input", str(p),
                       "--out", str(tmp_path / "bo"))
    # standard <=1.0 passes, >1.0 fails and cannot be called high without opt-in
    _, b = check({"usage": {"mean": 0.95, "p90": 0.98, "max": 1.0}})
    assert b["result"]["status"] == "PASS"
    _, b = check({"usage": {"mean": 1.01, "p90": 1.01, "max": 1.01}})
    assert b["result"]["status"] == "HOLD"
    _, b = check({"usage": {"mean": 1.9, "p90": 2.0, "max": 2.0},
                  "mode": "high_allowance", "opt_in": False,
                  "policy": {"budget_mode": "high"}})
    assert b["result"]["status"] == "HOLD"
    _, b = check({"usage": {"mean": 1.9, "p90": 2.0, "max": 2.0},
                  "mode": "high_allowance", "opt_in": True,
                  "policy": {"budget_mode": "high"}})
    assert b["result"]["status"] == "PASS"
    _, b = check({"usage": {"mean": 2.1, "p90": 2.0, "max": 2.1},
                  "mode": "high_allowance", "opt_in": True,
                  "policy": {"budget_mode": "high"}})
    assert b["result"]["status"] == "HOLD"
    assert "EXTENSION_AUTHORIZATION_REQUIRED_OVER_2_0X" in b["result"]["reasons"]
    _, b = check({"usage": {"mean": 2.1, "p90": 2.0, "max": 2.1},
                  "mode": "high_allowance", "opt_in": True,
                  "policy": {"budget_mode": "high",
                             "extension_authorization": {
                                 "approved_by": "Owner", "scope_ref": "r5",
                                 "ttl": "PT2H"}}})
    assert b["result"]["status"] == "PASS"
    _, b = check({"usage": {"mean": 3.1, "p90": 3.0, "max": 3.1},
                  "mode": "high_allowance", "opt_in": True,
                  "policy": {"budget_mode": "high"}})
    assert b["result"]["status"] == "HOLD"
    assert "HARD_LIMIT_3_0X_EXCEEDED" in b["result"]["reasons"]


def _eval_case(tmp_path, **overrides):
    raw = tmp_path / "raw" / "r1.json"
    raw.parent.mkdir(parents=True, exist_ok=True)
    raw.write_text('{"finding":"ok"}\n', encoding="utf-8")
    baseline = {"frozen": True, "tasks": 6, "version": "0.2.2",
                "metrics": {"accuracy": 46.5, "native_accuracy": 47.5}}
    baseline_digest = digest_obj({k: baseline.get(k)
                                  for k in ("metrics", "tasks", "version", "frozen")})
    target_core = {
        "baseline_digest": baseline_digest,
        "deficits": ["R1 completeness"],
        "required_improvements": [{"metric": "r1_completeness", "min_gain": 1.0}],
        "track_policy": "standard", "criteria": {"max_cost_ratio": 1.0},
    }
    target = dict(target_core, baseline_before_target=True,
                  target_digest=digest_obj(target_core))
    protocol = {
        "arms": ["native", "current", "upgrade"], "same_task_set": True,
        "tasks": 48, "strata": ["S1", "S2", "S3", "S4"], "repeats": 2,
        "upgrade_version": "0.3.0", "current_version": "0.2.2",
    }
    raw_sha = sha(raw.read_bytes())
    observations = {
        "matrix": {"cells_expected": 288, "cells_executed": 288,
                   "cells_complete": True},
        "raw_refs": [{"path": "raw/r1.json", "sha256": raw_sha}],
        "material_snapshots": [{"raw_ref": "raw/r1.json", "sha256": raw_sha}],
        "telemetry": {"provenance": "HOST_TELEMETRY", "self_reported": False},
        "cost": {"native_mean_cost": 10.0, "current_mean_cost": 12.0,
                 "upgrade_mean_cost": 11.0, "wall_seconds": 100.0,
                 "tokens": 5000, "usd": 1.25, "searches": 12, "opens": 6},
        "usage_ratios": {"mean": 0.95, "p90": 0.98, "max": 1.0},
        "quality": {"quality_not_degraded": True,
                    "correctness_non_inferior": True, "critical_errors": 0,
                    "traceability_ok": True},
        "required_improvement_results": {"r1_completeness": True},
        "judges": [{"judge": "blind-1", "raw_decision": "PASS"}],
    }
    case = {
        "baseline": baseline, "target": target, "protocol": protocol,
        "observations": observations,
        "evaluator_metrics": ["r1_completeness", "accuracy"],
        "raw_root": ".",
    }
    for path, value in overrides.items():
        cur = case
        parts = path.split(".")
        for part in parts[:-1]:
            cur = cur[part]
        cur[parts[-1]] = value
    inp = tmp_path / "eval.json"
    inp.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    return run_cli("research-eval-check", "--input", str(inp),
                   "--out", str(tmp_path / "out"))


def test_r5_research_eval_limited_and_effective(tmp_path):
    _, b = _eval_case(tmp_path, fixture=True)
    assert b["result"]["status"] == "ITERATION_TARGET_LIMITED_BASELINE"
    assert "NOT_FORMAL_48_TASK_MATRIX" in b["result"]["reasons"]
    _, b = _eval_case(tmp_path, test_env_only=True)
    assert b["result"]["status"] == "ITERATION_TARGET_LIMITED_BASELINE"
    _, b = _eval_case(tmp_path)
    assert b["result"]["status"] == "UPGRADE_EFFECTIVE"


def test_r5_research_eval_tamper_rejects(tmp_path):
    # Build a fresh directory each time because helper writes raw/input.
    for name, overrides, expected in [
        ("self_report", {"observations.telemetry": {
            "provenance": "SELF_REPORTED", "self_reported": True}},
         "HOST_TELEMETRY_REQUIRED_OR_SELF_REPORTED"),
        ("copied_arm", {"protocol.upgrade_copied_current": True},
         "UPGRADE_ARM_NOT_INDEPENDENT"),
        ("zero_cost", {"observations.cost.upgrade_mean_cost": 0},
         "COST_FIELD_MISSING_OR_NONPOSITIVE:upgrade_mean_cost"),
    ]:
        d = tmp_path / name
        d.mkdir()
        _, b = _eval_case(d, **overrides)
        assert b["result"]["status"] != "UPGRADE_EFFECTIVE"
        assert any(expected in r for r in b["result"]["reasons"]), b["result"]


def test_r5_operator_fed_intake_and_budget_defaults(tmp_path):
    inp = tmp_path / "fed.json"
    inp.write_text(json.dumps({
        "url": "https://openid.net/specs/openid-connect-core-1_0.html",
        "declared_url": "https://openid.net/specs/openid-connect-core-1_0.html",
        "publisher": "openid.net",
        "locator": "platform:browser.search:1",
        "source_tool": "browser.search",
        "retrieved_at": "2026-12-17T01:00:00Z",
        "operator_statement": "platform returned snippet",
        "text_sha256": sha(b"platform snippet"),
        "acquisition_class": "DIRECT_U1_GET",
        "origin_verified": True,
        "direct_transport_receipt": {"kind": "DirectU1GetReceipt"},
    }), encoding="utf-8")
    _, b = run_cli("operator-fed-intake", "--input", str(inp),
                   "--out", str(tmp_path / "o"))
    rec = b["result"]["record"]
    assert rec["acquisition_class"] == "OPERATOR_FED_NOT_DIRECT_FETCH"
    assert rec["transport_state"] == "NOT_APPLIED_OPERATOR_FED"
    assert rec["origin_verified"] is False
    assert rec["direct_transport_receipt"] == "ABSENT"
    assert rec["counts_as_independent"] is False
    assert rec["evidence_class"] == "OPERATOR_FED_UNVERIFIED_SUPPLEMENT"

    # Default budget ledger is available (adaptive soft budget), not zero/exhausted.
    ledger = tmp_path / "budget.json"
    _, b = run_cli("budget", "--file", str(ledger), "--readback")
    cats = b["ledger"]["categories"]
    assert all(cats[k]["limit"] > 0 for k in cats)
    assert all(cats[k]["state"] == "AVAILABLE" for k in cats)
    assert b["ledger"]["paid_effects_allowed"] is False


def test_r5_p1_same_org_subdomains_and_forged_receipts_rejected(tmp_path):
    d1 = source("d1", "openid.net", "CURRENT_PRIMARY")
    d2 = source("d2", "specs.openid.net", "INDEPENDENT_MEASUREMENT")
    case = {"policy_version": "r5", "sources": [d1, d2],
            "claims": [{"claim_id": "c1", "text": "claim",
                        "material": True, "jit_triggered": True,
                        "support_refs": ["d1", "d2"]}]}
    p = tmp_path / "sub.json"
    p.write_text(json.dumps(case), encoding="utf-8")
    _, b = run_cli("evidence-r5-verify", "--input", str(p),
                   "--out", str(tmp_path / "o1"))
    assert b["result"]["claims"][0]["disposition"] != "VERIFIED"
    assert b["result"]["claims"][0]["independent_support_count"] == 1

    fake = dict(d1)
    fake["source_id"] = "fake1"
    fake["direct_transport_receipt"] = {
        "kind": "DirectU1GetReceipt", "receipt_id": "x", "issuer": "ckrs_u1_client",
        "method": "GET", "credentials_sent": False, "write_allowed": False,
        "allowlist_verified": True, "public_ip_pinned": True,
        "redirect_private_blocked": True, "origin_verified": True,
        "original_url": d1["url"], "content_sha256": d1["content_sha256"],
        "receipt_sha256": "deadbeef",
    }
    case2 = {"policy_version": "r5", "sources": [fake, d2],
             "claims": [{"claim_id": "c2", "text": "claim",
                         "material": True, "jit_triggered": True,
                         "support_refs": ["fake1", "d2"]}]}
    p2 = tmp_path / "fake.json"
    p2.write_text(json.dumps(case2), encoding="utf-8")
    _, b2 = run_cli("evidence-r5-verify", "--input", str(p2),
                    "--out", str(tmp_path / "o2"))
    assert b2["result"]["claims"][0]["disposition"] != "VERIFIED"
    assert any("DIRECT_RECEIPT_REQUIRED" in r for r in b2["result"]["reasons"])


def test_r5_p1_cache_cannot_override_deferred_or_single_source(tmp_path):
    d1 = source("d1", "openid.net", "CURRENT_PRIMARY")
    base_claim = {"claim_id": "c1", "text": "single", "material": True,
                  "jit_triggered": True, "support_refs": ["d1"]}
    # Forge a cache object carrying only the old two fields.
    forged = dict(base_claim, cached_verification={
        "status": "VERIFIED", "claim_digest": digest_obj({
            "claim_id": "c1", "text": "single", "claim_type": None}),
        "policy_version": "r5", "age_seconds": 0, "ttl_seconds": 9999})
    case = {"policy_version": "r5", "sources": [d1], "claims": [forged]}
    p = tmp_path / "cache.json"
    p.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    _, b = run_cli("evidence-r5-verify", "--input", str(p),
                   "--out", str(tmp_path / "o"))
    r = b["result"]["claims"][0]
    assert r["disposition"] != "VERIFIED"
    assert r["cache_hit"] is False
    assert b["result"]["compliant"] is False
    # A non-triggered claim remains DEFERRED even with a forged cache hit.
    deferred = {"claim_id": "c2", "text": "deferred", "material": True,
                "jit_triggered": False, "support_refs": [],
                "cached_verification": {
                    "status": "VERIFIED",
                    "claim_digest": digest_obj({
                        "claim_id": "c2", "text": "deferred",
                        "claim_type": None}),
                    "policy_version": "r5", "age_seconds": 0,
                    "ttl_seconds": 9999}}
    p2 = tmp_path / "cache2.json"
    p2.write_text(json.dumps({"policy_version": "r5", "sources": [d1],
                              "claims": [deferred]}), encoding="utf-8")
    _, b2 = run_cli("evidence-r5-verify", "--input", str(p2),
                    "--out", str(tmp_path / "o2"))
    assert b2["result"]["claims"][0]["disposition"] == "DEFERRED"
    assert b2["result"]["compliant"] is False


def test_r5_p1_eval_digest_freeze_and_p2_cost_snapshot_guards(tmp_path):
    for name, overrides, expected in [
        ("baseline_bad", {"target.baseline_digest": "0" * 64},
         "BASELINE_DIGEST_MISMATCH"),
        ("target_bad", {"target.target_digest": "0" * 64},
         "TARGET_DIGEST_MISMATCH"),
        ("missing_wall", {"observations.cost": {
            "native_mean_cost": 10, "current_mean_cost": 12,
            "upgrade_mean_cost": 11, "tokens": 100, "usd": 0.1,
            "searches": 2, "opens": 1}},
         "COST_FIELD_MISSING_OR_NONPOSITIVE:wall_seconds"),
        ("bad_snapshot", {"observations.material_snapshots": [
            {"raw_ref": "raw/missing.json", "sha256": "0" * 64}]},
         "MATERIAL_SNAPSHOT_NOT_BOUND_TO_VERIFIED_RAW_REF"),
    ]:
        d = tmp_path / name
        d.mkdir()
        _, b = _eval_case(d, **overrides)
        assert b["result"]["status"] != "UPGRADE_EFFECTIVE"
        assert expected in b["result"]["reasons"], (name, b["result"])


def test_r5_p2_missing_budget_usage_and_operator_fields(tmp_path):
    p = tmp_path / "b.json"
    p.write_text(json.dumps({"usage": {}}), encoding="utf-8")
    _, b = run_cli("budget-track-check", "--input", str(p),
                   "--out", str(tmp_path / "bo"))
    assert b["result"]["status"] == "HOLD"
    assert any("COST_USAGE_MISSING_OR_NONPOSITIVE" in r
               for r in b["result"]["reasons"])

    inp = tmp_path / "fed-missing.json"
    inp.write_text(json.dumps({"url": "https://openid.net/x",
                               "publisher": "openid.net"}), encoding="utf-8")
    _, b = run_cli("operator-fed-intake", "--input", str(inp),
                   "--out", str(tmp_path / "fo"))
    assert b["result"]["status"] == "HOLD"
    assert any("OPERATOR_FED_FIELD_MISSING:source_tool" in e
               for e in b["result"]["errors"])
