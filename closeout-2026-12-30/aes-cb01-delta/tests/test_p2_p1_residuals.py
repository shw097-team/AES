import hashlib
import json
import shutil
import zipfile
from pathlib import Path

import pytest

from aes.p2 import BUILD_REVISION
from aes.p2 import direct_harness as dh
from aes.p2 import installed as inst
from aes.p2 import tuned
from aes.r23 import ambp_r23, four_gates as fg, signing, touch_surface as ts
from aes.r23 import transition_points as tp
from aes.r23 import trust_anchors, trust_root_slice as trs

WORKSPACE = Path(__file__).resolve().parents[2]
AES_ROOT = Path(__file__).resolve().parents[1]


def test_r11_m1_forged_semantic_empty_evidence_is_recomputed(tmp_path):
    # Any non-whitespace/comment diff is not semantic-empty.
    root = tmp_path / "repo"
    root.mkdir()
    (root / "docs").mkdir()
    p = root / "docs" / "note.md"
    p.write_text("original\n", encoding="utf-8")
    import subprocess

    def git(*a):
        subprocess.run(["git", "-c", f"safe.directory={root.resolve()}",
                        "-C", str(root), *a], check=True, capture_output=True)
    git("init", "-q")
    git("config", "user.email", "t@example.invalid")
    git("config", "user.name", "t")
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    base = subprocess.run(
        ["git", "-c", f"safe.directory={root.resolve()}", "-C", str(root),
         "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    p.write_text("changed semantic text\n", encoding="utf-8")
    dec = ts.classify_changes(root, base_ref=base)
    ev = ts.build_semantic_empty_evidence(
        dec, root=root, base_commit=base,
        base_tree_digest=dec["base_tree_digest"],
        head_tree_digest=dec["head_tree_digest"])
    assert ev["semantic_impact"] == "NON_EMPTY"
    # White-space-only change recomputes to EMPTY with a bound digest.
    p.write_text("original   \n", encoding="utf-8")
    dec2 = ts.classify_changes(root, base_ref=base)
    ev2 = ts.build_semantic_empty_evidence(
        dec2, root=root, base_commit=base,
        base_tree_digest=dec2["base_tree_digest"],
        head_tree_digest=dec2["head_tree_digest"])
    assert ev2["semantic_impact"] == "EMPTY"
    assert ev2["evidence_digest"] == hashlib.sha256(
        json.dumps({k: v for k, v in ev2.items() if k != "evidence_digest"},
                   sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()


def test_r11_m2_ambp_verifier_identity_role_is_validated(tmp_path, monkeypatch):
    anchors = tmp_path / "anchors"
    shutil.copytree(WORKSPACE / "trust-anchors", anchors)
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", anchors)
    ident = json.loads((anchors / "ambp-r23-verifier-identity.json").read_text(encoding="utf-8"))
    ident["role"] = "WRONG_ROLE"
    trust_anchors.write_pinned_json("ambp-r23-verifier-identity.json", ident)
    out = ambp_r23.validate_package(AES_ROOT)
    assert out["gate_a_pass"] is False
    assert "SPEC_VERIFIER_IDENTITY_ROLE_MISMATCH" in out["verifier_errors"]


def test_r11_m3_owner_trust_store_rejects_empty_principal_and_bad_pem(tmp_path, monkeypatch):
    anchors = tmp_path / "anchors"
    anchors.mkdir()
    monkeypatch.setattr(trust_anchors, "ANCHORS_DIR", anchors)
    _priv, pub = signing.generate_keypair_pem()
    trust_anchors.write_pinned_json("owner-decision-trust-store.json", {
        "schema_version": 1, "kind": "AES_PEV3_OWNER_TRUST_STORE",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "keys": [{"key_id": "k1", "principal": "", "public_key_pem": pub}],
    })
    with pytest.raises(ValueError) as exc:
        fg.load_owner_trust_store()
    assert "PRINCIPAL_EMPTY" in str(exc.value)
    trust_anchors.write_pinned_json("owner-decision-trust-store.json", {
        "schema_version": 1, "kind": "AES_PEV3_OWNER_TRUST_STORE",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "keys": [{"key_id": "k1", "principal": "owner",
                  "public_key_pem": "-----BEGIN PUBLIC KEY-----\nbad\n-----END PUBLIC KEY-----\n"}],
    })
    with pytest.raises(ValueError) as exc2:
        fg.load_owner_trust_store()
    assert "PUBLIC_KEY_INVALID" in str(exc2.value)
    trust_anchors.write_pinned_json("owner-decision-trust-store.json", {
        "schema_version": 1, "kind": "AES_PEV3_OWNER_TRUST_STORE",
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "keys": [{"key_id": "k1", "principal": "owner", "public_key_pem": pub}],
    })
    rows = fg.load_owner_trust_store()
    assert len(rows) == 1 and rows[0]["principal"] == "owner"


def test_direct_harness_registration_binds_model_and_readonly_surface():
    settings_path = (WORKSPACE / "fleet/seat2-claude-code/claude/profile-readonly/"
                     "settings.json")
    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    refs = [{"path": settings_path.relative_to(WORKSPACE).as_posix(),
             "sha256": hashlib.sha256(settings_path.read_bytes()).hexdigest()}]
    reg = dh.build_direct_harness_registration(
        settings, wrapper_version="2.1.314",
        token_source="env:OPENCODE_API_KEY", source_refs=refs)
    assert reg["ok"] is True, reg["errors"]
    assert dh.verify_direct_harness_registration(reg)["ok"] is True
    bad = json.loads(json.dumps(settings))
    bad["model"] = "other-model"
    reg_bad = dh.build_direct_harness_registration(
        bad, wrapper_version="2.1.314",
        token_source="env:OPENCODE_API_KEY", source_refs=refs)
    assert reg_bad["ok"] is False and "HARNESS_MODEL_MISMATCH" in reg_bad["errors"]
    bad2 = json.loads(json.dumps(settings))
    bad2["permissions"]["allow"].append("Bash")
    reg_bad2 = dh.build_direct_harness_registration(
        bad2, wrapper_version="2.1.314",
        token_source="env:OPENCODE_API_KEY", source_refs=refs)
    assert reg_bad2["ok"] is False
    assert "HARNESS_READONLY_ALLOWLIST_MISMATCH" in reg_bad2["errors"]


def test_rp1_05_preverified_package_has_hashes_and_rollback(tmp_path):
    src1 = tmp_path / "src1.txt"
    src2 = tmp_path / "src2.txt"
    src1.write_text("source one\n", encoding="utf-8")
    src2.write_text("source two\n", encoding="utf-8")
    pf_body = {
        "schema_version": 1, "kind": "AES_PEV3_TRUST_PREFLIGHT",
        "ok": True, "checks": [], "failed_checks": [],
        "elevation_required": False, "tree_drift": None,
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
        "policy_version": "PEV3-P1-TRUST-1",
    }
    pf_body["preflight_digest"] = trs.cdigest(pf_body)
    ops = [
        {"op_id": "OP1", "source": str(src1), "target": str(tmp_path / "dst1"),
         "backup_target": str(tmp_path / "backup1"), "requires_admin": True,
         "expected_pre_hash": None, "expected_post_hash": trs._sha(src1)},
        {"op_id": "OP2", "source": str(src2), "target": str(tmp_path / "dst2"),
         "backup_target": str(tmp_path / "backup2"), "requires_admin": True,
         "expected_pre_hash": None, "expected_post_hash": trs._sha(src2)},
    ]
    pkg = trs.build_preverified_install_package(
        tmp_path, operations=ops, preflight=pf_body, now="2026-12-29T00:00:00Z")
    assert pkg["elevation_permitted"] is True
    for op in pkg["operations"]:
        assert op["source_sha256"] and op["backup_target"]
    phase0 = trs.phase0_check(pkg, tmp_path)
    assert phase0["ok"] is True and phase0["writes_performed"] == 0
    tampered = json.loads(json.dumps(pkg))
    tampered["operations"][0]["source_sha256"] = "0" * 64
    tampered["package_digest"] = trs.cdigest(
        {k: v for k, v in tampered.items() if k != "package_digest"})
    assert trs.phase0_check(tampered, tmp_path)["ok"] is False


def test_installed_tree_digest_and_three_site_disposition(tmp_path):
    plugin = tmp_path / "plugin"
    (plugin / "runtime").mkdir(parents=True)
    (plugin / "plugin.json").write_text(
        json.dumps({"version": "1.1.2", "buildRevision": BUILD_REVISION}),
        encoding="utf-8")
    (plugin / "runtime" / "x.txt").write_text("x\n", encoding="utf-8")
    mapping = inst.installed_tree_mapping(plugin)
    pin = {
        "version": "1.1.2", "build_revision": BUILD_REVISION,
        "plugin_tree_sha256": inst.tree_digest_files(mapping),
        "file_count": len(mapping),
    }
    ok = inst.verify_installed_tree(plugin, pin)
    assert ok["ok"] is True
    (plugin / "runtime" / "x.txt").write_text("tampered\n", encoding="utf-8")
    bad = inst.verify_installed_tree(plugin, pin)
    assert bad["ok"] is False and "INSTALLED_PLUGIN_TREE_MISMATCH" in bad["errors"]
    disp = inst.three_site_version_disposition(WORKSPACE, AES_ROOT)
    assert disp["parity_claimed"] is False
    assert disp["all_three_same_version"] is False
    assert disp["sites"]["vm_muse"]["status"] == "UNREACHABLE_UNVERIFIED"
    # The install refresh brought seat2 to P2, but card21's c21 rebuild is a
    # later revision.  Seat2 must be reported as drift while its observed
    # revision differs from the local pin, and must not be silently claimed as
    # parity; vm_muse remains separately disclosed as unreachable.
    seat2_obs = disp["sites"]["seat2_stable_mount"]
    seat2_in_drift = any(d["site"] == "seat2_stable_mount" for d in disp["drift"])
    assert seat2_in_drift == (seat2_obs.get("build_revision") != BUILD_REVISION)
    assert seat2_obs["version"] == "1.1.2"
    assert any(d["site"] == "vm_muse" for d in disp["drift"])


def test_four_transition_points_guard_remains_closed():
    manifest = json.loads(
        (AES_ROOT / "AMBP/governance/FOUR-TRANSITION-POINTS.json").read_text(encoding="utf-8"))
    assert tp.verify_transition_manifest(manifest)["ok"] is True
    assert tp.guard_opa_enforce("shadow")["ok"] is True
    assert tp.guard_opa_enforce("enforce")["ok"] is False
    assert tp.guard_cedar_runtime(runtime_install=True)["ok"] is False
    assert tp.guard_cedar_runtime(runtime_install=False)["ok"] is True
    facts = tp.guard_aikd_use("facts_only", {"semantic_pass": False,
                                             "local_unverified": True})
    assert facts["ok"] is True and facts["grade"] == "M"
    bad_facts = tp.guard_aikd_use("facts_only", {"semantic_pass": True})
    assert bad_facts["ok"] is False
    decision = tp.guard_aikd_use("decision", {"local_unverified": True})
    assert decision["ok"] is False and decision["grade"] == "S"
    hermes_bad = tp.guard_hermes_policy_write("hermes", "active-policy.json")
    assert hermes_bad["ok"] is False and hermes_bad["grade"] == "S"
    hermes_ok = tp.guard_hermes_policy_write(
        "hermes", "active-policy.json", protected_amendment_path=True,
        owner_or_two_countersigns=True, principal_receipt=True)
    assert hermes_ok["ok"] is True
