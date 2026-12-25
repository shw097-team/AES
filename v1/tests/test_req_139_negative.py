"""AC-AES-254 negative: missing/tampered artifact or workspace fallback fails."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "v1/tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "v1/tests"))

import intent_fidelity_e2e_support as e2e


def test_req_139_negative_missing_and_workspace_path_rejected(tmp_path):
    installed = e2e.prepare_installed_root(tmp_path)
    (installed / "ckrs/scripts/ckrs_runtime/knowledge_v1.py").unlink()
    rec = e2e.run_installed_e2e(tmp_path / "missing", override_root=installed)
    assert rec["ok"] is False
    installed2 = e2e.prepare_installed_root(tmp_path / "second")
    target = installed2 / "aes/runtime/src/aes"
    shutil.rmtree(target)
    try:
        target.symlink_to(ROOT / "src/aes", target_is_directory=True)
    except OSError:
        target.mkdir(parents=True)
        (target / "__init__.py").write_text(
            f"__path__ = [{str(ROOT / 'src' / 'aes')!r}]\n", encoding="utf-8")
    rec2 = e2e.run_installed_e2e(tmp_path / "link", override_root=installed2)
    assert rec2["ok"] is False


def test_req_139_negative(tmp_path):
    test_req_139_negative_missing_and_workspace_path_rejected(tmp_path)
