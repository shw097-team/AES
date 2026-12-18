from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"<V2_ROOT>")
OLD = ROOT.parent / "research-capability-formal-2026.12.17"
DEV_TASKS = ["S1-02", "S1-08", "S2-03", "S2-07", "S3-02", "S3-10", "S4-03", "S4-07"]


def main() -> int:
    # Take the frozen r14s prompt header/strict section (product commit 07f1b9e, mount-r14).
    base = (OLD / "rerun-prompts-r14s" / "upgrade" / "repeat-1" / "S4.txt").read_text(encoding="utf-8")
    cut = base.index("## 唯讀 corpus")
    head = base[:cut]
    head = head.replace(
        "你是正式 48-task 評測的 fresh-context 批次受測代理（arm=upgrade，repeat=1，stratum=S4）。",
        "你是 CKRS 評測 v2 dev split 的 fresh-context 候選收斂受測代理（arm=upgrade，repeat=1，8 題跨 S1–S4）。",
    )
    # collect task blocks from r14s prompts
    blocks = []
    for s in (1, 2, 3, 4):
        text = (OLD / "rerun-prompts-r14s" / "upgrade" / "repeat-1" / f"S{s}.txt").read_text(encoding="utf-8")
        marker = "## 本批 12 題與唯一輸出檔"
        body = text[text.index(marker) + len(marker):]
        for m in re.finditer(r"(### (S\d-\d+).*?)(?=\n### |\Z)", body, re.S):
            if m.group(2) in DEV_TASKS:
                blk = m.group(1).strip()
                tid = m.group(2)
                old_out = f"answers\\upgrade\\repeat-1\\{tid}.json"
                new_out = f"dev\\answers\\upgrade\\repeat-1\\{tid}.json"
                blk = blk.replace(old_out, new_out)
                blocks.append((tid, blk))
    order = {t: i for i, t in enumerate(DEV_TASKS)}
    blocks.sort(key=lambda x: order[x[0]])
    out = head + "## 唯讀 corpus\n- `C:\\Projects\\Agent_Workspace\\CKRS_Workspace\\work\\research-capability-formal-2026.12.17\\corpus\\rfc6749.md`\n- `C:\\Projects\\Agent_Workspace\\CKRS_Workspace\\work\\research-capability-formal-2026.12.17\\corpus\\rfc7636.md`\n- `C:\\Projects\\Agent_Workspace\\CKRS_Workspace\\work\\research-capability-formal-2026.12.17\\corpus\\rfc9449.md`\n- `C:\\Projects\\Agent_Workspace\\CKRS_Workspace\\work\\research-capability-formal-2026.12.17\\corpus\\rfc9700.md`\n\n## 本批 8 題與唯一輸出檔\n\n\n" + "\n\n\n".join(b for _, b in blocks) + "\n"
    dst = ROOT / "dev" / "dev-prompt.txt"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(out, encoding="utf-8", newline="\n")
    print(json.dumps({"path": str(dst), "tasks": [t for t, _ in blocks], "bytes": len(out.encode())}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
