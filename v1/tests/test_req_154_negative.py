"""AC-AES-299 negative: missing/tampered/fallback/path escape fail closed."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "v1/tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "v1/tests"))

import intent_fidelity_e2e_support as e2e


def test_req_154_negative_missing_or_tampered_installed_artifact(tmp_path):
    installed = e2e.prepare_installed_root(tmp_path)
    (installed / "pa-ases-fde-stack" / "src" / "pa_ases" / "orerp_v1.py").unlink(missing_ok=True)
    # Remove a required new module -> import/provenance must fail closed.
    (installed / "aes" / "runtime" / "src" / "aes" / "intent_binding_v1.py").unlink()
    rec = e2e.run_installed_e2e(tmp_path / "run-missing", override_root=installed)
    assert rec["ok"] is False


def test_req_154_negative_symlink_workspace_fallback_rejected(tmp_path):
    installed = e2e.prepare_installed_root(tmp_path)
    target = installed / "aes" / "runtime" / "src" / "aes"
    shutil.rmtree(target)
    try:
        target.symlink_to(ROOT / "src" / "aes", target_is_directory=True)
    except OSError:
        # On Windows without symlink privilege, emulate a workspace-path
        # escape with a junction-like marker file and expect the path check.
        target.mkdir(parents=True)
        (target / "__init__.py").write_text(
            f"__path__ = [{str(ROOT / 'src' / 'aes')!r}]\n", encoding="utf-8")
    rec = e2e.run_installed_e2e(tmp_path / "run-link", override_root=installed)
    assert rec["ok"] is False


def test_req_154_negative_no_grant_never_claims_published(tmp_path):
    rec = e2e.run_installed_e2e(tmp_path)
    assert rec["ok"] is True
    assert rec["release_status"] == "RELEASED_V1_1_2_AMBP_R20_MAIN_LOCAL_TEST_ENV_ONLY"
    assert rec["release_grant"] is None
    assert rec["host_authenticity_verified"] is False


def test_req_154_negative(tmp_path):
    test_req_154_negative_missing_or_tampered_installed_artifact(tmp_path)
