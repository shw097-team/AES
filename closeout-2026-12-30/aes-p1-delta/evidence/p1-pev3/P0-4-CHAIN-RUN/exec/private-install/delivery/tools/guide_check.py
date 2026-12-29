#!/usr/bin/env python3
"""Verify that the Traditional-Chinese entry documents point at real files (R22).

START-HERE.md told the Owner to run ``.\\scripts\\start-poc0.ps1`` while
``build_dist`` shipped only core/src/delivery, so an installed copy had no such
launcher.  This checker binds the documented paths to the product tree and,
when given, to a built/installed distribution.

  python guide_check.py --delivery product/delivery [--product product] \
         [--dist <built dist or install dir>] [--out GUIDE-CHECK.json]
"""
import argparse
import json
import re
from pathlib import Path

DOCS = ("START-HERE.md", "USER-GUIDE.md")
SCRIPT = re.compile(r"\.\\?([A-Za-z0-9_\-\\/]+\.ps1)")
MD_REF = re.compile(r"(?:delivery/)?([A-Z][A-Z0-9\-]+\.md)")
LOOPBACK = re.compile(r"http://127\.0\.0\.1:(\d+)/?")


def evaluate(delivery, product=None, dist=None):
    delivery = Path(delivery)
    checks, detail = {}, {}
    scripts, docs, ports = set(), set(), set()
    missing_docs = []
    for name in DOCS:
        p = delivery / name
        if not p.is_file():
            missing_docs.append(name)
            continue
        text = p.read_text(encoding="utf-8")
        scripts |= {"scripts/" + s.replace("\\", "/").split("scripts/")[-1]
                    for s in SCRIPT.findall(text)}
        for ref in MD_REF.findall(text):
            docs.add(ref)
        ports |= set(LOOPBACK.findall(text))
    checks["documents_present"] = not missing_docs
    detail["missing_documents"] = missing_docs
    checks["has_launcher_reference"] = bool(scripts)
    detail["scripts"] = sorted(scripts)
    detail["doc_refs"] = sorted(docs)
    detail["loopback_ports"] = sorted(ports)

    if product is not None:
        product = Path(product)
        miss = [s for s in sorted(scripts) if not (product / s).is_file()]
        checks["product_has_scripts"] = not miss
        detail["product_missing_scripts"] = miss
        miss_docs = [d for d in sorted(docs) if not (product / "delivery" / d).is_file()]
        checks["product_has_referenced_docs"] = not miss_docs
        detail["product_missing_docs"] = miss_docs
    if dist is not None:
        dist = Path(dist)
        miss = [s for s in sorted(scripts) if not (dist / s).is_file()]
        checks["dist_has_scripts"] = not miss
        detail["dist_missing_scripts"] = miss
        miss_docs = [d for d in sorted(docs) if not (dist / "delivery" / d).is_file()]
        checks["dist_has_referenced_docs"] = not miss_docs
        detail["dist_missing_docs"] = miss_docs
    ok = bool(checks) and all(checks.values())
    return {"schema_version": 1, "kind": "GUIDE_CHECK",
            "checks": checks, "detail": detail,
            "verdict": "PASS" if ok else "FAIL"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--delivery", required=True)
    ap.add_argument("--product", default="")
    ap.add_argument("--dist", default="")
    ap.add_argument("--out", default="GUIDE-CHECK.json")
    args = ap.parse_args()
    out = evaluate(args.delivery, args.product or None, args.dist or None)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8", newline="\n")
    print(out["verdict"], sum(1 for v in out["checks"].values() if v), "/",
          len(out["checks"]))
    for k, v in out["checks"].items():
        if not v:
            print("FALSE", k, out["detail"].get(k.replace("has_", "").replace("documents", "documents")))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
