#!/usr/bin/env python3
import hashlib
import json
import subprocess
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
p = WS / "AES/core/AES.lock.json"
d = json.loads(p.read_text(encoding="utf-8"))
pa = d["components"]["AES-PA-ASES"]
def _runtime_digest(pkg: Path) -> str:
    rows = []
    for p in sorted(pkg.rglob("*.py")):
        rel = p.relative_to(pkg)
        if any(part in {"__pycache__", ".pytest_cache"} for part in rel.parts):
            continue
        rows.append(rel.as_posix() + "\0" + hashlib.sha256(p.read_bytes()).hexdigest() + "\n")
    return hashlib.sha256("".join(rows).encode("utf-8")).hexdigest()

pa["runtime_payload_sha256"] = _runtime_digest(WS / "AES-PA-ASES/src/pa_ases")
pa["plugin_zip_sha256"] = {
    n: hashlib.sha256((WS / "AES-PA-ASES/plugin-dist" / n).read_bytes()).hexdigest()
    for n in ("pa-ases-blueprint-compiler-0.6.1-r19-20261226.zip",
              "pa-ases-fde-stack-0.5.1-r19-20261226.zip")
}
repo = WS / "AES-PA-ASES"
head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True,
                      text=True, check=True).stdout.strip()
tree = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD^{tree}"], capture_output=True,
                      text=True, check=True).stdout.strip()
pa["source_commit"] = head
pa["source_tree"] = tree
p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n",
             encoding="utf-8", newline="\n")
print(json.dumps({"ok": True, "pa_source_commit_current_head": head,
                  "pa_source_tree": tree}, indent=2))
