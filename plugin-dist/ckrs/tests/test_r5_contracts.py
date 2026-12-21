from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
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


def aligned(source_id: str = "d1", quote: str = "verified claim quote") -> dict:
    return {
        "status": "ALIGNED", "aligned": True,
        "source_id": source_id, "quote": quote,
    }


def direct_receipt(org: str, digest: str, url: str, raw_ref: str) -> dict:
    receipt = {
        "kind": "DirectU1GetReceipt",
        "issuer": "ckrs_u1_client",
        "receipt_id": f"u1-{org}-{digest[:8]}",
        "method": "GET", "credentials_sent": False, "write_allowed": False,
        "allowlist_verified": True, "public_ip_pinned": True,
        "redirect_private_blocked": True, "origin_verified": True,
        "original_url": url, "content_sha256": digest,
        "raw_ref": raw_ref, "raw_sha256": digest,
    }
    body = json.dumps(receipt, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")
    receipt["receipt_sha256"] = sha(body)
    return receipt


def source(sid: str, org: str, quality: str, base_dir: Path | None = None, *,
           acq="DIRECT_U1_GET", origin=True, operator_fed=False,
           mirror_of=None, **extra) -> dict:
    content = f"{sid}:{org}".encode()
    digest = sha(content)
    url = f"https://{org}/doc/{sid}"
    raw_ref = f"raw-src/{sid}.txt"
    if base_dir is not None:
        (base_dir / "raw-src").mkdir(parents=True, exist_ok=True)
        (base_dir / raw_ref).write_bytes(content)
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
            direct_receipt(org, digest, url, raw_ref)
            if acq == "DIRECT_U1_GET" and origin and base_dir is not None
            else "ABSENT"),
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
    d1 = source("d1", "openid.net", "CURRENT_PRIMARY", tmp_path)
    d2 = source("d2", "iana.org", "INDEPENDENT_MEASUREMENT", tmp_path)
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
    proc, body = run_cli("evidence-r5-verify", "--input", str(inp), "--raw-root", str(tmp_path), "--out", str(out))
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
                        "support_refs": ["d1", "d2"],
                        "semantic_alignment": aligned()}],
            "telemetry": {"provenance": "HOST_TELEMETRY", "self_reported": False},
            "ledger_anchor": {"external_anchor": True, "anchor_proof": "tsa:1"}}
    inp2 = tmp_path / "good.json"
    inp2.write_text(json.dumps(good, ensure_ascii=False), encoding="utf-8")
    _, b2 = run_cli("evidence-r5-verify", "--input", str(inp2), "--raw-root", str(tmp_path), "--out", str(tmp_path / "o2"))
    assert b2["result"]["claims"][0]["disposition"] == "VERIFIED"
    assert b2["result"]["claims"][0]["independent_support_count"] == 2
    assert b2["result"]["evidence_class_counts"]
    assert b2["result"]["ledger_anchor_state"] == "ANCHORED"

    mirror = source("d2m", "openid.net", "CURRENT_PRIMARY", tmp_path, mirror_of="d1")
    same_org = {"policy_version": "r5", "sources": [d1, mirror],
                "claims": good["claims"]}
    inp3 = tmp_path / "mirror.json"
    inp3.write_text(json.dumps(same_org, ensure_ascii=False), encoding="utf-8")
    _, b3 = run_cli("evidence-r5-verify", "--input", str(inp3), "--raw-root", str(tmp_path), "--out", str(tmp_path / "o3"))
    assert b3["result"]["claims"][0]["disposition"] != "VERIFIED"

    # Undeclared/partial quality and unanchored formal gate fail closed.
    partial = source("p1", "openid.net", "CURRENT_PRIMARY", tmp_path,
                     source_quality={"class": "CURRENT_PRIMARY", "partial": True})
    case_p = {"policy_version": "r5", "sources": [partial, d2],
              "claims": good["claims"], "gate": True,
              "telemetry": {"provenance": "SELF_REPORTED", "self_reported": True}}
    inp4 = tmp_path / "partial.json"
    inp4.write_text(json.dumps(case_p, ensure_ascii=False), encoding="utf-8")
    _, b4 = run_cli("evidence-r5-verify", "--input", str(inp4), "--raw-root", str(tmp_path), "--out", str(tmp_path / "o4"))
    r4 = b4["result"]
    assert r4["compliant"] is False
    assert "GATE_EXTERNAL_ANCHOR_REQUIRED" in r4["reasons"]
    assert "GATE_HOST_TELEMETRY_REQUIRED" in r4["reasons"]
    assert r4["claims"][0]["disposition"] in ("UNVERIFIED", "INSUFFICIENT")


def test_r5_formal_digest_relabel_and_deferred(tmp_path):
    d1 = source("d1", "openid.net", "CURRENT_PRIMARY", tmp_path)
    d2 = source("d2", "iana.org", "INDEPENDENT_MEASUREMENT", tmp_path)
    case = {
        "policy_version": "r5", "sources": [d1, d2],
        "claims": [
            {"claim_id": "low", "text": "low risk note", "material": False,
             "jit_triggered": False, "support_refs": ["d1"]},
            {"claim_id": "high", "text": "high risk claim", "material": True,
             "jit_triggered": True, "support_refs": ["d1", "d2"],
             "semantic_alignment": aligned()},
        ],
        "telemetry": {"provenance": "HOST_TELEMETRY"},
        "ledger_anchor": {"external_anchor": True, "anchor_proof": "tsa:x"},
    }
    inp = tmp_path / "case.json"
    inp.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "out"
    _, body = run_cli("evidence-r5-verify", "--input", str(inp), "--raw-root", str(tmp_path), "--out", str(out))
    r = body["result"]
    assert r["claims"][0]["disposition"] == "DEFERRED"
    assert r["claims"][1]["disposition"] == "VERIFIED"
    assert r["ledger_anchor_state"] == "ANCHORED"
    # Relabeling a source quality must invalidate the previously frozen digest.
    case["sources"][1]["source_quality"] = {"class": "COMPETITOR"}
    case["formal_digest"] = r["formal_digest"]
    inp_bad = tmp_path / "relabel.json"
    inp_bad.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    _, b2 = run_cli("evidence-r5-verify", "--input", str(inp_bad), "--raw-root", str(tmp_path), "--out", str(tmp_path / "o2"))
    assert b2["result"]["compliant"] is False
    assert "FORMAL_DIGEST_MISMATCH_AFTER_RELABEL" in b2["result"]["reasons"]
    # Local hash-chain without external anchor is only UNANCHORED.
    case.pop("formal_digest")
    case["ledger_anchor"] = {"local_hash_chain": True}
    inp_un = tmp_path / "unanchored.json"
    inp_un.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    _, b3 = run_cli("evidence-r5-verify", "--input", str(inp_un), "--raw-root", str(tmp_path), "--out", str(tmp_path / "o3"))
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
                  "scope_ref": "r5",
                  "mode": "high_allowance", "opt_in": True,
                  "policy": {"budget_mode": "high",
                             "extension_authorization": {
                                 "approved_by": "Owner", "scope_ref": "r5",
                                 "ttl": "PT2H",
                                 "approval_id": "owner-approval:r5:test",
                                 "approval_provenance": "OWNER_APPROVAL",
                                 "approval_ref": "a" * 64,
                                 "expires_at": "2099-01-01T00:00:00+00:00"}}})
    assert b["result"]["status"] == "PASS"
    _, b = check({"usage": {"mean": 2.1, "p90": 2.0, "max": 2.1},
                  "scope_ref": "r5",
                  "mode": "high_allowance", "opt_in": True,
                  "policy": {"budget_mode": "high",
                             "extension_authorization": {
                                 "approved_by": "Owner", "scope_ref": "other",
                                 "ttl": "PT2H",
                                 "approval_id": "owner-approval:r5:test",
                                 "approval_provenance": "OWNER_APPROVAL",
                                 "approval_ref": "a" * 64,
                                 "expires_at": "2099-01-01T00:00:00+00:00"}}})
    assert b["result"]["status"] == "HOLD"
    _, b = check({"usage": {"mean": 2.1, "p90": 2.0, "max": 2.1},
                  "scope_ref": "r5",
                  "mode": "high_allowance", "opt_in": True,
                  "policy": {"budget_mode": "high",
                             "extension_authorization": {
                                 "approved_by": "Owner", "scope_ref": "r5",
                                 "ttl": "PT2H",
                                 "approval_id": "owner-approval:r5:test",
                                 "approval_provenance": "OWNER_APPROVAL",
                                 "approval_ref": "a" * 64,
                                 "expires_at": "2000-01-01T00:00:00+00:00"}}})
    assert b["result"]["status"] == "HOLD"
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
    d1 = source("d1", "openid.net", "CURRENT_PRIMARY", tmp_path)
    d2 = source("d2", "specs.openid.net", "INDEPENDENT_MEASUREMENT", tmp_path)
    case = {"policy_version": "r5", "sources": [d1, d2],
            "claims": [{"claim_id": "c1", "text": "claim",
                        "material": True, "jit_triggered": True,
                        "support_refs": ["d1", "d2"]}]}
    p = tmp_path / "sub.json"
    p.write_text(json.dumps(case), encoding="utf-8")
    _, b = run_cli("evidence-r5-verify", "--input", str(p), "--raw-root", str(tmp_path),
                   "--out", str(tmp_path / "o1"))
    assert b["result"]["claims"][0]["disposition"] != "VERIFIED"
    assert b["result"]["claims"][0]["independent_support_count"] == 1

    # Mirror grouping is order-independent: putting the mirror first and
    # declaring a different publisher still collapses it into the parent root.
    mirror_first = source("mirror_first", "mirror.example",
                          "INDEPENDENT_MEASUREMENT", tmp_path,
                          mirror_of="d1")
    reversed_case = {
        "policy_version": "r5", "sources": [mirror_first, d1],
        "claims": [{"claim_id": "c1r", "text": "claim",
                    "material": True, "jit_triggered": True,
                    "support_refs": ["mirror_first", "d1"]}],
    }
    pr = tmp_path / "mirror_reversed.json"
    pr.write_text(json.dumps(reversed_case), encoding="utf-8")
    _, br = run_cli("evidence-r5-verify", "--input", str(pr),
                    "--raw-root", str(tmp_path), "--out", str(tmp_path / "o1r"))
    assert br["result"]["claims"][0]["disposition"] != "VERIFIED"
    assert br["result"]["claims"][0]["independent_support_count"] == 1
    keys = {s["source_id"]: s["upstream_key"] for s in br["result"]["sources"]}
    assert keys["mirror_first"] == keys["d1"]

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
    _, b2 = run_cli("evidence-r5-verify", "--input", str(p2), "--raw-root", str(tmp_path),
                    "--out", str(tmp_path / "o2"))
    assert b2["result"]["claims"][0]["disposition"] != "VERIFIED"
    assert any("DIRECT_RECEIPT_REQUIRED" in r for r in b2["result"]["reasons"])

    # A self-consistent receipt whose raw capture does not exist must fail too.
    selfmade = source("raw_missing", "example.org", "CURRENT_PRIMARY", tmp_path)
    forged_digest = sha(b"never captured")
    selfmade["content_sha256"] = forged_digest
    selfmade["direct_transport_receipt"] = direct_receipt(
        "example.org", forged_digest, selfmade["url"],
        "raw-src/raw_missing.txt")
    case3 = {"policy_version": "r5", "sources": [selfmade, d2],
             "claims": [{"claim_id": "c3", "text": "claim",
                         "material": True, "jit_triggered": True,
                         "support_refs": ["raw_missing", "d2"]}]}
    p3 = tmp_path / "selfmade.json"
    p3.write_text(json.dumps(case3), encoding="utf-8")
    _, b3 = run_cli("evidence-r5-verify", "--input", str(p3),
                    "--raw-root", str(tmp_path), "--out", str(tmp_path / "o3"))
    assert b3["result"]["claims"][0]["disposition"] != "VERIFIED"
    assert any("DIRECT_RECEIPT_REQUIRED" in r for r in b3["result"]["reasons"])

    # A receipt/raw capture cannot be reused for a second source organization.
    reuse = dict(d1)
    reuse["source_id"] = "reuse1"
    reuse["publisher"] = "alpha.example"
    case4 = {"policy_version": "r5", "sources": [d1, reuse],
             "claims": [{"claim_id": "c4", "text": "claim",
                         "material": True, "jit_triggered": True,
                         "support_refs": ["d1", "reuse1"]}]}
    p4 = tmp_path / "reuse.json"
    p4.write_text(json.dumps(case4), encoding="utf-8")
    _, b4 = run_cli("evidence-r5-verify", "--input", str(p4),
                    "--raw-root", str(tmp_path), "--out", str(tmp_path / "o4"))
    assert b4["result"]["claims"][0]["disposition"] != "VERIFIED"
    assert b4["result"]["claims"][0]["independent_support_count"] == 1
    assert any("REUSED_DIRECT_RECEIPT_RAW" in r for r in b4["result"]["reasons"])

    # Different receipt IDs/URLs and different raw paths still cannot reuse
    # the same captured bytes to manufacture a second independent upstream.
    shared = b"same captured body for two declared organizations"
    shared_sha = sha(shared)
    (tmp_path / "raw-src" / "shared-a.txt").write_bytes(shared)
    (tmp_path / "raw-src" / "shared-b.txt").write_bytes(shared)

    def shared_source(sid, org, quality, raw_ref):
        url = f"https://{org}/shared/{sid}"
        return {
            "source_id": sid, "url": url, "publisher": org,
            "content_sha256": shared_sha,
            "source_quality": {"class": quality},
            "acquisition_class": "DIRECT_U1_GET",
            "direct_transport_receipt": direct_receipt(
                org, shared_sha, url, raw_ref),
            "locator": f"file:doc/{sid}.md:1",
            "retrieved_at": "2026-12-17T02:00:00Z",
        }

    sa = shared_source("shared_a", "openid.net", "CURRENT_PRIMARY",
                       "raw-src/shared-a.txt")
    sb = shared_source("shared_b", "iana.org", "INDEPENDENT_MEASUREMENT",
                       "raw-src/shared-b.txt")
    case5 = {"policy_version": "r5", "sources": [sa, sb],
             "claims": [{"claim_id": "c5", "text": "claim",
                         "material": True, "jit_triggered": True,
                         "support_refs": ["shared_a", "shared_b"]}]}
    p5 = tmp_path / "reuse_raw_sha.json"
    p5.write_text(json.dumps(case5), encoding="utf-8")
    _, b5 = run_cli("evidence-r5-verify", "--input", str(p5),
                    "--raw-root", str(tmp_path), "--out", str(tmp_path / "o5"))
    assert b5["result"]["claims"][0]["disposition"] != "VERIFIED"
    assert b5["result"]["claims"][0]["independent_support_count"] == 1
    assert any("REUSED_DIRECT_RECEIPT_RAW:raw_sha256" in r
               for r in b5["result"]["reasons"])


def test_r5_embedded_raw_root_must_be_confined_relative(tmp_path):
    d1 = source("d1", "openid.net", "CURRENT_PRIMARY", tmp_path)
    d2 = source("d2", "iana.org", "INDEPENDENT_MEASUREMENT", tmp_path)
    base_claim = {"claim_id": "c1", "text": "claim", "material": True,
                  "jit_triggered": True, "support_refs": ["d1", "d2"],
                  "semantic_alignment": aligned()}
    case = {"policy_version": "r5", "sources": [d1, d2],
            "claims": [base_claim], "raw_root": "."}
    rel = tmp_path / "relative.json"
    rel.write_text(json.dumps(case), encoding="utf-8")
    _, ok = run_cli("evidence-r5-verify", "--input", str(rel),
                    "--out", str(tmp_path / "orel"))
    assert ok["result"]["claims"][0]["disposition"] == "VERIFIED"

    case_abs = dict(case, raw_root=str(tmp_path.resolve()))
    ab = tmp_path / "absolute.json"
    ab.write_text(json.dumps(case_abs), encoding="utf-8")
    _, bad = run_cli("evidence-r5-verify", "--input", str(ab),
                     "--out", str(tmp_path / "oabs"))
    assert bad["result"]["claims"][0]["disposition"] != "VERIFIED"
    assert bad["result"]["status"] == "HOLD"

    case_escape = dict(case, raw_root="../outside")
    esc = tmp_path / "escape.json"
    esc.write_text(json.dumps(case_escape), encoding="utf-8")
    _, bad2 = run_cli("evidence-r5-verify", "--input", str(esc),
                      "--out", str(tmp_path / "oesc"))
    assert bad2["result"]["claims"][0]["disposition"] != "VERIFIED"


def test_r5_p1_cache_cannot_override_deferred_or_single_source(tmp_path):
    d1 = source("d1", "openid.net", "CURRENT_PRIMARY", tmp_path)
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
    _, b = run_cli("evidence-r5-verify", "--input", str(p), "--raw-root", str(tmp_path),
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
    _, b2 = run_cli("evidence-r5-verify", "--input", str(p2), "--raw-root", str(tmp_path),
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


def test_r5_qmd_timeout_returns_explicit_fallback(tmp_path):
    wd = tmp_path / "qmd-work"
    sec = wd / ".ckrs" / "qmd-sections" / "col"
    sec.mkdir(parents=True)
    (sec / "s1.md").write_text("alpha\nNEEDLE-QMD-7319\nomega\n", encoding="utf-8")
    fake = tmp_path / "fake_qmd.py"
    fake.write_text("import time\ntime.sleep(5)\nprint('[]')\n", encoding="ascii")
    old_bin = os.environ.get("CKRS_QMD_BIN")
    old_node = os.environ.get("CKRS_QMD_NODE")
    old_deadline = os.environ.get("CKRS_QMD_QUERY_DEADLINE_SECONDS")
    os.environ["CKRS_QMD_BIN"] = str(fake)
    os.environ["CKRS_QMD_NODE"] = sys.executable
    os.environ["CKRS_QMD_QUERY_DEADLINE_SECONDS"] = "0.6"
    try:
        proc, body = run_cli(
            "qmd-search", "--work-dir", str(wd), "--collection", "col",
            "--query", "NEEDLE-QMD-7319", "--mode", "query",
            "--limit", "3", "--out", str(tmp_path / "qmd-out"))
    finally:
        if old_bin is None:
            os.environ.pop("CKRS_QMD_BIN", None)
        else:
            os.environ["CKRS_QMD_BIN"] = old_bin
        if old_node is None:
            os.environ.pop("CKRS_QMD_NODE", None)
        else:
            os.environ["CKRS_QMD_NODE"] = old_node
        if old_deadline is None:
            os.environ.pop("CKRS_QMD_QUERY_DEADLINE_SECONDS", None)
        else:
            os.environ["CKRS_QMD_QUERY_DEADLINE_SECONDS"] = old_deadline
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert body["status"] in ("FALLBACK", "FALLBACK_NO_MATCH", "PARTIAL_FALLBACK")
    assert body["engine"] == "ckrs_lexical_fallback"
    assert body["fallback"] is True and body["hybrid_reranked"] is False
    assert body["not_hybrid_pass"] is True
    assert body["results"] and "NEEDLE-QMD-7319" in body["results"][0]["snippet"]

    # A .cmd wrapper with a sleeping grandchild must also be tree-killed and
    # return fallback promptly, not hang on inherited stdout/stderr pipes.
    wrapper = tmp_path / "fake-qmd.cmd"
    wrapper.write_text(
        "@echo off\r\n"
        f"\"{sys.executable}\" \"{fake}\" %*\r\n", encoding="ascii")
    old_bin = os.environ.get("CKRS_QMD_BIN")
    old_node = os.environ.get("CKRS_QMD_NODE")
    old_deadline = os.environ.get("CKRS_QMD_QUERY_DEADLINE_SECONDS")
    os.environ["CKRS_QMD_BIN"] = str(wrapper)
    os.environ.pop("CKRS_QMD_NODE", None)
    os.environ["CKRS_QMD_QUERY_DEADLINE_SECONDS"] = "0.6"
    import time as _time
    t0 = _time.monotonic()
    try:
        proc2, body2 = run_cli(
            "qmd-search", "--work-dir", str(wd), "--collection", "col",
            "--query", "NEEDLE-QMD-7319", "--mode", "query",
            "--limit", "3", "--out", str(tmp_path / "qmd-out-cmd"))
    finally:
        if old_bin is None:
            os.environ.pop("CKRS_QMD_BIN", None)
        else:
            os.environ["CKRS_QMD_BIN"] = old_bin
        if old_node is not None:
            os.environ["CKRS_QMD_NODE"] = old_node
        if old_deadline is None:
            os.environ.pop("CKRS_QMD_QUERY_DEADLINE_SECONDS", None)
        else:
            os.environ["CKRS_QMD_QUERY_DEADLINE_SECONDS"] = old_deadline
    elapsed = _time.monotonic() - t0
    assert proc2.returncode == 0, proc2.stdout + proc2.stderr
    assert elapsed < 3.0
    assert body2["engine"] == "ckrs_lexical_fallback"
    assert body2["fallback"] is True and body2["hybrid_reranked"] is False


def test_r5_qmd_tiny_deadline_is_bounded_and_honest(tmp_path):
    wd = tmp_path / "qmd-work"
    sec = wd / ".ckrs" / "qmd-sections" / "col"
    sec.mkdir(parents=True)
    (sec / "s1.md").write_text("alpha\nNEEDLE-TINY-7319\nomega\n",
                               encoding="utf-8")
    fake = tmp_path / "fake_qmd.py"
    fake.write_text("import time\ntime.sleep(5)\nprint('[]')\n",
                    encoding="ascii")
    old_bin = os.environ.get("CKRS_QMD_BIN")
    old_node = os.environ.get("CKRS_QMD_NODE")
    old_deadline = os.environ.get("CKRS_QMD_QUERY_DEADLINE_SECONDS")
    os.environ["CKRS_QMD_BIN"] = str(fake)
    os.environ["CKRS_QMD_NODE"] = sys.executable
    os.environ["CKRS_QMD_QUERY_DEADLINE_SECONDS"] = "0.05"
    try:
        proc, body = run_cli(
            "qmd-search", "--work-dir", str(wd), "--collection", "col",
            "--query", "NEEDLE-TINY-7319", "--mode", "query",
            "--limit", "3", "--out", str(tmp_path / "qmd-tiny-out"))
    finally:
        if old_bin is None:
            os.environ.pop("CKRS_QMD_BIN", None)
        else:
            os.environ["CKRS_QMD_BIN"] = old_bin
        if old_node is None:
            os.environ.pop("CKRS_QMD_NODE", None)
        else:
            os.environ["CKRS_QMD_NODE"] = old_node
        if old_deadline is None:
            os.environ.pop("CKRS_QMD_QUERY_DEADLINE_SECONDS", None)
        else:
            os.environ["CKRS_QMD_QUERY_DEADLINE_SECONDS"] = old_deadline
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert body["engine"] == "ckrs_lexical_fallback"
    assert body["fallback"] is True and body["not_hybrid_pass"] is True
    assert body["query_elapsed_seconds"] < 2.0
    assert body["within_deadline"] is (
        body["query_elapsed_seconds"] <= body["deadline_seconds"])
    if body["fallback_scan_timed_out"]:
        assert body["status"] == "PARTIAL_FALLBACK"
    # A sub-10ms deadline must not be widened by the qmd timeout clamp.
    old_deadline = os.environ.get("CKRS_QMD_QUERY_DEADLINE_SECONDS")
    os.environ["CKRS_QMD_BIN"] = str(fake)
    os.environ["CKRS_QMD_NODE"] = sys.executable
    os.environ["CKRS_QMD_QUERY_DEADLINE_SECONDS"] = "0.001"
    try:
        proc2, body2 = run_cli(
            "qmd-search", "--work-dir", str(wd), "--collection", "col",
            "--query", "NEEDLE-TINY-7319", "--mode", "query",
            "--limit", "3", "--out", str(tmp_path / "qmd-subms-out"))
    finally:
        if old_bin is None:
            os.environ.pop("CKRS_QMD_BIN", None)
        else:
            os.environ["CKRS_QMD_BIN"] = old_bin
        if old_node is None:
            os.environ.pop("CKRS_QMD_NODE", None)
        else:
            os.environ["CKRS_QMD_NODE"] = old_node
        if old_deadline is None:
            os.environ.pop("CKRS_QMD_QUERY_DEADLINE_SECONDS", None)
        else:
            os.environ["CKRS_QMD_QUERY_DEADLINE_SECONDS"] = old_deadline
    assert proc2.returncode == 0, proc2.stdout + proc2.stderr
    assert body2["deadline_seconds"] == 0.001
    assert body2["engine"] == "ckrs_lexical_fallback"
    assert body2["within_deadline"] is (
        body2["query_elapsed_seconds"] <= 0.001)


def test_r5_soft_budget_pause_extension_and_hard_limit(tmp_path):
    ledger = tmp_path / "budget.json"
    _, b = run_cli("budget", "--file", str(ledger), "--limits-json",
                   json.dumps({"token": {"limit": 10, "soft_limit": 5,
                                         "hard_limit": 10, "unit": "tokens"}}))
    assert b["ok"] is True
    proc, b = run_cli("budget", "--file", str(ledger), "--charge", "token",
                      "--amount", "6", "--reason", "soft")
    assert proc.returncode != 0 and b["error"]["code"] == "BUDGET_SOFT_LIMIT_PAUSED"
    assert b["ledger"]["categories"]["token"]["state"] == \
        "PAUSED_SOFT_LIMIT_REQUEST_EXTENSION"
    assert b["ledger"]["extension_request"]["requested_action"] == \
        "REQUEST_JIT_EXTENSION_OR_DEGRADE"
    approval_doc = {
        "approval_id": "owner-approval:r5:token",
        "approval_provenance": "OWNER_APPROVAL",
        "decision": "APPROVED", "category": "token",
        "approved_by": "Owner", "scope_ref": "r5", "ttl": "PT1H",
    }
    approval_file = tmp_path / "owner-approval-token.json"
    approval_file.write_text(json.dumps(approval_doc), encoding="utf-8")
    approval_ref = sha(approval_file.read_bytes())
    _, b = run_cli("budget", "--file", str(ledger), "--approve-extension",
                   "token", "--approved-by", "Owner", "--scope-ref", "r5",
                   "--ttl", "PT1H", "--approval-provenance", "OWNER_APPROVAL",
                   "--approval-ref", approval_ref,
                   "--approval-file", str(approval_file))
    assert b["ledger"]["extension_approved"]["token"]["approved_by"] == "Owner"
    assert b["ledger"]["extension_approved"]["token"]["expires_at"]
    assert b["ledger"]["extension_approved"]["token"]["approval_provenance"] == \
        "OWNER_APPROVAL"
    # A charge beyond soft limit requires the matching approved scope.
    proc, b = run_cli("budget", "--file", str(ledger), "--charge", "token",
                      "--amount", "6", "--reason", "wrong scope",
                      "--scope-ref", "another-task")
    assert proc.returncode != 0 and b["error"]["code"] == "BUDGET_SOFT_LIMIT_PAUSED"
    assert any("EXTENSION_SCOPE_MISMATCH" in e for e in
               b["ledger"]["extension_request"]["extension_validation_errors"])
    proc, b = run_cli("budget", "--file", str(ledger), "--charge", "token",
                      "--amount", "6", "--reason", "after extension",
                      "--scope-ref", "r5")
    assert proc.returncode == 0 and b["ledger"]["categories"]["token"]["used"] == 6
    proc, b = run_cli("budget", "--file", str(ledger), "--charge", "token",
                      "--amount", "5", "--reason", "hard")
    assert proc.returncode != 0 and b["error"]["code"] == "BUDGET_EXHAUSTED"
    # Missing provenance/approval_ref or malformed TTL fails closed.
    for extra in (
        ["--approved-by", "Owner", "--scope-ref", "r5", "--ttl", "PT1H"],
        ["--approved-by", "Owner", "--scope-ref", "r5", "--ttl", "bad",
         "--approval-provenance", "OWNER_APPROVAL", "--approval-ref", "x"],
        ["--approved-by", "Owner", "--scope-ref", "r5", "--ttl", "PT1H",
         "--approval-provenance", "SELF_ASSERTED", "--approval-ref", "x"],
        ["--approved-by", "Owner", "--scope-ref", "r5", "--ttl", "PT1H",
         "--approval-provenance", "OWNER_APPROVAL",
         "--approval-ref", approval_ref,
         "--approval-file", str(approval_file), "--scope-ref", "wrong"],
    ):
        proc, b = run_cli("budget", "--file", str(ledger),
                          "--approve-extension", "retry", *extra)
        assert proc.returncode != 0
        assert b["error"]["code"] == "BUDGET_EXTENSION_INVALID"
    # An approved extension whose TTL has elapsed fails closed at charge time.
    exp_ledger = tmp_path / "expired-budget.json"
    run_cli("budget", "--file", str(exp_ledger), "--limits-json",
            json.dumps({"retry": {"limit": 10, "soft_limit": 5,
                                  "hard_limit": 10, "unit": "count"}}))
    retry_doc = dict(approval_doc, approval_id="owner-approval:r5:retry",
                     category="retry")
    retry_file = tmp_path / "owner-approval-retry.json"
    retry_file.write_text(json.dumps(retry_doc), encoding="utf-8")
    retry_ref = sha(retry_file.read_bytes())
    _, approved = run_cli(
        "budget", "--file", str(exp_ledger), "--approve-extension", "retry",
        "--approved-by", "Owner", "--scope-ref", "r5", "--ttl", "PT1H",
        "--approval-provenance", "OWNER_APPROVAL",
        "--approval-ref", retry_ref, "--approval-file", str(retry_file))
    saved = json.loads(exp_ledger.read_text(encoding="utf-8"))
    saved["extension_approved"]["retry"]["expires_at"] = \
        "2000-01-01T00:00:00+00:00"
    exp_ledger.write_text(json.dumps(saved), encoding="utf-8")
    proc, b = run_cli("budget", "--file", str(exp_ledger), "--charge", "retry",
                      "--amount", "6", "--reason", "expired",
                      "--scope-ref", "r5")
    assert proc.returncode != 0
    assert b["error"]["code"] == "BUDGET_SOFT_LIMIT_PAUSED"
    assert any("EXTENSION_EXPIRED" in e for e in
               b["ledger"]["extension_request"]["extension_validation_errors"])


def test_r5_eval_additional_type_and_judge_binding(tmp_path):
    for name, overrides, expected in [
        ("ratio_type", {"observations.usage_ratios": {
            "mean": "abc", "p90": 0.98, "max": 1.0}},
         "COST_RATIO_FIELD_MISSING_OR_INVALID:mean"),
        ("ratio_negative", {"observations.usage_ratios": {
            "mean": 0.95, "p90": -0.1, "max": 1.0}},
         "COST_RATIO_FIELD_NONPOSITIVE:p90"),
        ("missing_versions", {"protocol.upgrade_version": "",
                              "protocol.current_version": ""},
         "VERSION_BINDING_MISSING"),
        ("no_judges", {"observations.judges": []}, "BLIND_JUDGE_MISSING"),
        ("nan_cost", {"observations.cost.usd": float("nan")},
         "COST_FIELD_MISSING_OR_NONPOSITIVE:usd"),
        ("baseline_type", {"baseline": "bad"},
         "SCHEMA_OBJECT_INVALID:baseline"),
        ("criteria_type", {"target.criteria": "bad"},
         "TARGET_CRITERIA_INVALID"),
        ("tasks_type", {"protocol.tasks": "abc"},
         "PROTOCOL_FIELD_INVALID:tasks"),
        ("huge_cost", {"observations.cost.wall_seconds": 10 ** 309},
         "COST_FIELD_MISSING_OR_NONPOSITIVE:wall_seconds"),
        ("bad_critical_errors",
         {"observations.quality.critical_errors": "bad"},
         "CRITICAL_ERRORS_INVALID"),
    ]:
        d = tmp_path / name
        d.mkdir()
        _, b = _eval_case(d, **overrides)
        assert b["result"]["status"] != "UPGRADE_EFFECTIVE", (name, b["result"])
        assert expected in b["result"]["reasons"], (name, b["result"])


def test_r2p8_material_verified_requires_semantic_independence_and_challenge(
        tmp_path):
    d1 = source("d1", "openid.net", "CURRENT_PRIMARY", tmp_path)
    d2 = source("d2", "iana.org", "INDEPENDENT_MEASUREMENT", tmp_path)

    def verify(claim, sources=None):
        case = {
            "policy_version": "r5",
            "sources": sources if sources is not None else [d1, d2],
            "claims": [claim],
            "telemetry": {"provenance": "HOST_TELEMETRY", "self_reported": False},
            "ledger_anchor": {"external_anchor": True, "anchor_proof": "tsa:r2p8"},
        }
        p = tmp_path / f"case-{claim.get('claim_id')}.json"
        p.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
        _, b = run_cli("evidence-r5-verify", "--input", str(p),
                       "--raw-root", str(tmp_path),
                       "--out", str(tmp_path / f"o-{claim.get('claim_id')}"))
        return b["result"]["claims"][0], b["result"]

    base = {
        "claim_id": "ok", "text": "verified claim", "material": True,
        "jit_triggered": True, "support_refs": ["d1", "d2"],
        "semantic_alignment": aligned("d1", "verified claim quote"),
    }
    positive, report = verify(base)
    assert positive["disposition"] == "VERIFIED"
    assert positive["independent_support_count"] == 2
    assert positive["axes"]["semantic_alignment"]["status"] == (
        "DECLARED_QUOTE_BOUND")
    assert positive["axes"]["semantic_alignment"][
        "not_deterministic_entailment"] is True
    assert positive["axes"]["challenge"]["status"] == "NOT_TRIGGERED"
    assert positive["axes"]["challenge"]["required"] is False
    assert positive["verification_scope"] == (
        "STRUCTURAL_DECLARED_QUOTE_BOUND_NOT_SEMANTIC_TRUTH")
    assert report["status"] == "PASS"

    # Missing semantic alignment => never VERIFIED.
    no_sem = dict(base, claim_id="no-sem")
    no_sem.pop("semantic_alignment")
    r, _ = verify(no_sem)
    assert r["disposition"] == "UNVERIFIED"
    assert r["reason"] == "SEMANTIC_ALIGNMENT_NOT_PERFORMED"
    assert r["axes"]["semantic_alignment"]["status"] == "NOT_PERFORMED"
    assert "SEMANTIC_ALIGNMENT_NOT_PERFORMED" in r["reasons"]

    # aligned=false / NOT_PERFORMED => never VERIFIED.
    bad_sem = dict(base, claim_id="bad-sem", semantic_alignment={
        "status": "PASS", "aligned": False,
        "source_id": "d1", "quote": "verified claim quote",
    })
    r, _ = verify(bad_sem)
    assert r["disposition"] == "UNVERIFIED"
    assert r["reason"] == "SEMANTIC_ALIGNMENT_INVALID"
    not_perf = dict(base, claim_id="not-perf", semantic_alignment={
        "status": "NOT_PERFORMED", "aligned": True,
        "source_id": "d1", "quote": "verified claim quote",
    })
    r, _ = verify(not_perf)
    assert r["disposition"] == "UNVERIFIED"
    assert r["reason"] == "SEMANTIC_ALIGNMENT_NOT_PERFORMED"

    # Fake independence: a mirror of d1 cannot be a second independent origin.
    mirror = source("mirror", "openid.net", "CURRENT_PRIMARY", tmp_path,
                    mirror_of="d1")
    fake_ind = dict(base, claim_id="fake-ind",
                    support_refs=["d1", "mirror"])
    r, _ = verify(fake_ind, sources=[d1, mirror])
    assert r["disposition"] != "VERIFIED"
    assert r["independent_support_count"] == 1
    assert r["axes"]["independence"]["status"] == (
        "LESS_THAN_TWO_INDEPENDENT_ORIGINS")

    # Triggered/required challenge that did not run => UNVERIFIED.
    chal_no_run = dict(base, claim_id="chal-no-run", challenge={
        "required": True, "query": "counterexample required R2P8",
    })
    r, _ = verify(chal_no_run)
    assert r["disposition"] == "UNVERIFIED"
    assert r["reason"] == "CHALLENGE_NOT_RUN"
    assert r["axes"]["challenge"]["required"] is True
    assert r["axes"]["challenge"]["ran"] is False

    # Triggered challenge with FAILED outcome => UNVERIFIED.
    chal_failed = dict(base, claim_id="chal-failed", challenge={
        "required": True, "query": "counterexample failed R2P8",
        "ran": True, "tested_candidates": 2, "outcome": "FAILED",
        "candidate_source_ids": ["d1", "d2"],
    })
    r, _ = verify(chal_failed)
    assert r["disposition"] == "UNVERIFIED"
    assert r["reason"] == "CHALLENGE_FAILED"

    # Vacuous (sentinel) challenge => UNVERIFIED.
    vacuous = dict(base, claim_id="vacuous", challenge={
        "required": True,
        "query": "ZXQ-NO-SUCH-COUNTEREXAMPLE-20261218",
        "ran": True, "tested_candidates": 1, "outcome": "RESISTED",
        "candidate_source_ids": ["d1"],
    })
    r, _ = verify(vacuous)
    assert r["disposition"] == "UNVERIFIED"
    assert r["reason"] == "VACUOUS_CHALLENGE"
    assert r["axes"]["challenge"]["status"] == "VACUOUS_CHALLENGE"
    assert r["axes"]["challenge"]["vacuous"] is True

    # Executed non-vacuous challenge with 2 tested candidates => VERIFIED.
    chal_ok = dict(base, claim_id="chal-ok", challenge={
        "required": True, "query": "counterexample independent R2P8",
        "ran": True, "tested_candidates": 2, "outcome": "RESISTED",
        "candidate_source_ids": ["d1", "d2"],
    })
    r, _ = verify(chal_ok)
    assert r["disposition"] == "VERIFIED"
    assert r["axes"]["challenge"]["status"] == "RESISTED"
    assert r["axes"]["challenge"]["ran"] is True
    assert r["axes"]["challenge"]["tested_candidates"] == 2
