"""Delivery closure check: manifest completeness, path safety, install, rollback."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pa_ases.deliver import build_dist, install, rollback  # noqa: E402
from pa_ases.util import PaAsesError, PathGuard, read_json, sha256_file, write_json  # noqa: E402


def main(product: Path, out: Path) -> int:
    product = Path(product)
    work = Path(tempfile.mkdtemp(prefix="delivery-"))
    checks = {}
    dist = work / "dist"
    manifest = build_dist(product, dist)
    listed = {f["path"] for f in manifest["files"]}
    actual = {p.relative_to(dist).as_posix() for p in dist.rglob("*") if p.is_file()}
    actual.discard("dist-manifest.json")
    checks["manifest_complete"] = listed == actual
    checks["no_extra"] = actual <= listed
    safe = True
    for rel in listed:
        try:
            PathGuard.member_name(rel)
        except PaAsesError:
            safe = False
            break
    checks["paths_safe"] = safe
    checks["digests"] = all(sha256_file(dist / f["path"]) == f["sha256"] for f in manifest["files"])
    dest = work / "installed"
    r1 = install(dist, dest)
    checks["readback"] = all(x["ok"] for x in r1["readback"])
    entry = dest / "delivery" / "START-HERE.md"
    guide = dest / "delivery" / "USER-GUIDE.md"
    checks["chinese_entry"] = entry.is_file() and guide.is_file() and "啟動" in entry.read_text(encoding="utf-8")
    install(dist, dest)
    back = rollback(dest)
    checks["rollback"] = back["restored_version"] == r1["version"]
    checks["rollback_digest"] = read_json(dest / "dist-manifest.json")["dist_digest"] == manifest["dist_digest"]
    payload = ""
    for p in dest.rglob("*"):
        if p.is_file() and p.suffix in (".json", ".md", ".py", ".txt", ".ps1"):
            payload += p.read_text(encoding="utf-8", errors="ignore")
    checks["no_secret_markers"] = "github_pat_" not in payload and "PRIVATE KEY" not in payload
    ok = all(checks.values())
    record = {"schema_version": 1, "kind": "DELIVERY_CLOSURE", "checks": checks,
              "version": r1["version"], "dist_digest": manifest["dist_digest"],
              "files": manifest["file_count"], "verdict": "PASS" if ok else "FAIL"}
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    write_json(out / "DELIVERY-CLOSURE.json", record)
    print(json.dumps({"verdict": record["verdict"], "failed": [k for k, v in checks.items() if not v]},
                     ensure_ascii=False))
    shutil.rmtree(work, ignore_errors=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]), Path(sys.argv[2])))
