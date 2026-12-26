#!/usr/bin/env python3
"""Seal r21 self-check and destructive-test receipts without changing the subject."""
from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
AES = WS / "AES"
RUN = WS / "research/aes-ambp-r21-fullstack-upgrade-2026-12-27"
R21 = AES / "evidence/r21/AMBP/r21"


def _read(p: Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def _write(p: Path, obj) -> None:
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                 encoding="utf-8", newline="\n")


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    sys.path.insert(0, str(AES / "src"))
    val = _load("validate_r21_freeze", R21 / "validation/validate_r21.py")
    self_res = val.validate(AES)
    if self_res.get("ok") is not True:
        print(json.dumps(self_res, ensure_ascii=False, indent=2, sort_keys=True))
        return 1
    neg_path = RUN / "evidence/r21-negative-latest.json"
    if not neg_path.is_file():
        raise SystemExit("negative receipt missing")
    neg = _read(neg_path)
    if not (neg.get("ok") is True and neg.get("all_rejected") is True
            and int(neg.get("mutant_count") or 0) >= 60):
        raise SystemExit("negative harness is not green")
    _write(R21 / "R21-SELF-CHECK.json", self_res)
    _write(R21 / "R21-NEGATIVE-TESTS.json", neg)
    shutil.copyfile(R21 / "R21-SELF-CHECK.json", RUN / "evidence/R21-SELF-CHECK.json")
    shutil.copyfile(R21 / "R21-SELF-CHECK.json", RUN / "evidence/r21-self-check-latest.json")
    shutil.copyfile(R21 / "R21-NEGATIVE-TESTS.json", RUN / "evidence/R21-NEGATIVE-TESTS.json")
    print(json.dumps({
        "ok": True,
        "self_check_ok": self_res.get("ok"),
        "self_check_digest": self_res.get("receipt_digest"),
        "mutants": neg.get("mutant_count"),
        "rejected": neg.get("rejected_count"),
        "negative_digest": neg.get("receipt_digest"),
        "r21_tree_digest": self_res.get("r21_tree_digest"),
        "r21_tree_file_count": self_res.get("r21_tree_file_count"),
        "bundle_digest": self_res.get("r21_bundle_digest"),
        "policy_digest": self_res.get("policy_pack_digest"),
    }, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
