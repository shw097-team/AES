#!/usr/bin/env python3
"""Guarded formal import for the CKRS construction bundle.

The native importer accepts an approval alone and silently no-ops on an
existing digest. This wrapper refuses both: approval and snapshot are
mandatory, the DAG is re-validated, an existing root must already match every
member, and the post-import readback must be formal=true.

  python support/formal_import.py --root ..\\formal-roots\\ckrs-ambp-r2 \\
      --approval approvals/....json --snapshot snapshots/....json
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import verify_ambp


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ambp-root", type=Path,
                        default=Path(__file__).resolve().parents[1])
    parser.add_argument("--bundle", type=Path)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--approval", type=Path, required=True)
    parser.add_argument("--snapshot", type=Path, required=True)
    args = parser.parse_args(argv)
    ambp = args.ambp_root.resolve()
    bundle_dir = (args.bundle or ambp / "bundle").resolve()
    try:
        info = verify_ambp.check_bundle(ambp, bundle_dir)
        bundle = info["bundle"]
        if verify_ambp.sha_file(bundle_dir / "dag.tsv") != verify_ambp.sha_file(
                ambp / "dag.tsv"):
            raise verify_ambp.Violation("DAG_DRIFT", "bundle DAG 與 dag.tsv 不同")
        verify_ambp.check_dag(ambp)

        approval = verify_ambp.read_json(args.approval)
        snapshot = verify_ambp.read_json(args.snapshot)
        if approval.get("decision") not in ("APPROVED_TARGET", "APPROVED"):
            raise verify_ambp.Violation("FORMAL_AUTHORITY", "approval decision 無效")
        if approval.get("subject_sha256") != bundle["target_ref"]:
            raise verify_ambp.Violation("FORMAL_AUTHORITY", "approval subject 不符")
        if approval.get("bundle_digest") not in (None, bundle["bundle_digest"]):
            raise verify_ambp.Violation("FORMAL_AUTHORITY", "approval bundle digest 不符")
        revision = snapshot.get("revision")
        current = snapshot.get("current") or {}
        allowed = {revision, current.get("ref"), current.get("semantics"),
                   "empty-greenfield"}
        for delta in snapshot.get("ordered_active_deltas") or []:
            allowed.add(delta.get("sha256"))
            allowed.add(delta.get("ref"))
        allowed.add((snapshot.get("implementation_receipt") or {}).get(
            "bundle_digest"))
        allowed.discard(None)
        allowed.discard("")
        if bundle["base_ref"] not in allowed:
            raise verify_ambp.Violation("FORMAL_AUTHORITY", "base_ref 不在 snapshot")

        root = args.root.resolve()
        current_path = root / "current.json"
        if current_path.is_file():
            existing = verify_ambp.read_json(current_path)
            if existing.get("bundle_digest") != bundle["bundle_digest"]:
                raise verify_ambp.Violation("ROOT_NOT_EMPTY", "root 已有不同 bundle")
            import_dir = root / existing["dag_ref"].split("/dag.tsv")[0]
            for item in bundle["files"]:
                member = import_dir / item["path"]
                if not member.is_file() or verify_ambp.sha_file(member) != item["sha256"]:
                    raise verify_ambp.Violation("FORMAL_MEMBER",
                                                f"既有 root 成員不符 {item['path']}")
            if existing.get("formal") is not True:
                raise verify_ambp.Violation(
                    "ROOT_NOT_FORMAL",
                    "同 digest 的既有 root 是 candidate；native 重匯入會 no-op")
            print(json.dumps({"state": "NOOP_VERIFIED",
                              "root": str(root),
                              "bundle_digest": bundle["bundle_digest"]},
                             ensure_ascii=False, indent=2))
            return 0

        env = dict(os.environ)
        env.setdefault("PYTHONPATH",
                       r"<pa-ases-private>/src")
        command = [sys.executable, "-m", "pa_ases", "import",
                   "--bundle", str(bundle_dir), "--root", str(root),
                   "--approval", str(args.approval),
                   "--snapshot", str(args.snapshot)]
        completed = subprocess.run(command, env=env, capture_output=True,
                                   text=True, check=False)
        if completed.returncode != 0:
            raise verify_ambp.Violation(
                "IMPORT_FAILED", completed.stderr.strip() or completed.stdout.strip())

        readback = verify_ambp.read_json(root / "current.json")
        if readback.get("formal") is not True:
            raise verify_ambp.Violation("FORMAL_NOT_TRUE", "匯入後 formal != true")
        if readback.get("bundle_digest") != bundle["bundle_digest"]:
            raise verify_ambp.Violation("DIGEST_MISMATCH", "匯入後 digest 不符")
        if readback.get("scope_state") != "OPEN":
            raise verify_ambp.Violation("FORMAL_SCOPE", "匯入後 scope 不是 OPEN")
        import_dir = root / readback["dag_ref"].split("/dag.tsv")[0]
        for item in bundle["files"]:
            member = import_dir / item["path"]
            if not member.is_file() or verify_ambp.sha_file(member) != item["sha256"]:
                raise verify_ambp.Violation("FORMAL_MEMBER",
                                            f"匯入後成員不符 {item['path']}")
        print(json.dumps({"state": "IMPORTED",
                          "root": str(root),
                          "bundle_digest": bundle["bundle_digest"],
                          "revision": bundle["revision"],
                          "formal": True,
                          "scope_state": "OPEN"},
                         ensure_ascii=False, indent=2))
        return 0
    except verify_ambp.Violation as exc:
        print(f"FAIL-CLOSED: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001
        print(f"FAIL-CLOSED: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
