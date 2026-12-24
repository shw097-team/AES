"""R2-P8 AIKD runtime positive/negative contract tests."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
CLI = PLUGIN_ROOT / "scripts" / "ckrs.py"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}


def run_cli(*args: str):
    proc = subprocess.run(
        [sys.executable, "-B", str(CLI), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        check=False, env=ENV)
    try:
        body = json.loads(proc.stdout)
    except Exception:  # noqa: BLE001
        body = None
    return proc, body


def canonical_bytes(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def full_corpus(domain: str = "open-protocol-spec") -> dict:
    quote = "ALPHA token 7319 MUST be validated before use."
    slots = {
        "source_scope": "spec section 1",
        "concepts": "token",
        "motivation": "prevent replay",
        "mechanism": "validation gate",
        "module": "validator",
        "sop": "check then accept",
        "technology": "protocol",
        "cases": "valid token accepted",
        "counter_cases": "stale token rejected",
        "risks": "replay",
        "interfaces": "validator interface",
        "ai_summary": "token MUST be validated",
    }
    return {
        "domain": domain,
        "sources": [{
            "source_id": "s1",
            "title": "Open protocol spec",
            "locator": "file:spec.md:1",
            "parse_status": "COMPLETE",
            "text": quote + "\nAdditional context line.",
        }],
        "terminology": [{
            "term": "token-7319",
            "original_design_motivation": "distinguish freshness from identity",
            "source_semantic_axis": "short-lived credential",
            "engineering_projection": "validated opaque value",
            "anti_flattening_rule": "do not reduce to password",
            "non_definition": "not a persistent identity",
            "locator": "file:spec.md:1",
            "version": "spec-v1",
            "owner_adjudication": "Owner: adjudicated",
            "aliases": ["alpha-token"],
        }],
        "eee": [{
            "id": "EEE-1",
            "title": "Token validation",
            "level": "EEE",
            "locator": "file:spec.md:1",
            "definition": "token validation definition",
            "mechanism": "token validation mechanism",
            "workflow": "token validation workflow",
            "example": "valid token",
            "risk": "stale token",
        }],
        "clusters": [{
            "cluster_id": "c1",
            "route": "DESIGN",
            "adopted": True,
            "capsule": {
                "definition": "token definition",
                "mechanism": "validation mechanism",
                "workflow": "check then accept",
                "example": "valid token",
                "risk": "replay",
                "route_out": "none",
                "interface": "validator",
                "evolution": "v1 only",
            },
            "prose": slots,
            "evidence": [{
                "source_id": "s1",
                "locator": "file:spec.md:1",
                "quote": quote,
                "confidence": 0.9,
            }],
        }],
        "model_persona": {
            "uses_model_distillation": False,
            "uses_persona_distillation": False,
        },
    }


def signed_verdict(score: float = 0.92,
                   evaluator: str = "independent-eval-1"):
    verdict = {
        "evaluator": evaluator,
        "blinded": True,
        "closed_book": True,
        "frozen_target": True,
        "closed_book_correct_rate": score,
        "critical_omissions": 0,
    }
    signature = {
        "scheme": "external-test-attachment",
        "signer": "external-evaluator",
        "signature": "external-signature-placeholder",
        "subject_sha256": sha_bytes(canonical_bytes(verdict)),
    }
    return verdict, signature


def write_json(path: Path, obj) -> Path:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    return path


def test_aikd_partial_preview_below_threshold_and_unsigned(tmp_path):
    corpus = write_json(tmp_path / "corpus.json", full_corpus())
    proc, body = run_cli("aikd-preview", "--input", str(corpus))
    assert proc.returncode == 0, proc.stderr
    assert body["ok"] is True and body["kind"] == "AIKDPreviewReceipt"
    result = body["result"]
    assert result["status"] == "PARTIAL_PREVIEW"
    assert result["partial_preview"] is True
    assert result["replacement_claim_allowed"] is False
    assert result["replacement"]["allowed"] is False
    assert result["coverage"]["source"]["complete"] is True
    assert result["coverage"]["semantic"]["complete"] is True
    assert result["coverage"]["body"]["complete"] is True
    assert result["nrtv"]["status"] == "NOT_RUN"
    assert result["nrtv"]["local_unverified"] is True
    # Below threshold with signature still only PARTIAL_PREVIEW.
    verdict, signature = signed_verdict(score=0.50)
    vf = write_json(tmp_path / "nr-attempt.json", {"verdict": verdict})
    # Use the low-score verdict directly with a valid binding signature.
    low_verdict = dict(verdict)
    low_sig = dict(signature,
                   subject_sha256=sha_bytes(canonical_bytes(low_verdict)))
    vpath = write_json(tmp_path / "low-verdict.json", low_verdict)
    spath = write_json(tmp_path / "low-signature.json", low_sig)
    proc2, body2 = run_cli(
        "aikd-replacement-check", "--input", str(corpus),
        "--nrtv-verdict", str(vpath), "--nrtv-signature", str(spath))
    assert proc2.returncode == 1
    assert body2["ok"] is False and body2["allowed"] is False
    r2 = body2["result"]
    assert r2["status"] == "PARTIAL_PREVIEW"
    assert "NRTV_THRESHOLD_NOT_MET" in r2["replacement"]["blocking_reasons"]
    assert r2["nrtv"]["signature_binding_ok"] is True
    assert vf.is_file()


def test_aikd_replacement_at_threshold_signed_and_artifacts_deterministic(
        tmp_path):
    corpus = write_json(tmp_path / "corpus.json", full_corpus())
    verdict, signature = signed_verdict(score=0.92)
    vpath = write_json(tmp_path / "nrtv-verdict.json", verdict)
    spath = write_json(tmp_path / "nrtv-signature.json", signature)
    out1 = tmp_path / "artifacts-1"
    proc, body = run_cli(
        "aikd-replacement-check", "--input", str(corpus),
        "--nrtv-verdict", str(vpath), "--nrtv-signature", str(spath),
        "--out", str(out1))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert body["ok"] is True and body["allowed"] is True
    assert body["status"] == "PASS_REPLACEMENT"
    result = body["result"]
    assert result["replacement_claim_allowed"] is True
    assert result["replacement"]["allowed"] is True
    assert result["replacement"]["threshold"] == 0.9
    assert all(result["replacement"]["gates"].values())
    assert result["replacement"]["hard_violations"] == []
    assert result["nrtv"]["signature_binding_ok"] is True
    assert result["nrtv"]["cryptographic_verification"] == (
        "NOT_PERFORMED_LOCAL_NO_TRUST_ROOT")
    assert result["model_persona_boundary"]["status"] == "NOT_APPLICABLE"
    assert result["model_persona_boundary"]["training_performed"] is False
    assert result["model_persona_boundary"][
        "persona_mimicry_performed"] is False
    assert result["deterministic"] is True
    assert len(result["routes"]) == 5
    assert len(result["capsules_and_prose"][0]["prose_slots"]) == 12
    for name in ("AIKD-RESULT.json", "AIKD-COVERAGE.json", "AIKD-OPEN.md"):
        assert (out1 / name).is_file(), name
    assert {a["name"] for a in body["artifacts"]} == {
        "AIKD-RESULT.json", "AIKD-COVERAGE.json", "AIKD-OPEN.md"}
    # Same input -> byte-identical report artifact.
    out2 = tmp_path / "artifacts-2"
    proc2, body2 = run_cli(
        "aikd-replacement-check", "--input", str(corpus),
        "--nrtv-verdict", str(vpath), "--nrtv-signature", str(spath),
        "--out", str(out2))
    assert proc2.returncode == 0
    assert body2["result"]["status"] == "PASS_REPLACEMENT"
    assert (out1 / "AIKD-RESULT.json").read_bytes() == (
        out2 / "AIKD-RESULT.json").read_bytes()
    out3 = tmp_path / "artifacts-3"
    proc3, body3 = run_cli(
        "aikd-evaluate", "--input", str(corpus),
        "--nrtv-verdict", str(vpath), "--nrtv-signature", str(spath),
        "--out", str(out3))
    assert proc3.returncode == 0
    assert body3["result"]["status"] == "PASS_REPLACEMENT"
    assert (out3 / "AIKD-COVERAGE.json").is_file()


def test_aikd_missing_consent_and_eee_boundary_refused(tmp_path):
    corpus_obj = full_corpus()
    corpus_obj["model_persona"] = {
        "uses_model_distillation": False,
        "uses_persona_distillation": True,
        "consent": {
            "consent_status": "GRANTED",
            "consent_ref": "consent-1",
            "subject": "subject-a",
            "scope": "doc-only",
            # revocation_ref, sharing_boundary and no_mimicry missing
        },
    }
    corpus = write_json(tmp_path / "consent-missing.json", corpus_obj)
    verdict, signature = signed_verdict()
    vpath = write_json(tmp_path / "v.json", verdict)
    spath = write_json(tmp_path / "s.json", signature)
    proc, body = run_cli(
        "aikd-replacement-check", "--input", str(corpus),
        "--nrtv-verdict", str(vpath), "--nrtv-signature", str(spath))
    assert proc.returncode == 1
    assert body["ok"] is False and body["allowed"] is False
    result = body["result"]
    assert result["status"] == "FAIL_REPLACEMENT"
    assert result["replacement"]["allowed"] is False
    assert "MODEL_PERSONA_CONSENT_BOUNDARY_INVALID" in (
        result["replacement"]["blocking_reasons"])
    assert any("CONSENT_FIELD_MISSING" in v
               for v in result["replacement"]["hard_violations"])
    # Providing complete consent fields clears the consent hard violation.
    complete = json.loads(corpus.read_text(encoding="utf-8"))
    complete["model_persona"]["consent"].update({
        "revocation_ref": "revocation-1",
        "sharing_boundary": "no-sharing",
        "no_mimicry": True,
        "owner_authorized": True,
        "revoked": False,
    })
    corpus_ok = write_json(tmp_path / "consent-ok.json", complete)
    proc_ok, body_ok = run_cli(
        "aikd-replacement-check", "--input", str(corpus_ok),
        "--nrtv-verdict", str(vpath), "--nrtv-signature", str(spath))
    assert proc_ok.returncode == 0, proc_ok.stdout + proc_ok.stderr
    assert body_ok["result"]["status"] == "PASS_REPLACEMENT"
    boundary = body_ok["result"]["model_persona_boundary"]
    assert boundary["status"] == "CONSENT_VALID"
    assert boundary["training_performed"] is False
    assert boundary["persona_mimicry_performed"] is False

    # EEE flattened / missing protected components is refused.
    eee_bad = full_corpus()
    eee_bad["eee"][0]["flattened"] = True
    eee_bad["eee"][0].pop("mechanism")
    eee_path = write_json(tmp_path / "eee-bad.json", eee_bad)
    proc_e, body_e = run_cli(
        "aikd-replacement-check", "--input", str(eee_path),
        "--nrtv-verdict", str(vpath), "--nrtv-signature", str(spath))
    assert proc_e.returncode == 1
    assert body_e["result"]["status"] == "FAIL_REPLACEMENT"
    assert body_e["result"]["replacement"]["allowed"] is False
    assert any("EEE_FLATTENED" in v for v in
               body_e["result"]["replacement"]["hard_violations"])
    # Missing EEE declaration cannot reach replacement either.
    eee_missing = full_corpus()
    eee_missing.pop("eee")
    eee_missing_path = write_json(tmp_path / "eee-missing.json", eee_missing)
    proc_m, body_m = run_cli(
        "aikd-replacement-check", "--input", str(eee_missing_path),
        "--nrtv-verdict", str(vpath), "--nrtv-signature", str(spath))
    assert proc_m.returncode == 1
    assert body_m["result"]["status"] == "PARTIAL_PREVIEW"
    assert body_m["result"]["replacement"]["allowed"] is False
    assert "EEE_BOUNDARY_NOT_PROTECTED" in (
        body_m["result"]["replacement"]["blocking_reasons"])


def test_aikd_non_aikd_corpus_supported_without_injected_vocabulary(tmp_path):
    corpus_obj = full_corpus(domain="http-token-spec")
    # No AIKD-specific example terms; runtime must not inject them.
    corpus = write_json(tmp_path / "non-aikd.json", corpus_obj)
    verdict, signature = signed_verdict()
    vpath = write_json(tmp_path / "v.json", verdict)
    spath = write_json(tmp_path / "s.json", signature)
    proc, body = run_cli(
        "aikd-preview", "--input", str(corpus),
        "--nrtv-verdict", str(vpath), "--nrtv-signature", str(spath))
    assert proc.returncode == 0, proc.stderr
    result = body["result"]
    assert result["domain"] == "http-token-spec"
    assert result["status"] == "PASS_REPLACEMENT"
    serialized = json.dumps(result, ensure_ascii=False)
    for forbidden in ("Kagura", "Phoetrix", "TRICAP", "語意膜"):
        assert forbidden not in serialized
    # Minimal generic partial corpus also runs without terminology/EEE.
    minimal = write_json(tmp_path / "minimal.json", {
        "domain": "generic-domain",
        "sources": [{"source_id": "g1", "locator": "file:g.md:1",
                     "text": "GENERIC-19 specification"}],
    })
    proc_m, body_m = run_cli("aikd-preview", "--input", str(minimal))
    assert proc_m.returncode == 0
    assert body_m["result"]["status"] == "PARTIAL_PREVIEW"
    assert body_m["result"]["coverage"]["source"]["complete"] is True
    assert body_m["result"]["coverage"]["semantic"]["denominator"] == 0


def test_aikd_nrtv_unsigned_is_local_unverified_not_replacement(tmp_path):
    corpus = write_json(tmp_path / "corpus.json", full_corpus())
    verdict, _ = signed_verdict(score=0.95)
    vpath = write_json(tmp_path / "unsigned-verdict.json", verdict)
    proc, body = run_cli(
        "aikd-replacement-check", "--input", str(corpus),
        "--nrtv-verdict", str(vpath))
    assert proc.returncode == 1
    assert body["ok"] is False and body["allowed"] is False
    result = body["result"]
    assert result["status"] == "PARTIAL_PREVIEW"
    assert result["replacement"]["allowed"] is False
    nrtv = result["nrtv"]
    assert nrtv["verdict_present"] is True
    assert nrtv["signature_present"] is False
    assert nrtv["signature_status"] == "ABSENT_LOCAL_UNVERIFIED"
    assert nrtv["local_unverified"] is True
    assert nrtv["gate_pass"] is False
    assert "NRTV_SIGNATURE_ABSENT_LOCAL_UNVERIFIED" in nrtv["gate_reasons"]
    # Optional interface does not block evaluate/preview.
    proc2, body2 = run_cli(
        "aikd-evaluate", "--input", str(corpus),
        "--nrtv-verdict", str(vpath))
    assert proc2.returncode == 0 and body2["ok"] is True
    assert body2["result"]["nrtv"]["local_unverified"] is True
