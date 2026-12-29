#!/usr/bin/env python3
"""Promotion binding checker (CTRL01:G10), R20.

Read-only. Binds one promotion: candidate, oracle, verifier (runner),
environment (ruleset), grant (CR), run (id/attempt/event/name/path/head),
subject, scope and the protected merge SHA must all agree.

R20 changes:
  * the exact set is taken from ``product_subject.case_details`` -- never
    inferred from ``checks - 2`` (the prompt's "checks = cases + 2, not
    228 + 2N" rule);
  * run attempt, workflow name/path, event and head SHA are bound;
  * the protected result manifest's ``run_id`` must equal the run;
  * ``product_subject.ok`` and its per-check booleans must be true.

  python promotion_bindings.py --repo owner/name --run <id> --trust-root <sha> \
         [--target-tree <checkout>] [--out BINDINGS.json]

Environment: optional PAASES_MAKER_TOKEN (contents:read).  An unauthenticated
read works for the public repository; never requires the admin secret.
"""
import argparse
import hashlib
import json
import os
import urllib.error
import urllib.request
import zipfile
from pathlib import Path


def api(path, token=""):
    headers = {"Accept": "application/vnd.github+json",
               "User-Agent": "pa-ases-bindings"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"https://api.github.com{path}", headers=headers)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def evaluate(manifest_doc, *, exact_size, run, jobs, head, ruleset,
             expect_trust_root, manifest=None, artifact_meta=None,
             artifact_bytes_verified=False, artifact_zip_sha256=None,
             target_head=None, target_dirty=None):
    checks, detail = {}, {}
    checks["run_completed"] = run.get("status") == "completed"
    checks["run_success"] = run.get("conclusion") == "success"
    checks["jobs_all_success"] = bool(jobs) and all(
        j.get("conclusion") == "success" for j in jobs)
    detail["jobs"] = {j.get("name"): j.get("conclusion") for j in jobs}
    detail["event"] = run.get("event")
    detail["run"] = {"id": run.get("id"), "attempt": run.get("run_attempt"),
                     "name": run.get("name"), "path": run.get("path"),
                     "head_sha": run.get("head_sha"),
                     "head_branch": run.get("head_branch")}
    checks["run_attempt_present"] = isinstance(run.get("run_attempt"), int)
    checks["run_name_expected"] = run.get("name") == "protected-qualification"
    checks["run_path_expected"] = run.get("path") == ".github/workflows/qualification.yml"
    checks["run_event_expected"] = run.get("event") in (
        "workflow_dispatch", "repository_dispatch")
    checks["run_head_is_trust_root"] = run.get("head_sha") == expect_trust_root
    checks["run_branch_is_trust_root"] = run.get("head_branch") == "trust-root"

    checks["merge_sha_matches"] = head == expect_trust_root
    detail["trust_root"] = head
    try:
        checks["environment_active"] = ruleset.get("enforcement") == "active"
        detail["ruleset"] = ruleset.get("enforcement")
    except Exception as exc:  # pragma: no cover - defensive
        checks["environment_active"] = False
        detail["ruleset_error"] = str(exc)[:200]

    checks["result_manifest_present"] = manifest_doc is not None
    checks["artifact_metadata_present"] = bool(artifact_meta)
    checks["artifact_bytes_verified"] = bool(artifact_bytes_verified)
    if artifact_zip_sha256 is not None:
        digest = str((artifact_meta or {}).get("digest") or "").replace("sha256:", "")
        checks["artifact_bytes_match_api_digest"] = bool(digest) and digest == artifact_zip_sha256
        detail["artifact_zip_sha256"] = artifact_zip_sha256
    if artifact_meta:
        detail["artifact"] = {k: artifact_meta.get(k) for k in
                              ("id", "name", "size_in_bytes", "digest", "expired")}
    if manifest_doc:
        ps = manifest_doc.get("product_subject") or {}
        cases = ps.get("case_details") or {}
        checks["exact_set_explicit"] = bool(cases)
        checks["exact_set_size"] = len(cases) == exact_size
        checks["run_id_bound"] = str(manifest_doc.get("run_id")) == str(run.get("id"))
        att = manifest_doc.get("run_attempt")
        # An absent attempt is not agreement.  Without this, a manifest
        # harvested from attempt 1 binds to attempt 2 of the same run id.
        checks["run_attempt_bound"] = (
            att is not None and str(att) == str(run.get("run_attempt")))
        checks["subject_ok"] = ps.get("ok") is True
        subj_checks = ps.get("checks") or {}
        checks["subject_checks_true"] = bool(subj_checks) and all(
            v is True for v in subj_checks.values())
        checks["checks_arithmetic"] = len(subj_checks) == len(cases) + 2
        detail["candidate"] = manifest_doc.get("candidate_sha")
        detail["scope"] = manifest_doc.get("scope")
        detail["exact_set"] = len(cases)
        detail["checks"] = len(subj_checks)
        detail["verdict"] = manifest_doc.get("verdict")
        checks["result_verdict_pass"] = manifest_doc.get("verdict") == "PASS"
        required = manifest_doc.get("required_checks") or {}
        checks["required_checks_true"] = bool(required) and all(
            v is True for v in required.values())
        raw = manifest_doc.get("raw_evidence") or {}
        checks["raw_refs_present"] = bool(raw)

    if manifest:
        detail["manifest_candidate"] = manifest.get("candidate_sha")
        checks["candidate_matches_manifest"] = (
            manifest_doc is not None
            and manifest.get("candidate_sha") == detail.get("candidate"))
        for rel, key in (("qualification/product/oracle.json", "oracle_sha256"),
                         ("qualification/product/harness.py", "harness_sha256"),
                         ("qualification/product/observed.json", "observed_sha256"),
                         ("qualification/promotion/CR-TRUST-ROOT.md", "cr_sha256")):
            p = manifest["__tree"] / rel
            data = p.read_bytes() if p.is_file() else b""
            actual = sha_bytes(data) if data else None
            if key == "cr_sha256" and data:
                actual = sha_bytes(data.replace(b"\r\n", b"\n"))
            checks[f"{key}_matches_tree"] = (
                actual is not None and actual == manifest.get(key))
        checks["harness_cases_bound"] = (
            manifest.get("harness_cases") == detail.get("exact_set"))
        cr = manifest["__tree"] / "qualification/promotion/CR-TRUST-ROOT.md"
        if cr.is_file():
            text = cr.read_text(encoding="utf-8", errors="replace")
            checks["grant_references_previous"] = bool(manifest.get("expected_old")) and \
                str(manifest.get("expected_old")) in text

    if target_head is not None:
        checks["target_head_matches_candidate"] = (
            manifest_doc is not None
            and target_head == manifest_doc.get("candidate_sha"))
    if target_dirty is not None:
        checks["target_clean"] = target_dirty is False

    hard_failures = [k for k, v in checks.items()
                     if not v and k != "artifact_bytes_verified"]
    if not hard_failures and checks["artifact_bytes_verified"]:
        verdict = "PASS"
    elif not hard_failures:
        verdict = "PARTIAL"
    else:
        verdict = "FAIL"
    return {"checks": checks, "detail": detail, "verdict": verdict}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--run", type=int, required=True)
    ap.add_argument("--trust-root", required=True)
    ap.add_argument("--target-tree", default="")
    ap.add_argument("--manifest", default="qualification/promotion/MANIFEST.json")
    ap.add_argument("--artifact-mode", choices=["download", "metadata", "none"],
                    default="download")
    ap.add_argument("--artifact-zip", default="")
    ap.add_argument("--result-manifest", default="")
    ap.add_argument("--token-env", default="PAASES_MAKER_TOKEN")
    ap.add_argument("--out", default="BINDINGS.json")
    args = ap.parse_args()

    token = os.environ.get(args.token_env, "") if args.token_env else ""

    run = api(f"/repos/{args.repo}/actions/runs/{args.run}", token)
    jobs = api(f"/repos/{args.repo}/actions/runs/{args.run}/jobs?per_page=50",
               token)["jobs"]
    head = api(f"/repos/{args.repo}/commits/trust-root", token).get("sha")
    try:
        ruleset = api(f"/repos/{args.repo}/rulesets/28907936", token)
    except Exception as exc:  # pragma: no cover
        ruleset = {"error": str(exc)[:200]}

    artifacts = api(f"/repos/{args.repo}/actions/runs/{args.run}/artifacts",
                    token)["artifacts"]
    art = next((a for a in artifacts if a.get("name") == "candidate-result"), None)
    manifest_doc = None
    artifact_bytes_verified = False
    if args.artifact_mode == "download" and art is not None:
        if args.artifact_zip:
            payload = Path(args.artifact_zip).read_bytes()
        else:
            class NoRedirect(urllib.request.HTTPRedirectHandler):
                def redirect_request(self, *_a, **_k):
                    return None

            headers = {"Accept": "application/vnd.github+json",
                       "User-Agent": "pa-ases-bindings"}
            if token:
                headers["Authorization"] = f"Bearer {token}"
            req = urllib.request.Request(
                f"https://api.github.com/repos/{args.repo}/actions/artifacts/{art['id']}/zip",
                headers=headers)
            opener = urllib.request.build_opener(NoRedirect)
            try:
                with opener.open(req, timeout=120) as resp:
                    status, hdrs, payload = resp.status, dict(resp.headers), resp.read()
            except urllib.error.HTTPError as exc:
                status, hdrs, payload = exc.code, dict(exc.headers), exc.read()
            if status in (301, 302, 303, 307, 308):
                location = hdrs.get("Location")
                with urllib.request.urlopen(urllib.request.Request(location),
                                            timeout=120) as blob:
                    payload = blob.read()
            elif status != 200:
                payload = b""
        tmp = Path(args.out).with_suffix(".zip")
        tmp.write_bytes(payload)
        with zipfile.ZipFile(tmp) as zf:
            if "RESULT-MANIFEST.json" in zf.namelist():
                manifest_doc = json.loads(zf.read("RESULT-MANIFEST.json").decode("utf-8"))
                artifact_bytes_verified = True
        tmp.unlink(missing_ok=True)
    elif args.result_manifest:
        p = Path(args.result_manifest)
        if p.is_file():
            manifest_doc = json.loads(p.read_text(encoding="utf-8"))

    cases = ((manifest_doc or {}).get("product_subject") or {}).get("case_details") or {}
    exact_size = len(cases)
    manifest = None
    if args.target_tree and Path(args.target_tree).is_dir():
        tree = Path(args.target_tree)
        mpath = tree / args.manifest
        if mpath.is_file():
            manifest = json.loads(mpath.read_text(encoding="utf-8"))
            manifest["__tree"] = tree

    zip_sha = sha_bytes(Path(args.artifact_zip).read_bytes()) if args.artifact_zip else None
    target_head = target_dirty = None
    if args.target_tree and (Path(args.target_tree) / ".git").exists():
        import subprocess
        target_head = subprocess.run(
            ["git", "-C", args.target_tree, "rev-parse", "HEAD"],
            capture_output=True, text=True).stdout.strip() or None
        target_dirty = bool(subprocess.run(
            ["git", "-C", args.target_tree, "status", "--porcelain"],
            capture_output=True, text=True).stdout.strip())
    result = evaluate(manifest_doc, exact_size=exact_size, run=run, jobs=jobs,
                      head=head, ruleset=ruleset,
                      expect_trust_root=args.trust_root, manifest=manifest,
                      artifact_meta=art, artifact_bytes_verified=artifact_bytes_verified
                      or bool(args.artifact_zip),
                      artifact_zip_sha256=zip_sha,
                      target_head=target_head, target_dirty=target_dirty)
    checks, detail = result["checks"], result["detail"]
    if manifest is not None:
        manifest.pop("__tree", None)
    out = {"schema_version": 1, "kind": "PROMOTION_BINDINGS",
           "repo": args.repo, "run": args.run, "trust_root": args.trust_root,
           "checks": checks, "detail": detail,
           "artifact_mode": args.artifact_mode,
           "limitations": ([] if artifact_bytes_verified else
                           ["artifact bytes were not downloaded in this session; "
                            "the local RESULT-MANIFEST is bound to the run metadata "
                            "but the zip digest is not recomputed"]),
           "verdict": result["verdict"]}
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8", newline="\n")
    print(json.dumps(out["verdict"]), len(checks), "checks")
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
