from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"<V2_ROOT>")
OLD = ROOT.parent / "research-capability-formal-2026.12.17"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    jobs = []
    prompt_hashes = {}
    for rep in (1, 2):
        for s in range(1, 5):
            src = OLD / "rerun-prompts-r14s" / "upgrade" / f"repeat-{rep}" / f"S{s}.txt"
            text = src.read_text(encoding="utf-8")
            old_dir = str(OLD / "answers" / "upgrade" / f"repeat-{rep}")
            new_dir = str(ROOT / "answers" / "upgrade" / f"repeat-{rep}")
            text = text.replace(old_dir, new_dir)
            # Header clarity only; task content/instructions unchanged from dev prompt source.
            text = text.replace("你是修補後 CKRS v0.3.0（r10/r9）研究臂", "你是 CKRS v0.3.0 r13 正式候選研究臂（v2 formal run）")
            text = text.replace("你是修補後 CKRS v0.3.0（r10）研究臂", "你是 CKRS v0.3.0 r13 正式候選研究臂（v2 formal run）")
            dst = ROOT / "formal-prompts" / "upgrade" / f"repeat-{rep}" / f"S{s}.txt"
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(text, encoding="utf-8", newline="\n")
            rel = dst.relative_to(ROOT).as_posix()
            prompt_hashes[rel] = sha(dst)
            jobs.append({
                "batch_id": f"upgrade|r{rep}|S{s}",
                "arm": "upgrade", "repeat": rep, "stratum": f"S{s}",
                "task_ids": [f"S{s}-{i:02d}" for i in range(1, 13)],
                "prompt_path": str(dst),
                "answer_dir": str(ROOT / "answers" / "upgrade" / f"repeat-{rep}"),
            })
    (ROOT / "protocol" / "upgrade-formal-batch-jobs.json").write_text(
        json.dumps(jobs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    dev_prompt_sha = sha(ROOT / "dev" / "dev-prompt.txt")
    freeze = {
        "schema_version": 1,
        "kind": "CKRSResearchEvalV2CandidateFreeze",
        "frozen_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "product_commit": "07f1b9e3d25feecd7ce9f557b5bb2d61f6e43aa9",
        "product_mount": "plugin-mount-r14 (Skill matches commit 07f1b9e)",
        "upgrade_version": "CKRS v0.3.0 r13 Skill (commit 07f1b9e) + r14s 6-call full-sweep deterministic-citation strict prompt",
        "dev_prompt_sha256": dev_prompt_sha,
        "dev_split_tasks": ["S1-02", "S1-08", "S2-03", "S2-07", "S3-02", "S3-10", "S4-03", "S4-07"],
        "dev_result": "3-judge median/majority: 8/8 tasks all correct, depth3, usability5, CE=0; cost mean 1.19x max 2.306x; dev pass",
        "formal_prompt_sha256": prompt_hashes,
        "note": "Formal prompt is the dev-converged prompt template; only output directory/header label changed for v2 formal run. No formal rerun after judge results.",
    }
    (ROOT / "candidate-freeze.json").write_text(
        json.dumps(freeze, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({"prompts": len(jobs), "dev_prompt_sha": dev_prompt_sha[:12]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
