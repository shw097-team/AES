import subprocess, json, hashlib, os, sys, zipfile
from pathlib import Path

REPO = Path(r"C:\Projects\Agent_Workspace\AES_Workspace\AES-PA-ASES")
LANE = Path(__file__).resolve().parent.parent
EV = LANE / "evidence"

def git(*args, binary=False):
    p = subprocess.run(["git", *args], cwd=str(REPO), capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(f"git {args} failed: {p.stderr.decode('utf-8','replace')}")
    return p.stdout if binary else p.stdout.decode("utf-8", "replace")

def sha_bytes(b): return hashlib.sha256(b).hexdigest()

MILESTONES = {
  "baseline_8a9493e": "8a9493e3491a76996825a6f9940ac4b7a7eb4cb8",
  "cand_strict_gate_10135b6": "10135b64987f077d689d126a937d60c84ba916bb",
  "cand_skills_6903a0e": "6903a0ef2b0507221b2d3b5fee54f01ce88b3c49",
  "cand_gate_guard_97840fd": "97840fddb315f8ad11984fe75c35b64d5b3909b1",
  "release_0.3.5_0.1.1_e03fc83": "e03fc83d6057fd8f4268e4d1fe44d6657db1e5c7",
  "tag_0.3.5_0.1.1_5b8d819": "5b8d819ff05d7b665bf9e940ce848de1e00fcd4a",
  "test_clockfix_50b837e": "50b837ef72eee3f9ce9ec9c0a999245c45b1a6ab",
  "promote_test_only_b891ff4": "b891ff4255aee237bdd6007051c87bd491f2d87b",
  "tag_0.4.0_0.2.0_cca5fbe": "cca5fbe2df2130d5de97e0afd8ecfcdbbe5ba0e7",
  "tag_0.5.0_0.4.0_6333584": "633358414f4d98318646799dda250a323e9d4008",
}

out = {"repo": str(REPO), "milestones": {}, "tags": [], "pairs": {}}
for name, c in MILESTONES.items():
    meta = git("show", "-s", "--format=%H%n%ad%n%an%n%P%n%s%n%b", "--date=iso-strict", c).strip().split("\n")
    tree = git("rev-parse", f"{c}^{{tree}}").strip()
    out["milestones"][name] = {
        "commit": meta[0], "date": meta[1], "author": meta[2], "parents": meta[3].split(),
        "subject": meta[4], "tree": tree,
        "files": len([x for x in git("ls-tree","-r","--name-only",c).splitlines() if x]),
    }
    # plugin.json / manifests at this commit
    for rel in ["plugin-dist/pa-ases-blueprint-compiler/plugin.json","plugin-dist/pa-ases-fde-stack/plugin.json",
                "packages/blueprint-compiler/manifest.json","packages/fde-stack/manifest.json"]:
        try:
            b = git("show", f"{c}:{rel}", binary=True)
            try:
                obj = json.loads(b.decode("utf-8-sig"))
                version = obj.get("version") or obj.get("package_digest")
            except Exception:
                version = None
            out["milestones"][name][rel] = {"sha256": sha_bytes(b), "bytes": len(b), "version": version}
        except Exception as e:
            out["milestones"][name][rel] = None
    for rel in ["plugin-dist/pa-ases-blueprint-compiler.zip","plugin-dist/pa-ases-fde-stack.zip"]:
        try:
            b = git("show", f"{c}:{rel}", binary=True)
            out["milestones"][name][rel] = {"sha256": sha_bytes(b), "bytes": len(b)}
        except Exception:
            out["milestones"][name][rel] = None

for line in git("for-each-ref", "refs/tags", "--format=%(refname:short)|%(objecttype)|%(objectname)|%(*objectname)|%(creatordate:iso-strict)|%(subject)").splitlines():
    parts = line.split("|")
    if len(parts) >= 6 and ("aes-pa-ases" in parts[0] or "blueprint-compiler" in parts[0] or "fde-stack" in parts[0] or "release/2026-12-12" in parts[0] or "baseline" in parts[0]):
        out["tags"].append(dict(zip(["tag","type","object","peeled","created","subject"], parts[:6])))

pairs = [
  ("baseline_8a9493e", "release_0.3.5_0.1.1_e03fc83", "0.3.4/0.1.0 -> 0.3.5/0.1.1 (version bump commit only)"),
  ("release_0.3.5_0.1.1_e03fc83", "tag_0.3.5_0.1.1_5b8d819", "0.3.5/0.1.1 version-bump -> tagged receipt commit"),
  ("baseline_8a9493e", "tag_0.3.5_0.1.1_5b8d819", "0.3.4/0.1.0 -> 0.3.5/0.1.1 full"),
  ("tag_0.3.5_0.1.1_5b8d819", "tag_0.4.0_0.2.0_cca5fbe", "0.3.5/0.1.1 -> 0.4.0/0.2.0"),
  ("tag_0.4.0_0.2.0_cca5fbe", "tag_0.5.0_0.4.0_6333584", "0.4.0/0.2.0 -> 0.5.0/0.4.0"),
]
for a,b,label in pairs:
    ca, cb = MILESTONES[a], MILESTONES[b]
    numstat = git("diff", "--numstat", ca, cb)
    name_status = git("diff", "--name-status", ca, cb)
    rows=[]
    for ln in numstat.splitlines():
        cols=ln.split("\t")
        if len(cols)>=3:
            rows.append({"added": cols[0], "deleted": cols[1], "path": cols[2]})
    out["pairs"][f"{a}..{b}"] = {"label": label, "commit_a": ca, "commit_b": cb,
        "numstat": rows,
        "name_status": [x for x in name_status.splitlines() if x],
        "shortstat": git("diff", "--shortstat", ca, cb).strip()}

# commit-by-commit stats between baseline and 0.5.0
out["commit_stats"] = {}
for name in ["cand_strict_gate_10135b6","cand_skills_6903a0e","cand_gate_guard_97840fd","release_0.3.5_0.1.1_e03fc83","tag_0.3.5_0.1.1_5b8d819","test_clockfix_50b837e","promote_test_only_b891ff4","tag_0.4.0_0.2.0_cca5fbe","tag_0.5.0_0.4.0_6333584"]:
    c = MILESTONES[name]
    out["commit_stats"][name] = {"commit": c, "numstat": [dict(zip(["added","deleted","path"], ln.split("\t")[:3])) for ln in git("diff-tree","--no-commit-id","--numstat","-r",c).splitlines() if ln.strip()],
        "shortstat": git("show","--shortstat","--format=",c).strip()}

# archive zips hashes at HEAD
arch=[]
for p in sorted((REPO/"archive").rglob("*.zip")):
    b=p.read_bytes()
    with zipfile.ZipFile(p) as zf:
        members=[{"name":i.filename,"size":i.file_size,"sha256":sha_bytes(zf.read(i))} for i in zf.infolist()]
    arch.append({"path":p.relative_to(REPO).as_posix(),"bytes":len(b),"sha256":sha_bytes(b),"members":members})
out["archives"]=arch

# current plugin-dist/zips data
pd={}
for rel in ["plugin-dist/pa-ases-blueprint-compiler/plugin.json","plugin-dist/pa-ases-fde-stack/plugin.json"]:
    b=(REPO/rel).read_bytes(); pd[rel]={"sha256":sha_bytes(b),"bytes":len(b)}
for rel in ["plugin-dist/pa-ases-blueprint-compiler.zip","plugin-dist/pa-ases-fde-stack.zip"]:
    p=REPO/rel; b=p.read_bytes()
    with zipfile.ZipFile(p) as zf:
        infos=[]
        for i in zf.infolist():
            data=zf.read(i)
            infos.append({"name":i.filename,"size":i.file_size,"compress_size":i.compress_size,"date_time":list(i.date_time),"crc":f"{i.CRC:08x}","sha256":sha_bytes(data),"create_system":i.create_system,"external_attr":i.external_attr,"compress_type":i.compress_type,"has_crlf":b"\r\n" in data})
    pd[rel]={"sha256":sha_bytes(b),"bytes":len(b),"members":infos}
out["current_plugin_dist"]=pd

(EV/"git_versions.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("written", (EV/"git_versions.json").stat().st_size)
