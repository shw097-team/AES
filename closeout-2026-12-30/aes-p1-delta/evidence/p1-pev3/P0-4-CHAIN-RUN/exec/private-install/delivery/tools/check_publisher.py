#!/usr/bin/env python3
"""Publish ``pa-ase/qualified`` only from an ADMIT gate + PASS manifest.

The publisher is a separate execution seam from the Maker.  It requires a
dedicated token in ``PAASES_PUBLISHER_TOKEN`` for live calls, defaults to a
local dry-run, and re-reads the created check run to bind app id, subject,
conclusion and external manifest digest.

  python check_publisher.py publish --gate RELEASE-GATE.json \
         --manifest RESULT-MANIFEST.json --repo owner/name [--dry-run] \
         [--out CHECK-PUBLISH.json]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from qualified_check import build_payload, policy_digest, verify_check  # noqa: E402


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def success_payload(*, gate: dict, manifest: dict, manifest_sha256: str,
                    repo: str, policy: dict) -> dict:
    if manifest.get("verdict") != "PASS":
        raise ValueError("MANIFEST_NOT_PASS")
    if not isinstance(policy, dict) or policy.get("kind") != "PAASES_RELEASE_POLICY":
        raise ValueError("POLICY_MALFORMED")
    subject = manifest.get("candidate_sha")
    cases = len(((manifest.get("product_subject") or {}).get("case_details") or {}))
    return build_payload(
        subject=subject,
        scope=manifest.get("scope"),
        run=manifest.get("run_id"),
        attempt=manifest.get("run_attempt"),
        manifest_sha256=manifest_sha256,
        cases=cases,
        verdict="PASS",
        repo=repo,
        gate=gate,
        manifest=manifest,
        policy=policy,
    )


def publish(*, gate: dict, manifest: dict, manifest_sha256: str, repo: str,
            policy: dict | None = None, token: str = "", dry_run: bool = True,
            client=None, policy_pin: str = "") -> dict:
    try:
        if policy is None:
            raise ValueError("POLICY_MISSING")
        if not dry_run:
            if not policy_pin:
                raise ValueError("POLICY_PIN_MISSING")
            if policy_pin != policy_digest(policy):
                raise ValueError("POLICY_PIN_MISMATCH")
        payload = success_payload(gate=gate, manifest=manifest,
                                  manifest_sha256=manifest_sha256, repo=repo,
                                  policy=policy)
    except ValueError as exc:
        return {"schema_version": 1, "kind": "CHECK_PUBLISH",
                "verdict": "REFUSED", "reason": str(exc)}
    app_id = policy.get("publisher_app_id")
    if dry_run:
        return {"schema_version": 1, "kind": "CHECK_PUBLISH",
                "verdict": "DRY_RUN", "payload": payload,
                "manifest_sha256": manifest_sha256}
    if not token:
        return {"schema_version": 1, "kind": "CHECK_PUBLISH",
                "verdict": "REFUSED", "reason": "PUBLISHER_TOKEN_MISSING"}
    if client is None:
        client = GitHubClient(repo, token)
    created = client.post_check_run(payload)
    check_id = created.get("id")
    if not isinstance(check_id, int):
        return {"schema_version": 1, "kind": "CHECK_PUBLISH",
                "verdict": "REFUSED", "reason": "CHECK_ID_MISSING",
                "response": created}
    readback = client.get_check_run(check_id)
    verified = verify_check(
        readback,
        subject=manifest.get("candidate_sha"),
        scope=manifest.get("scope"),
        app_id=app_id,
        manifest_sha256=manifest_sha256,
        repo=repo,
        run=manifest.get("run_id"),
        attempt=manifest.get("run_attempt"),
    )
    return {
        "schema_version": 1,
        "kind": "CHECK_PUBLISH",
        "verdict": "PUBLISHED" if verified["ok"] else "REFUSED",
        "check_id": check_id,
        "problems": verified["problems"],
        "check": {"name": readback.get("name"),
                  "head_sha": readback.get("head_sha"),
                  "status": readback.get("status"),
                  "conclusion": readback.get("conclusion"),
                  "app_id": (readback.get("app") or {}).get("id")},
        "manifest_sha256": manifest_sha256,
    }


class GitHubClient:
    def __init__(self, repo: str, token: str):
        self.repo = repo
        self.token = token

    def _call(self, method: str, path: str, body: dict | None = None) -> dict:
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(
            f"https://api.github.com{path}", data=data, method=method,
            headers={"Authorization": f"Bearer {self.token}",
                     "Accept": "application/vnd.github+json",
                     "Content-Type": "application/json",
                     "User-Agent": "pa-ases-check-publisher"},
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            raw = response.read()
        return json.loads(raw) if raw else {}

    def post_check_run(self, payload: dict) -> dict:
        return self._call("POST", f"/repos/{self.repo}/check-runs", payload)

    def get_check_run(self, check_id: int) -> dict:
        return self._call("GET", f"/repos/{self.repo}/check-runs/{check_id}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("publish")
    p.add_argument("--gate", required=True)
    p.add_argument("--manifest", required=True)
    p.add_argument("--repo", required=True)
    p.add_argument("--policy", required=True)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--token-env", default="PAASES_PUBLISHER_TOKEN")
    p.add_argument("--out", default="CHECK-PUBLISH.json")
    args = parser.parse_args(argv)

    gate = json.loads(Path(args.gate).read_text(encoding="utf-8"))
    policy = json.loads(Path(args.policy).read_text(encoding="utf-8"))
    manifest_path = Path(args.manifest)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    digest = sha256_file(manifest_path)
    token = os.environ.get(args.token_env, "") if args.token_env else ""
    policy_pin = os.environ.get("PAASES_POLICY_SHA256", "")
    result = publish(gate=gate, manifest=manifest, manifest_sha256=digest,
                     repo=args.repo, policy=policy, token=token,
                     dry_run=args.dry_run, policy_pin=policy_pin)
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8", newline="\n")
    print(result["verdict"], result.get("reason", ""))
    return 0 if result["verdict"] in ("DRY_RUN", "PUBLISHED") else 1


if __name__ == "__main__":
    raise SystemExit(main())
