"""WP-PEV3-07 end-to-end regression across touch surface -> R/A/I/V -> release.

Also re-injects the negative cases required by WP-PEV3-07: second scheduler,
old subject green, core CV, expired residual, public leak, P2 doc as gate
truth.  Every local claim stays TEST_ENV_ONLY.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

from aes.r23 import ambp_r23, consequence_card as cc, four_gates as fg
from aes.r23 import release_gate_pev3 as rg
from aes.r23 import residual_ledger as rl
from aes.r23 import signing
from aes.r23 import touch_surface as ts
from aes.r23 import trust_anchors

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _anchor_dir(tmp_path, monkeypatch):
    d = tmp_path / "anchors"
    d.mkdir()
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", d)
    return d


def _install_verify_store(gh):
    keys = [{"key_id": f"vk{i}",
             "principal": ("independent-reviewer-1" if i < 2 else
                           ("r1" if i == 2 else "r2")),
             "public_key_pem": pem}
            for i, pem in enumerate(gh._verify_public_keys())]
    trust_anchors.write_pinned_json("verifier-trust-store.json", {
        "schema_version": 1, "kind": "AES_PEV3_VERIFIER_TRUST_STORE",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "keys": keys})


def _write_release_store(keys=None):
    roles = {r: [] for r in ("owner", "visibility", "readback", "facts")}
    for role, pems in (keys or {}).items():
        roles[role] = [{"key_id": f"{role}-{i}", "public_key_pem": pem}
                       for i, pem in enumerate(pems)]
    trust_anchors.write_pinned_json("release-trust-store.json", {
        "schema_version": 1, "kind": "AES_PEV3_RELEASE_TRUST_STORE",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "keys": roles})


def _load_gate_helpers():
    p = REPO / "tests" / "test_pev3_gate_antiritual.py"
    spec = importlib.util.spec_from_file_location("_pev3_gate_helpers", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_end_to_end_research_ambp_impl_acceptance_release_residual(tmp_path: Path):
    gh = _load_gate_helpers()
    _install_verify_store(gh)
    # Gate R (research admission)
    rdoc, raw = gh._valid_r()
    r = fg.gate_r_research(rdoc, raw_sources=raw, binding=gh._binding("R"))
    assert r["ok"] is True, r["errors"]
    # Gate A (AMBP admission)
    adoc = gh._a_doc()
    a = fg.gate_a_ambp(adoc, authors=["main"], binding=gh._binding("A"))
    assert a["ok"] is True, a["errors"]
    # Gate I (implementation admission)
    idoc = gh._i_doc()
    i = fg.gate_i_implementation(idoc, authors=["main"], binding=gh._binding("I"))
    assert i["ok"] is True, i["errors"]
    # Gate V (acceptance; Owner acceptance stays pending; not self-accepted)
    vdoc = gh._v_doc()
    v = fg.gate_v_acceptance(vdoc, authors=["main"], binding=gh._binding("V"))
    assert v["ok"] is True, v["errors"]
    assert v["private_deliverable_accepted_derived"] is False
    # Private local release action never sets public_release (external anchors).
    rel_root = tmp_path / "release-local"
    (rel_root / ".git").mkdir(parents=True)
    (rel_root / ".git" / "config").write_text("[core]\n", encoding="utf-8")
    _write_release_store()
    rel = rg.evaluate_release_action(rel_root)
    assert rel["verdict"] == "ALLOW_LOCAL" and rel["public_release"] is False
    # Residual preflight reopens expired entries on an existing gate entry.
    led = rl.ResidualLedger(tmp_path / "ledger.jsonl")
    rec = rl.make_record(
        residual_id="R-E2E", scope="scope:e2e", subject_digest="a" * 64,
        source_event="e2e", created_at="2026-12-28T00:00:00Z", level="M",
        residual_class="documentation_format", reason="e2e residual",
        impact_quantity=1, impact_unit="file", impact_worst="one doc line",
        reversibility_window="reversible", trigger_condition="next-release",
        deadline_absolute="2027-01-05T00:00:00Z", owner_ticket="WP-PEV3-07",
        compensation_ref="comp:note", compensation_verified=True,
        evidence_refs=["evidence/x.json"], proposer_principal="aes-main",
        proposer_key_id="main-key",
    )
    priv, pub = signing.generate_keypair_pem()
    ev_priv, ev_pub = signing.generate_keypair_pem()
    pre = json.loads((REPO / "AMBP/governance/RESIDUAL-PREAUTH.json").read_text(encoding="utf-8"))
    pre.pop("preauth_policy_digest", None)
    pre["acceptor_public_keys"] = {"M": [pub], "L": [], "S": []}
    pre["acceptor_identities"] = {
        "M": [{"principal": "independent-verifier-1",
               "role": "independent_verifier", "key_id": "vk1",
               "public_key_pem": pub}],
        "L": [], "S": [],
    }
    pre["ledger_event_public_keys"] = [ev_pub]
    pre["preauth_policy_digest"] = rl.canonical_digest(pre)
    pre["_pinned_digest_verified"] = True
    trust_anchors.write_pinned_text("residual-preauth.digest",
                                    pre["preauth_policy_digest"])
    led.preauth = pre
    led.event_private_key_pem = ev_priv
    rl.propose(led, rec, actor="aes-main", now="2026-12-28T00:00:00Z")
    dec_body = {"schema_version": 1, "kind": "AES_RESIDUAL_DECISION_RECEIPT",
                "decision": "ACCEPTED_UNTIL", "residual_id": "R-E2E",
                "level": "M", "preauth_policy_digest": pre["preauth_policy_digest"],
                "acceptor_principal": "independent-verifier-1",
                "acceptor_role": "independent_verifier",
                "acceptor_key_id": "vk1", "decided_at": "2026-12-28T01:00:00Z"}
    dec_body["proposal_digest"] = rl.proposal_digest(rec)
    receipt = signing.sign_object(dec_body, private_key_pem=priv, key_id="vk1")
    rl.accept(led, pre, "R-E2E", acceptor_principal="independent-verifier-1",
              acceptor_role="independent_verifier", acceptor_key_id="vk1",
              decision_receipt=receipt,
              now="2026-12-28T01:00:00Z")
    pf = rl.preflight(led, now="2027-01-06T00:00:00Z")
    assert pf["ok"] is False and pf["reopened"][0]["reason"] == "DEADLINE_EXPIRED"
    assert pf["reopen_mode"] == "EVENT_DRIVEN_ONLY"
    # Owner acceptance split from technical pass via explicit 8-field card.
    card = cc.make_consequence_card(
        request_and_options="Accept P1 private deliverable or reject.",
        worst_credible_outcome_and_impact_ceiling="At most 1 local file; 0 bytes egress; 0 TWD cost.",
        reversibility_and_containment="Additive patch rollback; baseline tag retained.",
        accept_consequence="Marks only private_deliverable_accepted; public_release false.",
        reject_consequence="Triggers local RCA and rollback; nothing external happens.",
        evidence_digest_and_appendix={"digest": "e" * 64},
        expiry_reopen_owner="2027-01-15 or next subject change; owner_ticket=WP-PEV3-07",
        recommended_default_and_unknowns="Safe default reject on missing evidence.",
    )
    tech = {"technical_pass": True, "owner_acceptance": "PENDING",
            "subject_digest": "s" * 64}
    opriv, opub = signing.generate_keypair_pem()
    odr = cc.make_owner_decision_receipt(
        decision="ACCEPT", owner_ref="owner:e2e-1", consequence_card=card,
        subject_digest="s" * 64, private_key_pem=opriv)
    accepted = cc.apply_owner_decision(tech, decision="ACCEPT",
                                       owner_ref="owner:e2e-1",
                                       consequence_card=card,
                                       subject_digest="s" * 64,
                                       owner_decision_receipt=odr,
                                       owner_public_key_pem=opub,
                                       residual_valid=True)["receipt"]
    assert accepted["private_deliverable_accepted"] is True
    assert accepted["public_release"] is False


def test_e2e_negative_injections_fail_closed(tmp_path: Path):
    gh = _load_gate_helpers()
    _install_verify_store(gh)
    # (1) Old subject green is rejected by Gate V.
    vdoc = gh._v_doc()
    vdoc["verified_subject_digest"] = "t" * 64
    assert "V_SUBJECT_DIGEST_MISMATCH_OR_OLD_VERDICT" in fg.gate_v_acceptance(
        vdoc, authors=["main"])["errors"]
    # (2) Core could-not-verify -> HOLD, never pass numerator.
    v2 = gh._v_doc()
    v2["results"][0] = {"id": "R1", "outcome": "CV"}
    v2["denominator"].update(passed=2, could_not_verify=1)
    e2 = fg.gate_v_acceptance(v2, authors=["main"])["errors"]
    assert any(x.startswith("V_CORE_") for x in e2)
    # (3) Public leak / private acceptance as grant blocked (external anchors
    # + signed facts receipt; no caller facts or caller keys).
    origin = "https://github.com/shw097-team/AES.git"
    rroot = tmp_path / "release-ext"
    rroot.mkdir()

    def git(*args: str) -> str:
        cp = subprocess.run(
            ["git", "-c", f"safe.directory={rroot.resolve()}", "-C", str(rroot), *args],
            capture_output=True, text=True, encoding="utf-8")
        assert cp.returncode == 0, cp.stderr
        return cp.stdout.strip()

    git("init", "-q")
    git("config", "user.email", "t@example.invalid")
    git("config", "user.name", "t")
    (rroot / "README.md").write_text("x\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    git("remote", "add", "origin", origin)
    commit = git("rev-parse", "HEAD")
    git("tag", "v1")
    opriv, opub = signing.generate_keypair_pem()
    rpriv, rpub = signing.generate_keypair_pem()
    vpriv, vpub = signing.generate_keypair_pem()
    fpriv, fpub = signing.generate_keypair_pem()
    _write_release_store({"owner": [opub], "visibility": [vpub],
                          "readback": [rpub], "facts": [fpub]})
    remote_digest = hashlib.sha256(origin.encode()).hexdigest()
    vis = rg.make_visibility_receipt(
        remote_url_digest=remote_digest, repository_visibility="PUBLIC",
        remote_owner="OTHER", audience="PUBLIC", private_key_pem=vpriv)
    fr = rg.make_facts_receipt(
        rroot, target_ref="refs/tags/v1", target_commit=commit,
        is_release_artifact=True, data_classification="PRIVATE",
        reversibility="REVERSIBLE", secret_scan_clean=True,
        artifact_paths=["release/x.zip", "core/policies/x.json"],
        private_key_pem=fpriv)
    facts = rg.objective_facts_from_state(
        rroot, target_ref="refs/tags/v1", visibility_receipt=vis,
        facts_receipt=fr, now="2026-12-28T00:00:00Z")
    fd = rg.scope_digest_for_facts(facts)
    grant = rg.make_owner_grant(facts_digest=fd, destination_class="EXTERNAL_PUBLIC",
                                subject_digest=commit,
                                expires_at="2099-01-01T00:00:00Z",
                                target_ref="refs/tags/v1", target_commit=commit,
                                private_key_pem=opriv)
    rb = rg.make_readback_receipt(ref="refs/tags/v1", commit=commit,
                                  remote_url_digest=remote_digest, private_key_pem=rpriv)
    leak = rg.evaluate_release_action(
        rroot, grant=grant, readback=rb, target_ref="refs/tags/v1",
        target_commit=commit, visibility_receipt=vis, facts_receipt=fr,
        private_acceptance={"private_deliverable_accepted": True},
        now="2026-12-28T00:00:00Z")
    assert leak["verdict"] == "HOLD" and leak["published"] is False
    assert any("PUBLIC_ARTIFACT_PRIVATE_PATH_LEAK" in e for e in leak["errors"])
    # (4) P2 doc treated as gate truth rejected: Gate V requires real docs not a P2 label.
    v3 = gh._v_doc()
    v3["results"][0] = {"id": "R1", "outcome": "PASS",
                        "raw_ref": "", "raw_sha256": "",
                        "recomputed_by_verifier": False,
                        "p2_doc_says_pass": True}
    assert "V_PASS_WITHOUT_RAW_LOG:R1" in fg.gate_v_acceptance(v3, authors=["main"])["errors"]
    # (5) No second scheduler/runtime: canonical residual reopen is event-driven only;
    # new P1 modules contain no scheduler invocation (checked in selfcheck test too).
    assert rl.REOPEN_MODE == "EVENT_DRIVEN_ONLY"
    for p in (REPO / "src/aes/r23").glob("*.py"):
        txt = p.read_text(encoding="utf-8")
        assert "apscheduler" not in txt and "BackgroundScheduler" not in txt
    # (6) Expired residual is rejected by Gate V and by validate_gaps tests.
    v4 = gh._v_doc()
    v4["residual_preflight"] = {"ok": False, "expired": ["R-EXPIRED"],
                                "forbidden_items": [], "open_blockers": []}
    assert "V_RESIDUAL_EXPIRED" in fg.gate_v_acceptance(v4, authors=["main"])["errors"]


def test_e2e_manifest_readback_roundtrip(tmp_path: Path):
    # Deterministic e2e receipt + manifest/readback for the P1 evidence bundle.
    receipt = {
        "schema_version": 1, "kind": "AES_PEV3_E2E_RECEIPT",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "gates": ["R", "A", "I", "V"], "residual_reopen_mode": rl.REOPEN_MODE,
        "public_release": False,
    }
    receipt["receipt_digest"] = ambp_r23.cdigest(receipt)
    p = tmp_path / "P1-E2E-RESULT.json"
    p.write_text(json.dumps(receipt, indent=2, sort_keys=True), encoding="utf-8")
    readback = json.loads(p.read_text(encoding="utf-8"))
    body = {k: v for k, v in readback.items() if k != "receipt_digest"}
    assert readback["receipt_digest"] == ambp_r23.cdigest(body)
    assert readback["claim_ceiling"] == "TEST_ENV_ONLY"
