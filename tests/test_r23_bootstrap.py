"""P0-8 reviewer-gate bootstrap package + doctor readiness behavior tests."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from aes.r23 import bootstrap_control as bc
from aes.r23 import readiness, review_gate

ROOT = Path(__file__).resolve().parents[1]
BOOT = ROOT / "bootstrap"
DIST_BOOT = ROOT / "plugin-dist/aes/runtime/bootstrap"


def _mk_key():
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    key = ec.generate_private_key(ec.SECP256R1())
    pem = key.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo).decode("ascii")
    return key, pem


def _write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def _fixture(tmp_path: Path, *, domain: str = "TESTHOST",
             tamper_logon: bool = False) -> dict:
    root = tmp_path / "ProgramDataAES"
    ws = tmp_path / "workspace"
    ws.mkdir(parents=True, exist_ok=True)
    key1, pem1 = _mk_key()
    key2, pem2 = _mk_key()
    sid1, sid2 = "S-1-5-21-1-2-3-1009", "S-1-5-21-1-2-3-1010"
    thumb1 = review_gate.public_key_thumbprint(pem1)
    thumb2 = review_gate.public_key_thumbprint(pem2)
    trust = {
        "schema_version": 1,
        "kind": review_gate.TRUST_KIND,
        "created_at": "2026-12-27T00:00:00Z",
        "reviewers": {
            "R1_STRUCTURAL": {
                "role": "R1_STRUCTURAL", "principal": "AESReviewerR1",
                "os_identity": f"{domain}\\AESReviewerR1", "os_sid": sid1,
                "key_id": "AESReviewerR1-r23-20261227",
                "key_thumbprint": thumb1, "public_key_pem": pem1,
                "key_provider": "Microsoft Software Key Storage Provider",
                "key_name": "AESReviewerR1-r23-20261227",
                "algorithm": "ECDSA-P256-SHA256", "non_exportable_os_key": True,
                "os_principal_verified": True, "revoked": False,
            },
            "R2_ADVERSARIAL": {
                "role": "R2_ADVERSARIAL", "principal": "AESReviewerR2",
                "os_identity": f"{domain}\\AESReviewerR2", "os_sid": sid2,
                "key_id": "AESReviewerR2-r23-20261227",
                "key_thumbprint": thumb2, "public_key_pem": pem2,
                "key_provider": "Microsoft Software Key Storage Provider",
                "key_name": "AESReviewerR2-r23-20261227",
                "algorithm": "ECDSA-P256-SHA256", "non_exportable_os_key": True,
                "os_principal_verified": True, "revoked": False,
            },
        },
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
    }
    trust_path = root / readiness.TRUST_STORE_REL
    _write(trust_path, trust)
    digest = review_gate.canonical_digest(trust)
    sha = hashlib.sha256(trust_path.read_bytes()).hexdigest()
    _write(root / readiness.TRUST_PIN_REL, {
        "schema_version": 1, "kind": "AES_REVIEWER_TRUST_STORE_PIN",
        "created_at": "2026-12-27T00:00:00Z", "trust_store_path": str(trust_path),
        "trust_store_digest": digest, "trust_store_sha256": sha,
        "reviewer_roles": ["R1_STRUCTURAL", "R2_ADVERSARIAL"],
        "claim_ceiling": "TEST_ENV_ONLY", "host_authenticity_verified": False,
    })
    _write(root / readiness.BOOTSTRAP_CONFIG_REL, {
        "schema_version": 2, "kind": "AES_REVIEWER_BOOTSTRAP_CONFIG",
        "runtime_kind": "APPX_CODEX_EXE",
        "codex_exe": str(ws / "codex-fixture.exe"),
        "codex_exe_sha256": hashlib.sha256(b"fixture-codex").hexdigest(),
        "credential_mode": "Password", "workspace": str(ws),
        "program_root": str(root), "domain": domain,
    })
    (ws / "codex-fixture.exe").write_bytes(b"fixture-codex")
    for role, account, sid, thumb, pem in (
            ("R1", "AESReviewerR1", sid1, thumb1, pem1),
            ("R2", "AESReviewerR2", sid2, thumb2, pem2)):
        _write(root / f"review-output/{role}/public-key.json", {
            "schema_version": 1, "kind": "AES_REVIEWER_CNG_PUBLIC_KEY",
            "role": role, "account": account, "os_identity": f"{domain}\\{account}",
            "os_sid": sid, "key_name": f"{account}-r23-20261227",
            "key_thumbprint": thumb, "non_exportable": True,
            "private_export_denied": True, "export_policy": "None",
            "public_key_pem": pem,
        })
    rights = ["SeBatchLogonRight", "SeDenyInteractiveLogonRight",
              "SeDenyNetworkLogonRight", "SeDenyRemoteInteractiveLogonRight"]
    if tamper_logon:
        rights = rights + ["SeInteractiveLogonRight"]
    inputs = {
        "domain": domain, "elevated_identity": f"{domain}\\user",
        "accounts": {
            "AESReviewerR1": {"sid": sid1, "enabled": True,
                              "groups": ["Users", "AESReviewers"],
                              "logon_rights": rights},
            "AESReviewerR2": {"sid": sid2, "enabled": True,
                              "groups": ["Users", "AESReviewers"],
                              "logon_rights": rights},
        },
        "tasks": {
            "AES-Reviewer-R1-Keygen": {
                "task_name": "AES-Reviewer-R1-Keygen", "user_id": f"{domain}\\AESReviewerR1",
                "logon_type": "Password", "run_level": "Limited",
                "sddl": f"O:BAG:S-1-5-21-1-2-3-513D:(A;ID;0x1f019f;;;BA)(A;ID;0x1f019f;;;SY)(A;ID;FA;;;BA)(A;;FR;;;{sid1})"},
            "AES-Reviewer-R1-Review": {
                "task_name": "AES-Reviewer-R1-Review", "user_id": f"{domain}\\AESReviewerR1",
                "logon_type": "Password", "run_level": "Limited",
                "sddl": f"O:BAG:S-1-5-21-1-2-3-513D:(A;ID;0x1f019f;;;BA)(A;ID;0x1f019f;;;SY)(A;ID;FA;;;BA)(A;;FR;;;{sid1})"},
            "AES-Reviewer-R2-Keygen": {
                "task_name": "AES-Reviewer-R2-Keygen", "user_id": f"{domain}\\AESReviewerR2",
                "logon_type": "Password", "run_level": "Limited",
                "sddl": f"O:BAG:S-1-5-21-1-2-3-513D:(A;ID;0x1f019f;;;BA)(A;ID;0x1f019f;;;SY)(A;ID;FA;;;BA)(A;;FR;;;{sid2})"},
            "AES-Reviewer-R2-Review": {
                "task_name": "AES-Reviewer-R2-Review", "user_id": f"{domain}\\AESReviewerR2",
                "logon_type": "Password", "run_level": "Limited",
                "sddl": f"O:BAG:S-1-5-21-1-2-3-513D:(A;ID;0x1f019f;;;BA)(A;ID;0x1f019f;;;SY)(A;ID;FA;;;BA)(A;;FR;;;{sid2})"},
        },
        "acls": {"trust_dir": "fixture", "gate_dir": "fixture"},
        "workspace_acl": "fixture",
    }
    rec = readiness.build_readiness_receipt(root, workspace=ws, inputs=inputs)
    _write(root / readiness.READINESS_RECEIPT_REL, rec)
    return {"root": root, "ws": ws, "receipt": rec, "trust": trust,
            "trust_path": trust_path, "inputs": inputs}


def test_p0_08_bootstrap_package_is_carried_and_parameterized():
    for name in readiness.BOOTSTRAP_FILES:
        assert (BOOT / name).is_file(), f"repo bootstrap missing {name}"
    assert (BOOT / "common.ps1").is_file()
    assert DIST_BOOT.is_dir(), "plugin-dist missing runtime/bootstrap"
    for name in readiness.BOOTSTRAP_FILES:
        assert (DIST_BOOT / name).is_file(), f"plugin-dist bootstrap missing {name}"
        assert (BOOT / name).read_bytes() == (DIST_BOOT / name).read_bytes()
    # No hardcoded construction workspace or bundled-runtime Python path.
    for p in BOOT.iterdir():
        if p.is_file():
            text = p.read_text(encoding="utf-8", errors="replace")
            assert "C:\\Projects\\" not in text, f"hardcoded C:\\Projects in {p.name}"
            assert "OpenAI.CodexPrimaryRuntime" not in text, f"hardcoded runtime path in {p.name}"
            assert "WindowsApps" not in text, f"hardcoded WindowsApps path in {p.name}"
    # Doctor required paths include the bootstrap package.
    from aes.runtime_distribution import inspect_aes_distribution
    dist = inspect_aes_distribution(ROOT)
    assert dist["ok"] is True, dist["errors"]
    assert not [e for e in dist["errors"] if "BOOTSTRAP" in e]
    # Parameterization and single-entry CLI surface.
    script = (BOOT / "bootstrap-reviewers.ps1").read_text(encoding="utf-8")
    for token in ("-Workspace", "-ProgramRoot", "-PythonExe", "-CodexExe",
                  "-CodexExeSha256", "-Remove", "DryRun"):
        assert token in script
    assert "-NodeExe" not in script and "-CodexJs" not in script
    cfg_text = (BOOT / "02_scheduler_keys_trust.ps1").read_text(encoding="utf-8")
    assert "node_exe" not in cfg_text and "codex_js" not in cfg_text
    assert "runtime_kind" in cfg_text and "APPX_CODEX_EXE" in cfg_text
    from aes.cli import build_parser
    parser = build_parser()
    ns = parser.parse_args(["bootstrap-reviewers", "--dry-run"])
    assert ns.cmd == "bootstrap-reviewers" and ns.dry_run is True
    doctor_ns = parser.parse_args(["doctor", "--skip-reviewer-gate"])
    assert doctor_ns.skip_reviewer_gate is True
    # README / AGENTS plain-language install section.
    for fname in ("README.md", "AGENTS.md"):
        text = (ROOT / fname).read_text(encoding="utf-8")
        for needle in ("bootstrap-reviewers", "本機生成", "不可複製", "UAC"):
            assert needle in text, f"{fname} missing {needle}"


def test_p0_08_readiness_green_then_tamper_red(tmp_path):
    fx = _fixture(tmp_path)
    good = readiness.check_reviewer_gate(fx["root"], live=False)
    assert good["ok"] is True, good["errors"]
    assert good["status"] == "READY"
    # (a) tamper trust store bytes -> pin digest + sha mismatch + receipt drift.
    trust = json.loads(fx["trust_path"].read_text(encoding="utf-8"))
    trust["claim_ceiling"] = "TAMPERED"
    fx["trust_path"].write_text(json.dumps(trust, indent=2) + "\n", encoding="utf-8")
    bad = readiness.check_reviewer_gate(fx["root"], live=False)
    assert bad["ok"] is False
    assert "TRUST_PIN_DIGEST_MISMATCH" in bad["errors"]
    assert "TRUST_PIN_SHA_MISMATCH" in bad["errors"]
    assert "READINESS_TRUST_DRIFT" in bad["errors"]
    assert any("trust-store.json" in r for r in bad["remediation"])
    # restore
    _write(fx["trust_path"], fx["trust"])
    assert readiness.check_reviewer_gate(fx["root"], live=False)["ok"] is True
    # (b) tamper readiness receipt -> digest mismatch.
    rp = fx["root"] / readiness.READINESS_RECEIPT_REL
    rec = json.loads(rp.read_text(encoding="utf-8"))
    rec["created_at"] = "2000-01-01T00:00:00Z"
    _write(rp, rec)
    bad2 = readiness.check_reviewer_gate(fx["root"], live=False)
    assert bad2["ok"] is False and "READINESS_RECEIPT_DIGEST_MISMATCH" in bad2["errors"]
    # (c) missing receipt -> red with remediation.
    rp.unlink()
    bad3 = readiness.check_reviewer_gate(fx["root"], live=False)
    assert bad3["ok"] is False and "READINESS_RECEIPT_MISSING" in bad3["errors"]
    assert "aes bootstrap-reviewers" in " ".join(bad3["remediation"])


def test_p0_08_logon_rights_and_task_acl_tamper_are_red(tmp_path):
    fx = _fixture(tmp_path, tamper_logon=True)
    assert fx["receipt"]["ok"] is False
    errs = " ".join(fx["receipt"]["errors"])
    assert "LOGON_RIGHT_FORBIDDEN:SeInteractiveLogonRight" in errs
    # task SDDL with an extra Main SID must fail closed.
    fx2 = _fixture(tmp_path / "b", tamper_logon=False)
    inputs = json.loads(json.dumps(fx2["inputs"]))
    sddl = inputs["tasks"]["AES-Reviewer-R1-Review"]["sddl"]
    inputs["tasks"]["AES-Reviewer-R1-Review"]["sddl"] = sddl.replace(
        "D:(", "D:(A;;FR;;;S-1-5-21-1-2-3-1000)(")
    rec = readiness.build_readiness_receipt(fx2["root"], workspace=fx2["ws"],
                                            inputs=inputs)
    assert any("TASK_SD_UNEXPECTED_PRINCIPAL" in e for e in rec["errors"])
    # wrong logon type / run level
    inputs2 = json.loads(json.dumps(fx2["inputs"]))
    inputs2["tasks"]["AES-Reviewer-R2-Review"]["logon_type"] = "S4U"
    inputs2["tasks"]["AES-Reviewer-R2-Review"]["run_level"] = "Highest"
    rec2 = readiness.build_readiness_receipt(fx2["root"], workspace=fx2["ws"],
                                             inputs=inputs2)
    assert "TASK_LOGON_TYPE_NOT_PASSWORD:AES-Reviewer-R2-Review" in rec2["errors"]
    assert "TASK_RUN_LEVEL_NOT_LIMITED:AES-Reviewer-R2-Review" in rec2["errors"]


def test_p0_08_bootstrap_dry_run_idempotent_plan_and_remove_listing(tmp_path):
    py = sys.executable
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    prog = tmp_path / "prog"
    ws = tmp_path / "alt-workspace"
    ws.mkdir()

    def run(*args):
        cp = subprocess.run([py, "-B", "-m", "aes", "bootstrap-reviewers", *args],
                            cwd=str(ROOT), capture_output=True, text=True,
                            encoding="utf-8", env=env, timeout=120)
        assert cp.stdout.strip(), cp.stderr
        return cp.returncode, json.loads(cp.stdout)

    rc, out = run("--dry-run", "--workspace", str(ws), "--program-root", str(prog))
    assert rc == 0 and out["ok"] is True and out["dry_run"] is True, out
    cfg = out["config"]
    assert cfg["workspace"] == str(ws) and cfg["program_root"] == str(prog)
    plan = out["plan"]
    assert plan["idempotent"] is True
    assert plan["credential_mode"] == "Password"
    assert plan["password_plaintext_written_to_disk"] is False
    assert plan["password_reset_after_keygen"] == "FORBIDDEN"
    assert plan["key_actions"]["R1"] == "create_via_keygen_task"
    assert plan["observed_files"]["trust_store"] is False
    assert not prog.exists(), "dry-run must not create OS state"
    # fresh alternate workspace path resolves and creates nothing (preflight
    # would raise a UAC; dry-run/remove listing must not).
    assert Path(cfg["python_exe"]).is_file()
    rc2, out2 = run("--remove", "--workspace", str(ws), "--program-root", str(prog))
    assert rc2 == 0 and out2["ok"] is True and out2["remove_listing_only"] is True
    plan2 = out2["plan"]
    assert plan2["executed"] is False and plan2["requires_elevation"] is True
    assert set(plan2["items"]["local_accounts"]) == {"AESReviewerR1", "AESReviewerR2"}
    assert len(plan2["items"]["scheduled_tasks"]) == 4
    assert any("trust" in d for d in plan2["items"]["directories"])
    assert not prog.exists(), "remove listing must not delete or create anything"
    # preflight (non-elevated) is green for the fresh alternate path and never
    # touches accounts; it also enforces no hardcoded workspace.
    cfg_obj = bc.resolve_bootstrap_config(workspace=str(ws), program_root=str(prog))
    pre = bc.preflight(cfg_obj)
    assert pre["ok"] is True, pre["errors"]
    assert pre["checks"]["workspace"] is True
    assert pre["checks"]["existing_state"]["trust_store"] is False
    assert pre["checks"]["codex_exe"]["ok"] is True
    assert pre["checks"]["codex_exe"]["runtime_kind"] == "APPX_CODEX_EXE"
    # Existing provisioned state => plan flips to verify/skip, never regenerate.
    prov = bc.preflight(bc.resolve_bootstrap_config(
        workspace=str(ws), program_root=r"C:\ProgramData\AES"))
    if prov["checks"]["existing_state"]["public_key_R1"]:
        plan_live = bc.bootstrap_plan(bc.resolve_bootstrap_config(
            workspace=str(ws), program_root=r"C:\ProgramData\AES"))
        assert plan_live["key_actions"]["R1"] == "verify_existing_key_no_regenerate"
        assert plan_live["trust_actions"]["trust_store"] == \
            "verify_existing_pin_no_rewrite"


def test_p0_08_doctor_reviewer_gate_fails_closed_on_tamper(tmp_path):
    fx = _fixture(tmp_path)
    trust = json.loads(fx["trust_path"].read_text(encoding="utf-8"))
    trust["claim_ceiling"] = "TAMPERED"
    fx["trust_path"].write_text(json.dumps(trust, indent=2) + "\n", encoding="utf-8")
    py = sys.executable
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["AES_REVIEWER_PROGRAM_ROOT"] = str(fx["root"])

    def run(*args):
        cp = subprocess.run([py, "-B", "-m", "aes", "doctor", *args],
                            cwd=str(ROOT), capture_output=True, text=True,
                            encoding="utf-8", env=env, timeout=180)
        return cp.returncode, json.loads(cp.stdout)

    # Explicit test flag keeps the pre-existing doctor contract green.
    rc0, ok0 = run("--skip-reviewer-gate")
    assert rc0 == 0 and ok0["ok"] is True
    # Default doctor is fail-closed with explicit error code + fix command.
    rc1, bad = run()
    assert rc1 == 1 and bad["ok"] is False
    gate = bad["checks"]["reviewer_gate"]
    assert gate["ok"] is False and gate["status"] == "NOT_READY"
    assert "TRUST_PIN_DIGEST_MISMATCH" in gate["errors"]
    assert any("aes bootstrap-reviewers" in r or "trust-store.json" in r
               for r in gate["remediation"])
