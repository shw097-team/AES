#!/usr/bin/env python3
"""Real kill / UNKNOWN / reconcile probe for SRC06:G-RECOVERY and AC12/AC18.

A child process is killed while a task holds an external effect.  On resume the
executor must refuse to re-run it (BLOCKED_UNKNOWN) until a receiver
reconciliation says APPLIED or NOT_APPLIED.  The probe records the effect
ledger before and after, so a duplicate effect is visible, not assumed.

  python recovery_probe.py --out RECOVERY.json
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from pa_ases.bundle import build_bundle, import_bundle  # noqa: E402
from pa_ases.util import read_json, write_json  # noqa: E402

DAG = [{"task_id": "A", "depends_on": "", "write_scope": "a", "expected": "effect once"},
       {"task_id": "B", "depends_on": "A", "write_scope": "b", "expected": "after A"}]
PACKS = {f"pack0{i}": f"# pack {i}\n" for i in range(1, 5)}
REGISTRY = '''
import json, os, time

def registry(tc):
    def note(tag):
        with open(os.path.join(tc.root, "effects.jsonl"), "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"task": tag}) + "\\n")

    def a(row):
        note("A")
        time.sleep(4)
        return {"ok": True, "tag": "A"}

    def b(row):
        note("B")
        return {"ok": True, "tag": "B"}

    return {"A": a, "B": b}
'''


def effects(root: Path) -> list:
    path = root / "effects.jsonl"
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def run_executor(root: Path, bundle: Path, sources: Path, registry: Path) -> dict:
    env = {**os.environ, "PYTHONPATH": str(REPO / "src")}
    proc = subprocess.run([sys.executable, "-m", "pa_ases", "execute", "--root", str(root),
                           "--sources", str(sources), "--bundle", str(bundle),
                           "--registry", str(registry)],
                          cwd=str(REPO), capture_output=True, text=True, env=env)
    try:
        doc = json.loads(proc.stdout)
    except Exception:
        doc = {"status": "UNPARSEABLE", "stdout": proc.stdout[-400:],
               "stderr": proc.stderr[-400:]}
    doc["_exit"] = proc.returncode
    return doc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    work = Path(tempfile.mkdtemp(prefix="paases-recovery-"))
    sources = work / "sources.json"
    sources.write_text(json.dumps({"turns": [{"id": "T1", "role": "explicit",
                                              "text": "recovery probe"}]}),
                       encoding="utf-8")
    bundle = work / "bundle"
    build_bundle(bundle, mission_id="RECOVERY", revision="r1", base_ref="empty",
                 target_ref="t", acceptance_ref="a", scope_ref="s", packs=PACKS,
                 dag_rows=DAG, source_refs=[{"turn": "T1", "role": "explicit"}])
    root = work / "root"
    import_bundle(bundle, root, formal=False)
    registry = work / "reg.py"
    registry.write_text(REGISTRY, encoding="utf-8")

    env = {**os.environ, "PYTHONPATH": str(REPO / "src")}
    child = subprocess.Popen([sys.executable, "-m", "pa_ases", "execute", "--root", str(root),
                              "--sources", str(sources), "--bundle", str(bundle),
                              "--registry", str(registry)],
                             cwd=str(REPO), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             env=env, text=True)
    time.sleep(1.5)
    killed_early = child.poll() is None
    child.kill()
    child.wait(timeout=30)

    after_kill = effects(root)
    checkpoint = read_json(root / "state" / "task-A.json")
    resume1 = run_executor(root, bundle, sources, registry)
    after_block = effects(root)
    unknown = (root / "state" / "unknown.json")

    cp = read_json(root / "state" / "task-A.json")
    cp.update({"status": "APPLIED", "detail": {"ok": True, "reconciled_by": "probe-receiver"},
               "reconciled_at": "2026-12-10T00:00:00+08:00"})
    write_json(root / "state" / "task-A.json", cp)
    resume2 = run_executor(root, bundle, sources, registry)
    after_reconcile = effects(root)

    counts = {}
    for row in after_reconcile:
        counts[row["task"]] = counts.get(row["task"], 0) + 1
    ok = (killed_early
          and len(after_kill) == 1 and after_kill[0]["task"] == "A"
          and checkpoint.get("status") == "IN_FLIGHT"
          and resume1.get("status") == "BLOCKED_UNKNOWN"
          and unknown.is_file()
          and len(after_block) == 1
          and resume2.get("status") == "COMPLETE"
          and counts == {"A": 1, "B": 1})

    record = {
        "schema_version": 1,
        "kind": "GATE_RECOVERY_RAW",
        "formal": False,
        "steps": {
            "killed_while_running": killed_early,
            "effect_ledger_after_kill": after_kill,
            "checkpoint_after_kill": checkpoint.get("status"),
            "resume_without_reconcile": resume1.get("status"),
            "unknown_record_written": unknown.is_file(),
            "effect_ledger_after_block": after_block,
            "resume_after_reconcile": resume2.get("status"),
            "effect_ledger_after_reconcile": after_reconcile,
            "effect_counts": counts,
        },
        "verdict": "PASS" if ok else "FAIL",
        "note": ("Raw evidence for SRC06:G-RECOVERY / AC12 / AC18. The reconciliation "
                 "here is performed by the probe as a stand-in receiver; a real run "
                 "needs the authoritative receiver's answer."),
    }
    Path(a.out).write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n",
                           encoding="utf-8", newline="\n")
    print(json.dumps({"verdict": record["verdict"],
                      "killed": killed_early,
                      "resume1": resume1.get("status"),
                      "resume2": resume2.get("status"),
                      "counts": counts}, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
