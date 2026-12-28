"""PA-ASES FDE canonical pytest-summary hardening (A1/A2) for Assure.

A1: the final summary must be the last non-empty, undecorated line.
A2: pytest's ``==== ... ====`` framing and ANSI colour codes are accepted.
"""
from __future__ import annotations

import re


SUMMARY_RE = re.compile(
    r"^(\d+) passed(?:, (\d+) skipped)?(?:, (\d+) failed)?(?:, (\d+) errors?)?"
    r"(?:, (\d+) warnings?)?(?:, (\d+) xfailed)?(?:, (\d+) xpassed)?"
    r" in [0-9.]+s(?: \([0-9:]+\))?$")
ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
SUMMARYISH_RE = re.compile(
    r"^(?=[^\n]*\bin [0-9.]+s(?: \([0-9:]+\))?$)"
    r"[^\n]*\b\d+ (?:passed|failed|errors?|skipped|deselected|xfailed|xpassed|warnings?|reruns?)\b"
    r"[^\n]*$")


def _undecorate(line: str) -> str:
    """Normalize pytest's optional '==== ... ====' framing (A2)."""
    text = line.strip()
    if text.startswith("="):
        text = text.lstrip("=").strip()
    if text.endswith("="):
        text = text.rstrip("=").strip()
    return text


def pytest_summary_allowed(text: str, allowed_summaries) -> bool:
    """Strictly validate a pytest log summary against allowed passed/skipped."""
    lines = [ANSI_RE.sub("", ln).strip() for ln in text.splitlines() if ln.strip()]
    for ln in lines:
        if re.match(r"^(?:=+\s*)?(?:FAILED|ERROR)\b", ln):
            return False
        if "short test summary info" in ln:
            return False
    undecorated = [_undecorate(ln) for ln in lines]
    summary_like = [
        (i, ln) for i, ln in enumerate(undecorated)
        if SUMMARYISH_RE.match(ln)
    ]
    if len(summary_like) != 1:
        return False
    summary_index, summary_line = summary_like[0]
    # A1: the summary must be the final non-empty line.
    if summary_index != len(lines) - 1:
        return False
    match = SUMMARY_RE.match(summary_line)
    if not match:
        return False
    not_passed = sum(int(match.group(i) or 0) for i in (3, 4, 6, 7))
    if not_passed:
        return False
    candidate = f"{match.group(1)} passed"
    if match.group(2):
        candidate += f", {match.group(2)} skipped"
    return candidate in allowed_summaries
