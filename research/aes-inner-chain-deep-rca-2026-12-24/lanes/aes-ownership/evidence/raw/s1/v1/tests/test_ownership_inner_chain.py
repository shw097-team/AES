"""Ownership regression: canonical v1 domain code lives in child runtimes.

AES keeps thin stable import adapters for its control plane; OIRP/compiler/
SBB/knowledge/FDE/delivery implementations must resolve from the owning
CKRS or PA-ASES runtime rather than a duplicate copy inside AES.
"""
from __future__ import annotations

from pathlib import Path

from aes import (
    compiler_v1, delivery_v1, fde_v1, knowledge_v1, oirp_v1, sbb_v1,
    trust_anchors,
)


ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT.parent


def test_owner_modules_resolve_to_inner_chain_files():
    expected = {
        knowledge_v1: "AES-CKRS",
        oirp_v1: "AES-PA-ASES",
        compiler_v1: "AES-PA-ASES",
        sbb_v1: "AES-PA-ASES",
        fde_v1: "AES-PA-ASES",
        delivery_v1: "AES-PA-ASES",
    }
    for module, owner in expected.items():
        impl_file = Path(module._impl.__file__).resolve()
        assert owner in impl_file.parts, (module.__name__, impl_file)
        assert impl_file.is_file()


def test_facades_do_not_copy_domain_implementations():
    forbidden = {
        "knowledge_v1": ("class KnowledgeStore", "def validate_rrr"),
        "oirp_v1": ("def ingest_sources", "def delta_impact"),
        "compiler_v1": ("def validate_bundle_v1", "def compile_path_receipt"),
        "sbb_v1": ("def validate_registry_collection", "def verify_dual_consumption"),
        "fde_v1": ("def validate_rca", "def nine_gate_receipt"),
        "delivery_v1": ("def build_sha256sums", "def install_plugin"),
    }
    for name, tokens in forbidden.items():
        text = (ROOT / "src" / "aes" / f"{name}.py").read_text(encoding="utf-8")
        for token in tokens:
            assert token not in text, f"{name} still contains {token}"


def test_fde_parser_and_child_runtime_availability():
    assert trust_anchors.pytest_summary_allowed.__module__ == "pa_ases.assure_v1"
    assert (WORKSPACE / "AES-CKRS/plugin-dist/ckrs/scripts/ckrs_runtime/knowledge_v1.py").is_file()
    for name in ("oirp_v1.py", "compiler_v1.py", "sbb_v1.py",
                 "fde_v1.py", "delivery_v1.py", "assure_v1.py"):
        assert (WORKSPACE / "AES-PA-ASES/src/pa_ases" / name).is_file()
