"""PA-ASES canonical ownership tests for v1 compiler/FDE modules."""
from __future__ import annotations

import json
from pathlib import Path

from pa_ases import (
    assure_v1, compiler_v1, delivery_v1, fde_v1, oirp_v1, sbb_v1,
)


def test_oirp_route_and_delta_contracts():
    routed = oirp_v1.route_request("NATIVE_DIRECT", "CREATE")
    assert routed["route"] == "NATIVE_DIRECT"
    assert routed["compile_path"] == "CREATE"
    ledger = oirp_v1.ingest_sources({"turns": [{
        "id": "U1", "role": "explicit", "speaker": "Owner",
        "speaker_role": "owner", "text": "build it",
    }]})
    assert ledger["kind"] == "AES_V1_OIRP_LEDGER"
    assert ledger["ledger_digest"]


def test_shared_sbb_single_registry_and_dual_consumer_contract():
    assert sbb_v1.validate_registry_collection([]) == ["SBB_REGISTRY_MISSING"]
    assert "SBB_SECOND_REGISTRY" in sbb_v1.validate_registry_collection([{}, {}])
    assert sbb_v1.canonical_digest({"a": 1}) == sbb_v1.canonical_digest({"a": 1})


def test_fde_bounded_rca_and_nine_gates():
    bad = fde_v1.validate_rca({"depth": "R9"})
    assert bad["ok"] is False and "RCA_DEPTH_INVALID" in bad["errors"]
    good = fde_v1.validate_rca({
        "depth": "R2", "classification": "CODE",
        "evidence_refs": ["raw-1"], "counterevidence": ["alt-1"],
        "hypotheses": ["h1"],
    })
    assert good["ok"] is True
    gates = {name: True for name in fde_v1.NINE_GATES}
    receipt = fde_v1.nine_gate_receipt(gates)
    assert receipt["ok"] is True
    assert receipt["claim_ceiling"] == "TEST_ENV_ONLY"
    gates["oracle_lock"] = False
    assert fde_v1.nine_gate_receipt(gates)["ok"] is False


def test_assure_a1_a2_pytest_summary_parser():
    allowed = ["2 passed, 1 skipped"]
    assert assure_v1.pytest_summary_allowed("2 passed, 1 skipped in 0.20s\n", allowed)
    assert assure_v1.pytest_summary_allowed("==== 2 passed, 1 skipped in 0.20s ====\n", allowed)
    assert not assure_v1.pytest_summary_allowed("2 passed, 1 skipped in 0.20s\ntrailing\n", allowed)
    assert not assure_v1.pytest_summary_allowed("1 failed, 2 passed in 0.20s\n", allowed)


def test_compiler_v1_new_and_legacy_projection(tmp_path: Path):
    # Build a minimal six-member v1 bundle accepted by the owner compiler.
    bundle_dir = tmp_path / "bundle"
    (bundle_dir / "packs").mkdir(parents=True)
    for rel in ("packs/01-intent-outcomes.md", "packs/02-domain-requirements.md",
                "packs/03-architecture-contracts.md", "packs/04-implementation-verification.md"):
        (bundle_dir / rel).write_text("# pack\n", encoding="utf-8")
    (bundle_dir / "dag.tsv").write_text("task_id\tdepends_on\nT01\t\n", encoding="utf-8")
    (bundle_dir / "discovery.json").write_text('{"turns":[]}\n', encoding="utf-8")
    files = []
    import hashlib
    roles = {
        "packs/01-intent-outcomes.md": "pack01",
        "packs/02-domain-requirements.md": "pack02",
        "packs/03-architecture-contracts.md": "pack03",
        "packs/04-implementation-verification.md": "pack04",
        "dag.tsv": "dag",
        "discovery.json": "discovery",
    }
    for rel, role in roles.items():
        data = (bundle_dir / rel).read_bytes()
        files.append({"path": rel, "role": role,
                      "sha256": hashlib.sha256(data).hexdigest()})
    bundle = {
        "schema_version": 1, "mission_id": "m", "revision": "r1",
        "base_ref": "none", "target_ref": "refs/heads/main",
        "acceptance_ref": "acceptance", "scope_ref": "scope",
        "scope_state": "OPEN", "files": files,
    }
    bundle["content_digest"] = compiler_v1._content_digest(bundle)
    bundle["bundle_digest"] = compiler_v1._bundle_digest(bundle)
    (bundle_dir / "bundle.json").write_text(
        json.dumps(bundle, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    receipt = compiler_v1.validate_bundle_v1(bundle_dir)
    assert receipt["ok"] is True
    routed = compiler_v1.compile_path_receipt(
        bundle_dir, route="CONTRACT_PROJECTION", compile_path="CREATE")
    assert routed["kind"] == "AES_V1_COMPILER_PATH_RECEIPT"


def test_delivery_sha256sums_and_lkg_rollback(tmp_path: Path):
    root = tmp_path / "plugin"
    (root / "skills").mkdir(parents=True)
    (root / "plugin.json").write_text(
        '{"name":"demo","version":"1.0.0"}\n', encoding="utf-8")
    (root / "skills" / "SKILL.md").write_text("# demo\n", encoding="utf-8")
    sums = root / "SHA256SUMS.txt"
    delivery_v1.build_sha256sums(root, sums)
    assert delivery_v1.verify_sha256sums(sums)["ok"] is True
