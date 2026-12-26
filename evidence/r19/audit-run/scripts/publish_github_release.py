#!/usr/bin/env python3
"""Create/refresh the authorized GitHub release v1.1.1 without printing credentials."""
from __future__ import annotations
import argparse
import json
import mimetypes
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

WS = Path(r"C:\Projects\Agent_Workspace\AES_Workspace")
AES = WS / "AES"
TOKEN_PATH = Path(r"C:\Projects\Agent_Workspace\API KEY\GITHUB-REPO_SHW097-4.txt")
OWNER = "shw097-team"
REPO = "AES"
TAG = "v1.1.1"


def api(method: str, url: str, token: str, data: bytes | None = None,
        content_type: str | None = None) -> tuple[int, dict | list | str]:
    req = urllib.request.Request(url, method=method, data=data)
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("User-Agent", "aes-r19-local-delivery")
    if content_type:
        req.add_header("Content-Type", content_type)
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            raw = resp.read()
            try:
                return resp.status, json.loads(raw.decode("utf-8"))
            except Exception:
                return resp.status, raw.decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            body = raw.decode("utf-8", errors="replace")
        return exc.code, body


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    token = TOKEN_PATH.read_text(encoding="utf-8").strip()
    base = f"https://api.github.com/repos/{OWNER}/{REPO}"
    code, rel = api("GET", f"{base}/releases/tags/{TAG}", token)
    if code == 404:
        body = json.dumps({
            "tag_name": TAG,
            "name": "AES v1.1.1 — AMBP r19 full-stack audit remediation (TEST_ENV_ONLY)",
            "body": (
                "Local-test-env release for AES 1.1.1 / AMBP r19 audit remediation.\n\n"
                "- Components: AES 1.1.1, CKRS 0.8.1, PA Blueprint Compiler 0.6.1, PA FDE Stack 0.5.1\n"
                "- AMBP r19: 159 REQ / 238 DAG / 315 AC PASS_TESTED; 87/87 exact-function full-scope cases\n"
                "- Fresh independent FSAR review ACCEPT with zero blocking\n"
                "- Claim ceiling: TEST_ENV_ONLY; host_authenticity_verified=false; no J5/host signature\n"
                "- Historical r14/r16/r17/r18 bytes/tags unchanged\n"
            ),
            "draft": False,
            "prerelease": True,
        }).encode("utf-8")
        code, rel = api("POST", f"{base}/releases", token, body, "application/json")
    if code not in (200, 201) or not isinstance(rel, dict):
        raise SystemExit(f"GitHub release create/get failed code={code}: {rel}")
    release_id = int(rel["id"])
    upload_url = str(rel["upload_url"]).split("{", 1)[0]
    assets = [
        AES / "release/aes-1.1.1-plugin.zip",
        WS / "AES-CKRS/releases/ckrs-0.8.1-skills-plugin.zip",
        WS / "AES-PA-ASES/plugin-dist/pa-ases-blueprint-compiler-0.6.1-r19-20261226.zip",
        WS / "AES-PA-ASES/plugin-dist/pa-ases-fde-stack-0.5.1-r19-20261226.zip",
        AES / "gpt-upgrade-2026-12-26-v111/SHA256SUMS.txt",
        AES / "RELEASE-v1.1.1.md",
        AES / "DELIVERY-MANIFEST.json",
    ]
    existing_code, existing_assets = api("GET", f"{base}/releases/{release_id}/assets", token)
    existing = {}
    if existing_code == 200 and isinstance(existing_assets, list):
        existing = {a.get("name"): a for a in existing_assets}
    uploaded = []
    for path in assets:
        if not path.is_file():
            raise SystemExit(f"asset missing: {path}")
        name = path.name
        if name in existing:
            uploaded.append({"name": name, "id": existing[name].get("id"),
                             "state": existing[name].get("state"), "reused": True})
            continue
        q = urllib.parse.urlencode({"name": name})
        ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
        data = path.read_bytes()
        up_code, up_body = api("POST", f"{upload_url}?{q}", token, data, ctype)
        if up_code not in (200, 201) or not isinstance(up_body, dict):
            raise SystemExit(f"asset upload failed {name} code={up_code}: {up_body}")
        uploaded.append({"name": name, "id": up_body.get("id"),
                         "state": up_body.get("state"), "reused": False})
    meta = {
        "ok": True,
        "release_id": release_id,
        "tag_name": TAG,
        "html_url": rel.get("html_url"),
        "api_url": rel.get("url"),
        "prerelease": rel.get("prerelease"),
        "uploaded": uploaded,
        "claim_ceiling": "TEST_ENV_ONLY",
        "host_authenticity_verified": False,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
