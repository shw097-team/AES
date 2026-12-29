#!/usr/bin/env python3
"""Status drift checker (v2, R20).

Authoritative sources: the adjudication JSON, the newest formal qualification,
the newest promotion receipt and (optionally) the protected result manifest.
Delivery documents must agree on: formal count / 291, remaining count,
trust-root SHA, run id, checks and candidate SHA **and** the per-case
classification lists in CLOSED-CHECKLIST.md must match the adjudication.

v2 fixes three blind spots found in R19:
  * evidence lines (``證據：...``) were skipped, hiding stale counts like
    ``195/291 executed``;
  * documents outside the fixed list (HANDOFF/SESSION-REPORT/CLOSEOUT) were
    never scanned;
  * cases already executed were still listed as remaining (11 such rows).

  python status_consistency.py --root <delivery-dir> --adjudication <json> \
         --qualification <json> --receipt <json> [--manifest <json>] \
         [--receipts-dir <dir>] [--out STATUS-DRIFT.json]
"""
import argparse
import json
import re
from pathlib import Path

# Current-state documents.  SESSION-REPORT/CLOSEOUT are historical narrative and
# are scanned for counts only, never for run/SHA equality.
DOCS = ["CLOSED-CHECKLIST.md", "ACCEPTANCE-REPORT.md", "JQ-5D.md", "JQ-5D.json",
        "CLOSURE-REPORT.md", "REMAINING-ADJUDICATION.md", "HANDOFF.md",
        "REMAINING-COVERAGE.md", "KNOWN-LIMITATIONS.md"]
HISTORICAL_DOCS = ["SESSION-REPORT.md", "CLOSEOUT.md"]

SECTION_CLASSES = [
    ("人工", "HUMAN_REQUIRED"),
    ("見證", "HUMAN_REQUIRED"),
    ("真宿主", "HOST_REQUIRED"),
    ("待正式裁決", "EVIDENCE_AVAILABLE"),
    ("部分證據", "PARTIAL_EVIDENCE"),
    ("交叉覆蓋", "EXECUTED_ELSEWHERE"),
    ("聚合", "AGGREGATE_PENDING"),
    ("範圍外", "EXCLUDED_SCOPE"),
]

STRICT_HEADING = re.compile(r"(現況|現行|權威|狀態|摘要|current|status)", re.I)
COUNTS_RE = re.compile(r"\b(\d{2,3})\s*/\s*291\b")
RUN_RE = re.compile(r"\brun[ `]*(\d{8,})\b", re.I)
SHA_RE = re.compile(r"\b([0-9a-f]{40})\b")
CHECK_RE = re.compile(r"\b(\d{2,3})\s*/\s*(\d{2,3})\b")
UNCHANGED_AT = re.compile(r"unchanged at ([0-9a-f]{7,40})", re.I)
REMAINING_RE = re.compile(r"剩餘[^\d\n]{0,8}(\d{2,3})")
CASE_CLAIM_RE = re.compile(r"(\d{2,3})\s*案")
CASE_CONTEXT = re.compile(r"已升格|正式|CLOSED|Exact set|verdict")
BULLET_CASE = re.compile(r"^\s*-\s+`([A-Z0-9]+:[A-Za-z0-9\-]+)`")
HEADING = re.compile(r"^(#{1,6})\s+(.*)$")


def load_truth(adjudication, qualification, receipt, manifest=None):
    truth = {
        "executed": adjudication.get("executed"),
        "remaining": adjudication.get("remaining"),
        "trust_root": (qualification.get("trust_root") or {}).get("commit"),
        "run": str((qualification.get("run") or {}).get("id")),
        "checks": str((qualification.get("product_subject") or {}).get("checks")),
        "candidate": qualification.get("candidate_sha"),
        "runner_sha": (receipt.get("plan") or {}).get("new"),
    }
    if manifest:
        cases = ((manifest.get("product_subject") or {}).get("case_details") or {})
        truth["manifest_run"] = str(manifest.get("run_id"))
        truth["manifest_attempt"] = manifest.get("run_attempt")
        truth["exact_cases"] = len(cases)
        truth["manifest_checks"] = len(
            ((manifest.get("product_subject") or {}).get("checks") or {}))
    return truth


def allowed_shas(truth, receipts_dir):
    allowed = {truth.get("trust_root"), truth.get("candidate"),
               truth.get("runner_sha")}
    if receipts_dir and Path(receipts_dir).is_dir():
        for p in Path(receipts_dir).rglob("*.json"):
            try:
                doc = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                continue
            for key in ("plan", "promotion"):
                node = doc.get(key) if isinstance(doc, dict) else None
                if isinstance(node, dict):
                    for k in ("old", "new"):
                        v = node.get(k)
                        if isinstance(v, str) and re.fullmatch(r"[0-9a-f]{40}", v):
                            allowed.add(v)
    return {s for s in allowed if s}


def scan_doc(name, text, truth, allowed, strict_runs, strict_counts=True):
    findings = []
    heading_strict = False
    for line in text.splitlines():
        m = HEADING.match(line)
        if m:
            heading_strict = bool(STRICT_HEADING.search(m.group(2)))
        if strict_counts:
            for mm in COUNTS_RE.finditer(line):
                v = int(mm.group(1))
                # The denominator is not an acceptable numerator: while 65
                # cases remain, "291/291 executed" is exactly the drift this
                # checker exists to catch.
                if v != int(truth["executed"]):
                    findings.append({"doc": name, "issue": "EXECUTED_COUNT", "value": v,
                                     "expected": truth["executed"],
                                     "line": line.strip()[:90]})
            for mm in REMAINING_RE.finditer(line):
                v = int(mm.group(1))
                if truth["remaining"] is not None and v != int(truth["remaining"]):
                    findings.append({"doc": name, "issue": "REMAINING_COUNT", "value": v,
                                     "expected": truth["remaining"],
                                     "line": line.strip()[:90]})
            if CASE_CONTEXT.search(line) and "剩餘" not in line:
                for mm in CASE_CLAIM_RE.finditer(line):
                    v = int(mm.group(1))
                    if v != int(truth["executed"]):
                        findings.append({"doc": name, "issue": "CASE_COUNT", "value": v,
                                         "expected": truth["executed"],
                                         "line": line.strip()[:90]})
        current_claim = (heading_strict or bool(COUNTS_RE.search(line))
                         or re.search(r"\bcurrent\b", line, re.I))
        if strict_runs and current_claim:
            for mm in RUN_RE.finditer(line):
                if mm.group(1) != truth["run"]:
                    findings.append({"doc": name, "issue": "RUN_ID", "value": mm.group(1),
                                     "expected": truth["run"], "line": line.strip()[:90]})
            for mm in SHA_RE.finditer(line):
                sha = mm.group(1)
                if sha not in allowed:
                    findings.append({"doc": name, "issue": "SHA", "value": sha[:12],
                                     "line": line.strip()[:90]})
        if strict_runs:
            # "trust-root unchanged at <sha>" is a claim about present protection.
            for mm in UNCHANGED_AT.finditer(line):
                if not truth["trust_root"].startswith(mm.group(1)):
                    findings.append({"doc": name, "issue": "STALE_PROTECTION_CLAIM",
                                     "value": mm.group(1),
                                     "expected": truth["trust_root"][:12],
                                     "line": line.strip()[:90]})
        for mm in CHECK_RE.finditer(line):
            a, b = int(mm.group(1)), int(mm.group(2))
            if (a == b and a >= 50 and truth["checks"]
                    and ("check" in line.lower() or "檢查" in line)
                    and str(a) != truth["checks"]):
                findings.append({"doc": name, "issue": "CHECKS", "value": f"{a}/{b}",
                                 "expected": truth["checks"],
                                 "line": line.strip()[:90]})
    return findings


def scan_json_doc(name, text, truth):
    """Numeric snapshot fields in JSON docs are bindable; bind them."""
    findings = []
    try:
        doc = json.loads(text)
    except Exception:
        return [{"doc": name, "issue": "JSON_UNPARSEABLE"}]
    wanted = {"exact_set": truth["executed"], "formal_run": truth["run"],
              "trust_root": truth["trust_root"], "candidate": truth["candidate"],
              "remaining": truth["remaining"]}

    def walk(node, path=""):
        if isinstance(node, dict):
            for k, v in node.items():
                p = f"{path}.{k}" if path else k
                if k in wanted and isinstance(v, (int, str)) and v not in ("", None):
                    exp = wanted[k]
                    if exp is not None and str(v) != str(exp):
                        findings.append({"doc": name, "issue": "JSON_FIELD",
                                         "field": p, "value": v, "expected": exp})
                walk(v, p)
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, f"{path}[{i}]")

    walk(doc)
    return findings


def classify(heading):
    for keyword, cls in SECTION_CLASSES:
        if keyword in heading:
            return cls
    return None


def check_case_lists(text, remaining, executed):
    findings = []
    section = None
    seen = {}
    for line in text.splitlines():
        m = HEADING.match(line)
        if m:
            section = classify(m.group(2))
            continue
        b = BULLET_CASE.match(line)
        if not b or section is None:
            continue
        case_id = b.group(1)
        seen[case_id] = section
        if case_id in executed:
            findings.append({"doc": "CLOSED-CHECKLIST.md", "issue": "STALE_CASE_LISTED",
                             "case": case_id, "expected": "executed (remove)"})
        elif case_id in remaining and section != remaining[case_id]:
            findings.append({"doc": "CLOSED-CHECKLIST.md", "issue": "CASE_SECTION_MISMATCH",
                             "case": case_id, "expected": remaining[case_id],
                             "value": section})
    for case_id, cls in remaining.items():
        if case_id not in seen:
            findings.append({"doc": "CLOSED-CHECKLIST.md", "issue": "CASE_NOT_LISTED",
                             "case": case_id, "expected": cls})
    return findings


def evaluate(delivery_dir, adjudication, qualification, receipt, manifest=None,
             receipts_dir=None):
    truth = load_truth(adjudication, qualification, receipt, manifest)
    findings = []
    remaining = {c.get("case_id"): c.get("status")
                 for c in adjudication.get("cases", []) if c.get("case_id")}
    executed = set()
    if manifest:
        executed = set(((manifest.get("product_subject") or {}).get("case_details") or {}))

    allowed = allowed_shas(truth, receipts_dir)
    root = Path(delivery_dir)
    for name in DOCS + HISTORICAL_DOCS:
        p = root / name
        if not p.is_file():
            findings.append({"doc": name, "issue": "MISSING"})
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        strict = name not in HISTORICAL_DOCS
        findings.extend(scan_doc(name, text, truth, allowed, strict, strict))
        if name.endswith(".json") and strict:
            findings.extend(scan_json_doc(name, text, truth))
        if name == "CLOSED-CHECKLIST.md" and manifest:
            findings.extend(check_case_lists(text, remaining, executed))

    if manifest:
        if truth["manifest_run"] != truth["run"]:
            findings.append({"doc": "<manifest>", "issue": "MANIFEST_RUN",
                             "value": truth["manifest_run"], "expected": truth["run"]})
        if truth["manifest_checks"] and truth["checks"] and \
                str(truth["manifest_checks"]) != str(truth["checks"]):
            findings.append({"doc": "<manifest>", "issue": "MANIFEST_CHECKS",
                             "value": truth["manifest_checks"], "expected": truth["checks"]})
        if truth["exact_cases"] and int(truth["executed"] or 0) != truth["exact_cases"]:
            findings.append({"doc": "<manifest>", "issue": "EXACT_SIZE",
                             "value": truth["exact_cases"], "expected": truth["executed"]})
    return {"schema_version": 1, "kind": "STATUS_CONSISTENCY",
            "truth": truth, "documents": DOCS + HISTORICAL_DOCS,
            "findings": findings,
            "verdict": "CONSISTENT" if not findings else "DRIFT"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--adjudication", required=True)
    ap.add_argument("--qualification", required=True)
    ap.add_argument("--receipt", required=True)
    ap.add_argument("--manifest", default="")
    ap.add_argument("--receipts-dir", default="")
    ap.add_argument("--out", default="STATUS-DRIFT.json")
    args = ap.parse_args()

    load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
    manifest = load(args.manifest) if args.manifest else None
    out = evaluate(args.root, load(args.adjudication), load(args.qualification),
                   load(args.receipt), manifest, args.receipts_dir or None)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8", newline="\n")
    print(out["verdict"], len(out["findings"]))
    for f in out["findings"][:25]:
        print(f)
    return 0 if out["verdict"] == "CONSISTENT" else 1


if __name__ == "__main__":
    raise SystemExit(main())
