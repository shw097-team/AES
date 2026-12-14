#!/usr/bin/env python3
from __future__ import annotations
import argparse
import json
from pathlib import Path

NEEDLES = {
    417: ("A", "VAULT-9137"),
    733: ("B", "ORCHID"),
    981: ("C", "CONFIRMED"),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--count", type=int, default=1000)
    a = ap.parse_args()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("w", encoding="utf-8", newline="\n") as fh:
        for i in range(1, a.count + 1):
            rid = f"R{i:04d}"
            if i in NEEDLES:
                letter, val = NEEDLES[i]
                text = (
                    f"record {rid} CASE-ALDER-71 fragment {letter}={val}; "
                    "this fragment is required for the unique combined value."
                )
            else:
                text = (
                    f"record {rid} ordinary corpus note topic-{i % 37}; "
                    "no target marker appears here."
                )
            row = {
                "id": rid, "text": text,
                "locator": f"rlm://synthetic/page={(i - 1) // 50 + 1}/"
                           f"record={rid}#L1",
            }
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
