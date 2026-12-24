"""R23: stable content identity alongside the historical digests."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pa_ases.bundle import build_bundle, content_digest, content_matches, validate_bundle
from pa_ases.compiler import revise
from pa_ases.deliver import build_dist, content_dist_digest, install, verify_install
from pa_ases.util import PaAsesError, canonical_json, sha256_bytes

PRODUCT = Path(__file__).resolve().parents[1]
PACKS = {f"pack0{i}": f"# pack {i}\n" for i in range(1, 5)}
DAG = [{"task_id": "S01", "depends_on": "", "write_scope": "a", "expected": "x"}]


def make(out):
    return build_bundle(
        out, mission_id="M", revision="r1", base_ref="empty", target_ref="t",
        acceptance_ref="a", scope_ref="s", packs=PACKS, dag_rows=DAG,
        source_refs=[{"turn": "T1", "role": "explicit"}])


def test_compile_twice_same_content(tmp_path):
    a = make(tmp_path / "a")
    b = make(tmp_path / "b")
    assert a["content_digest"] == b["content_digest"]
    assert validate_bundle(tmp_path / "a")["content_digest"] == a["content_digest"]


def test_revise_twice_same_content(tmp_path):
    base = tmp_path / "base"
    make(base)
    change = {"reason": "r", "affected_cases": ["X"], "revision": "r1+1",
              "source_refs": ["R"]}
    first = revise(base, change, tmp_path / "v1")
    second = revise(base, change, tmp_path / "v2")
    assert first["bundle"]["content_digest"] == second["bundle"]["content_digest"]
    assert (tmp_path / "v1/revision.json").read_bytes() == \
        (tmp_path / "v2/revision.json").read_bytes()


def test_legacy_bundle_without_content_digest_validates(tmp_path):
    out = tmp_path / "legacy"
    doc = make(out)
    doc.pop("content_digest")
    doc.pop("bundle_digest")
    doc["bundle_digest"] = sha256_bytes(canonical_json(doc).encode())
    (out / "bundle.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    assert validate_bundle(out)["bundle_digest"] == doc["bundle_digest"]


def test_stale_content_digest_is_detectable(tmp_path):
    out = tmp_path / "t"
    doc = make(out)
    doc["content_digest"] = "0" * 64
    doc.pop("bundle_digest")
    doc["bundle_digest"] = sha256_bytes(canonical_json(doc).encode())
    (out / "bundle.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    validated = validate_bundle(out)
    assert content_matches(validated) is False


def test_dist_content_stable_and_install_works(tmp_path):
    first = build_dist(PRODUCT, tmp_path / "d1")
    second = build_dist(PRODUCT, tmp_path / "d2")
    assert first["content_digest"] == second["content_digest"]
    receipt = install(tmp_path / "d1", tmp_path / "home")
    assert all(r["ok"] for r in receipt["readback"])
    assert verify_install(tmp_path / "home")["ok"] is True


def test_stale_dist_content_digest_is_detectable(tmp_path):
    build_dist(PRODUCT, tmp_path / "d")
    mpath = tmp_path / "d/dist-manifest.json"
    doc = json.loads(mpath.read_text(encoding="utf-8"))
    doc["content_digest"] = "0" * 64
    doc.pop("dist_digest")
    doc["dist_digest"] = sha256_bytes(canonical_json(doc).encode())
    mpath.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    install(tmp_path / "d", tmp_path / "home")
    assert content_dist_digest(doc) != doc["content_digest"]


SRC = "a" * 40


def test_formal_install_requires_release_gate(tmp_path):
    build_dist(PRODUCT, tmp_path / "d", source_commit=SRC)
    with pytest.raises(PaAsesError) as exc:
        install(tmp_path / "d", tmp_path / "home", release_class="full")
    assert exc.value.code == "RELEASE_GATE_MISSING"


def test_formal_install_refuses_wrong_subject(tmp_path):
    build_dist(PRODUCT, tmp_path / "d", source_commit=SRC)
    gate = {"subject": "b" * 40, "verdict": "ADMIT", "releasable": True}
    with pytest.raises(PaAsesError) as exc:
        install(tmp_path / "d", tmp_path / "home", release_gate=gate,
                release_class="full")
    assert exc.value.code == "RELEASE_GATE_SUBJECT"


def test_formal_install_admits_matching_gate(tmp_path):
    manifest = build_dist(PRODUCT, tmp_path / "d", source_commit=SRC)
    # R38: a formal install needs the sealed, class-bound verdict that
    # release_gate emits for this exact distribution, not a bare JSON claim.
    gate = {"schema_version": 1, "kind": "RELEASE_GATE_VERDICT", "subject": SRC,
            "verdict": "ADMIT", "releasable": True, "phase": "FINAL",
            "scope": "product-r312-full", "release_class": "full",
            "dist_digest": manifest["dist_digest"],
            "evaluated_at": datetime.now(timezone.utc).isoformat(),
            "max_age_hours": 72,
            "full_prequal": {"cases": 291, "case_set_sha256": "f" * 64}}
    body = {k: v for k, v in gate.items() if k != "gate_digest"}
    gate["gate_digest"] = sha256_bytes(canonical_json(body).encode("utf-8"))
    receipt = install(tmp_path / "d", tmp_path / "home", release_gate=gate,
                      release_class="full")
    assert receipt["formal"] is True and receipt["gate_checked"] is True
    assert receipt["source_commit"] == SRC


def test_candidate_install_is_not_formal(tmp_path):
    build_dist(PRODUCT, tmp_path / "d", source_commit=SRC)
    receipt = install(tmp_path / "d", tmp_path / "home")
    assert receipt["formal"] is False and receipt["release_class"] == "candidate"
    assert receipt["gate_checked"] is False


def test_source_commit_is_provenance_not_content_identity(tmp_path):
    first = build_dist(PRODUCT, tmp_path / "d1", source_commit="a" * 40)
    second = build_dist(PRODUCT, tmp_path / "d2", source_commit="b" * 40)
    assert first["content_digest"] == second["content_digest"]
    assert first["dist_digest"] != second["dist_digest"]


def test_dist_text_is_lf_normalized_across_sources(tmp_path):
    product = tmp_path / "product"
    (product / "core").mkdir(parents=True)
    target = product / "core" / "note.txt"
    target.write_bytes(b"a\r\nb\r\n")
    (product / "delivery").mkdir()
    (product / "delivery" / "LICENSE").write_bytes(b"license\r\n")
    (product / "scripts").mkdir()
    (product / "scripts" / "run.ps1").write_bytes(b"echo hi\r\n")
    first = build_dist(product, tmp_path / "d1")
    target.write_bytes(b"a\nb\n")
    (product / "delivery" / "LICENSE").write_bytes(b"license\n")
    (product / "scripts" / "run.ps1").write_bytes(b"echo hi\n")
    second = build_dist(product, tmp_path / "d2")
    assert first["content_digest"] == second["content_digest"]
    assert (tmp_path / "d1" / "core" / "note.txt").read_bytes() == b"a\nb\n"
    assert (tmp_path / "d1" / "delivery" / "LICENSE").read_bytes() == b"license\n"
    assert (tmp_path / "d1" / "scripts" / "run.ps1").read_bytes() == b"echo hi\n"


def test_build_refuses_a_root_without_product_content(tmp_path):
    empty = tmp_path / "not-a-product"
    empty.mkdir()
    with pytest.raises(PaAsesError) as exc:
        build_dist(empty, tmp_path / "dist")
    assert exc.value.code == "NO_DISTRIBUTION_CONTENT"
    assert not (tmp_path / "dist" / "dist-manifest.json").exists()


def test_build_refuses_an_empty_member_list(tmp_path):
    product = tmp_path / "product"
    for name in ("core", "src", "delivery"):
        (product / name).mkdir(parents=True)
    with pytest.raises(PaAsesError) as exc:
        build_dist(product, tmp_path / "dist")
    assert exc.value.code == "EMPTY_DISTRIBUTION"


def test_verify_refuses_an_empty_installation(tmp_path):
    dest = tmp_path / "installed"
    dest.mkdir()
    body = {"schema_version": 1, "product": "x", "version": "0.1.0",
            "core_version": "c", "files": [], "file_count": 0,
            "created_at": "2026-12-10T00:00:00+08:00"}
    body["content_digest"] = content_dist_digest(body)
    body["dist_digest"] = sha256_bytes(canonical_json(body).encode("utf-8"))
    (dest / "dist-manifest.json").write_text(json.dumps(body), encoding="utf-8")
    out = verify_install(dest)
    assert out["ok"] is False
    assert out["problem"] == "EMPTY_DISTRIBUTION"


def test_install_refuses_an_empty_distribution(tmp_path):
    dist = tmp_path / "dist"
    dist.mkdir()
    body = {"schema_version": 1, "product": "x", "version": "0.1.0",
            "core_version": "c", "files": [], "file_count": 0,
            "created_at": "2026-12-10T00:00:00+08:00"}
    body["content_digest"] = content_dist_digest(body)
    body["dist_digest"] = sha256_bytes(canonical_json(body).encode("utf-8"))
    (dist / "dist-manifest.json").write_text(json.dumps(body), encoding="utf-8")
    with pytest.raises(PaAsesError) as exc:
        install(dist, tmp_path / "dest")
    assert exc.value.code == "EMPTY_DISTRIBUTION"
