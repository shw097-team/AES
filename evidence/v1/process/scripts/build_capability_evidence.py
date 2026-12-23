#!/usr/bin/env python3
"""Refresh r14 capability raw/consumption artifact digests from live bytes."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace").resolve()
AES = WS / "AES"
sys.path.insert(0, str(AES / "src"))

from aes import capability_routing  # noqa: E402


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, obj: dict) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def main() -> int:
    dec_path = AES / "evidence/r14/capability-routing-decisions.json"
    payload = json.loads(dec_path.read_text(encoding="utf-8"))
    updated = []
    for task_id, decisions in payload["tasks"].items():
        for dec in decisions:
            if dec.get("status") != "INVOKED":
                continue
            raw_path = AES / dec["raw_ref"]
            cons_path = AES / dec["consumption_ref"]
            raw = json.loads(raw_path.read_text(encoding="utf-8"))
            cons = json.loads(cons_path.read_text(encoding="utf-8"))
            if raw.get("task_id") != task_id or cons.get("task_id") != task_id:
                raise SystemExit(f"task mismatch: {dec['capability']}")
            ref = raw.get("output_artifact_ref")
            if not ref or ref != cons.get("output_artifact_ref"):
                raise SystemExit(f"artifact ref mismatch: {dec['capability']}")
            artifact = AES / ref
            if not artifact.is_file():
                raise SystemExit(f"artifact missing: {dec['capability']} -> {ref}")
            digest = sha(artifact)
            if raw.get("output_digest") != digest or cons.get("input_digest") != digest:
                updated.append({"capability": dec["capability"], "artifact": ref,
                                "digest": digest})
            raw["output_digest"] = digest
            cons["input_digest"] = digest
            write_json(raw_path, raw)
            write_json(cons_path, cons)
    result = capability_routing.evaluate_task_routing(
        payload["tasks"], base_dir=AES, strict=True,
        task_features_by_task=payload.get("task_features"))
    if not result.get("ok"):
        raise SystemExit(f"capability routing invalid: {result.get('errors')}")
    print(json.dumps({"ok": True, "updated": updated, "tasks": len(payload["tasks"]),
                      "claim_ceiling": "TEST_ENV_ONLY"}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
