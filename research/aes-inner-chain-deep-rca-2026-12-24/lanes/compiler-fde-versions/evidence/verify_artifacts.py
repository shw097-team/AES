import subprocess, json, hashlib, zipfile, io
from pathlib import Path

REPO = Path(r"C:\Projects\Agent_Workspace\AES_Workspace\AES-PA-ASES")
AES = Path(r"C:\Projects\Agent_Workspace\AES_Workspace\AES")
LANE = Path(__file__).resolve().parent.parent
EV = LANE / "evidence"

def git(repo, *args, binary=False):
    p = subprocess.run(["git", *args], cwd=str(repo), capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode("utf-8", "replace"))
    return p.stdout if binary else p.stdout.decode("utf-8","replace")
def sha(b):
    if isinstance(b,str): b=b.encode("utf-8")
    return hashlib.sha256(b).hexdigest()

def members_from_zip(b):
    out={}
    with zipfile.ZipFile(io.BytesIO(b)) as zf:
        for i in zf.infolist():
            d=zf.read(i)
            out[i.filename]={"bytes":len(d),"sha256":sha(d),"crlf":b"\r\n" in d,"date_time":list(i.date_time),"compress_type":i.compress_type,"create_system":i.create_system,"external_attr":i.external_attr}
    return out

def tree_from_git(c, prefix):
    names=git(REPO,"ls-tree","-r","--name-only",c,"--",prefix).splitlines()
    out={}
    for n in names:
        if not n: continue
        b=git(REPO,"show",f"{c}:{n}",binary=True)
        out[n[len(prefix)+1:]]={"bytes":len(b),"sha256":sha(b),"crlf":b"\r\n" in b}
    return out

def tdigest(files, key="sha256"):
    s="".join(f"{k}\0{v['bytes']}\0{v[key]}\n" for k,v in sorted(files.items()))
    return sha(s.encode())

out={"tags":{}, "receipt_checks":{}, "cache":{}, "v1_vs_aes":{}}
STAGES = {
 "0.3.4/0.1.0 baseline (8a9493e)": "8a9493e3491a76996825a6f9940ac4b7a7eb4cb8",
 "0.3.5/0.1.1 tag (5b8d819)": "5b8d819ff05d7b665bf9e940ce848de1e00fcd4a",
 "0.4.0/0.2.0 tag (cca5fbe)": "cca5fbe2df2130d5de97e0afd8ecfcdbbe5ba0e7",
 "0.5.0/0.4.0 tag (6333584)": "633358414f4d98318646799dda250a323e9d4008",
}
for label,c in STAGES.items():
    rec={"commit":c,"tree":git(REPO,"rev-parse",c+"^{tree}").strip(),"packages":{}}
    for pkg in ["pa-ases-blueprint-compiler","pa-ases-fde-stack"]:
        zp=f"plugin-dist/{pkg}.zip"
        zb=git(REPO,"show",f"{c}:{zp}",binary=True)
        zm=members_from_zip(zb)
        dt=tree_from_git(c,f"plugin-dist/{pkg}")
        base=pkg+"/"
        ziprel={k[len(base):]:v for k,v in zm.items() if k.startswith(base)}
        eq = sorted(ziprel)==sorted(dt) and all(ziprel[k]["sha256"]==dt[k]["sha256"] for k in dt)
        pjblob=git(REPO,"show",f"{c}:plugin-dist/{pkg}/plugin.json",binary=True)
        rec["packages"][pkg]={
            "zip_bytes":len(zb),"zip_sha256":sha(zb),"zip_members":zm,
            "zip_member_sha256_equals_dist_tree":eq,
            "dist_plugin_json":{"sha256":sha(pjblob),"bytes":len(pjblob),"crlf":b"\r\n" in pjblob,"version":json.loads(pjblob.decode("utf-8"))["version"]},
            "dist_files":dt,"dist_tdigest":tdigest(dt),
            "zip_payload_tdigest":tdigest(ziprel),
            "zip_member_crlf":{k:v["crlf"] for k,v in ziprel.items() if v["crlf"]},
            "zip_has_runtime_py": any(k.endswith(".py") for k in ziprel),
        }
    out["tags"][label]=rec

# receipt checks
def blob(c,path):
    try: return git(REPO,"show",f"{c}:{path}",binary=True)
    except Exception: return None
rc={}
for c,label,receipt_path in [
  ("5b8d819ff05d7b665bf9e940ce848de1e00fcd4a","0.3.5/0.1.1","delivery/evidence/pytest-v0.3.5-v0.1.1-2026-12-21-receipt.json"),
  ("cca5fbe2df2130d5de97e0afd8ecfcdbbe5ba0e7","0.4.0/0.2.0","delivery/evidence/r2p8-remediation-receipt-2026-12-21.json"),
  ("633358414f4d98318646799dda250a323e9d4008","0.5.0/0.4.0","delivery/evidence/v1-owner-runtime-2026-12-24/release-receipt.json")]:
    r=json.loads(blob(c,receipt_path))
    entry={"receipt_path":receipt_path,"raw":r}
    # raw log sha
    if "raw_log" in r:
        raw=blob(c,r["raw_log"]); entry["raw_log_exists"]=raw is not None
        if raw is not None:
            entry["raw_log_actual_sha256"]=sha(raw); entry["raw_log_matches_claim"]= (r.get("raw_sha256")==sha(raw))
            entry["raw_log_bytes"]=len(raw); entry["raw_log_tail"]=raw.decode("utf-8","replace").strip().splitlines()[-1:]
    elif "pytest" in r and isinstance(r["pytest"],dict):
        raw=blob(c,r["pytest"]["raw_log"]); entry["raw_log_exists"]=raw is not None
        if raw is not None:
            entry["raw_log_actual_sha256"]=sha(raw); entry["raw_log_matches_claim"]= (r["pytest"].get("raw_sha256")==sha(raw))
            entry["raw_log_bytes"]=len(raw); entry["raw_log_tail"]=raw.decode("utf-8","replace").strip().splitlines()[-1:]
    # zip hashes
    if c.startswith("6333584"):
        actual={}
        for pkg in ["pa-ases-blueprint-compiler","pa-ases-fde-stack"]:
            zb=blob(c,f"plugin-dist/{pkg}.zip"); actual[pkg]={"zip_sha256":sha(zb),"zip_bytes":len(zb),
              "plugin_json_sha256":sha(blob(c,f"plugin-dist/{pkg}/plugin.json")),"zip_has_runtime_py": any(n.endswith('.py') for n in members_from_zip(zb))}
        entry["actual_vs_claim"]=actual
        # runtime sha claims
        rs={}
        for name,claimed in r.get("runtime_sha256",{}).items():
            b=blob(c,f"src/pa_ases/{name}"); rs[name]={"claimed":claimed,"actual":sha(b) if b else None,"match": (sha(b)==claimed) if b else None}
        entry["runtime_sha_checks"]=rs
        # pytest receipt nested
        pr=json.loads(blob(c,r["verification"]["pytest_receipt"]))
        entry["pytest_receipt"]=pr
        raw=blob(c,pr["raw_log"]); entry["pytest_raw_actual_sha256"]=sha(raw); entry["pytest_raw_matches_receipt"]=(sha(raw)==pr["raw_sha256"]); entry["pytest_raw_bytes"]=len(raw)
    rc[label]=entry
out["receipt_checks"]=rc

# cache comparisons against repo HEAD dist + zip
def tree_actual(root):
    root=Path(root); out={}
    if not root.exists(): return None
    for p in sorted(root.rglob("*")):
        if p.is_file():
            b=p.read_bytes(); out[p.relative_to(root).as_posix()]={"bytes":len(b),"sha256":sha(b),"crlf":b"\r\n" in b}
    return out
head_dist={pkg: tree_actual(REPO/f"plugin-dist/{pkg}") for pkg in ["pa-ases-blueprint-compiler","pa-ases-fde-stack"]}
for pkg in head_dist:
    out.setdefault("head_dist",{})[pkg]={"tdigest":tdigest(head_dist[pkg]),"files":head_dist[pkg]}
caches={
 "aes-current-v100-20261224": Path(r"C:\Users\user\.codex\plugins\cache\aes-current-v100-20261224"),
 "aes-fullstack-v100": Path(r"C:\Users\user\.codex\plugins\cache\aes-fullstack-v100"),
 "pa-ases-aes-local": Path(r"C:\Users\user\.codex\plugins\cache\pa-ases-aes-local"),
 "codex-local-plugins/current-v100-20261224": Path(r"C:\Projects\Agent_Workspace\AES_Workspace\codex-local-plugins\current-v100-20261224"),
 "codex-local-plugins/fullstack-v100": Path(r"C:\Projects\Agent_Workspace\AES_Workspace\codex-local-plugins\fullstack-v100"),
}
for cname,root in caches.items():
    rec={}
    for pkg in ["pa-ases-blueprint-compiler","pa-ases-fde-stack"]:
        d=root/pkg
        if not d.exists(): continue
        # version dir or direct
        vdirs=[x for x in d.iterdir() if x.is_dir()]
        candidates = [x for x in vdirs if (x/"plugin.json").is_file()] or [d]
        for vd in candidates:
            t=tree_actual(vd)
            if not t: continue
            hd=head_dist[pkg]
            # map keys: if direct, can contain refs/skills only (through .agents?) skip if no plugin.json
            rec[pkg]={"path":str(vd),"version_dir":vd.name,"files":t,"file_count":len(t),"tdigest":tdigest(t),
                      "equals_repo_dist": t==hd,
                      "diff_vs_repo_dist": sorted(set(t.keys())^set(hd.keys())) or [k for k in t if k in hd and t[k]["sha256"]!=hd[k]["sha256"]],
                      "has_runtime_py": any(k.endswith(".py") for k in t),
                      "plugin_json":t.get("plugin.json")}
    out["cache"][cname]=rec

# AES caches runtime v1 modules hashes
aes_roots={
 "AES repo HEAD": AES/"src/aes",
 "cache aes-current-v100-20261224": Path(r"C:\Users\user\.codex\plugins\cache\aes-current-v100-20261224\aes\1.0.0\runtime\src\aes"),
 "cache aes-fullstack-v100": Path(r"C:\Users\user\.codex\plugins\cache\aes-fullstack-v100\aes\1.0.0\runtime\src\aes"),
}
out["aes_runtime_caches"]={}
for label,r in aes_roots.items():
    rec={}
    for name in ["oirp_v1.py","compiler_v1.py","sbb_v1.py","fde_v1.py","delivery_v1.py","assure_v1.py","trust_anchors.py","child_runtime.py"]:
        p=r/name; rec[name]={"exists":p.exists(),"bytes":p.stat().st_size if p.exists() else None,"sha256":sha(p.read_bytes()) if p.exists() else None}
    out["aes_runtime_caches"][label]=rec

# v1 child modules vs AES S0 328e0e7
pairs=[("oirp_v1.py","src/aes/oirp_v1.py"),("compiler_v1.py","src/aes/compiler_v1.py"),("sbb_v1.py","src/aes/sbb_v1.py"),("fde_v1.py","src/aes/fde_v1.py"),("delivery_v1.py","src/aes/delivery_v1.py")]
import difflib
for name,ap in pairs:
    a=git(AES,"show","328e0e7:"+ap,binary=True).decode("utf-8")
    b=(REPO/"src/pa_ases"/name).read_text(encoding="utf-8")
    al,bl=a.splitlines(),b.splitlines()
    changed_lines=[i+1 for i,(x,y) in enumerate(zip(al,bl)) if x!=y]
    out["v1_vs_aes"][name]={"aes_s0_sha256":sha(a.encode()),"aes_s0_bytes":len(a.encode()),"aes_s0_lines":len(al),
        "pa_head_sha256":sha(b.encode()),"pa_head_bytes":len(b.encode()),"pa_head_lines":len(bl),
        "identical_bytes": a==b, "line_count_equal": len(al)==len(bl),
        "differing_line_numbers": changed_lines,
        "differing_lines_aes": [al[i-1] for i in changed_lines],
        "differing_lines_pa": [bl[i-1] for i in changed_lines]}
# assure_v1 vs AES S0 trust_anchors
ta=git(AES,"show","328e0e7:src/aes/trust_anchors.py",binary=True).decode("utf-8").splitlines()
av=(REPO/"src/pa_ases/assure_v1.py").read_text(encoding="utf-8").splitlines()
out["assure_v1_vs_trust_anchors"]={"assure_v1_lines":len(av),"assure_v1_sha256":sha("\n".join(av).encode()),
 "snippet_match_ignoring_docstring_and_blank": None}
# extract funcs from trust_anchors lines 24-82 roughly and compare normalized
seg="\n".join(ta[23:82])
norm=lambda s: "\n".join(l for l in s.splitlines() if l.strip() and not l.strip().startswith('"""') and not l.strip().startswith('#'))
out["assure_v1_vs_trust_anchors"]["normalized_equal"]= norm(seg).strip()==norm("\n".join(av[9:])).strip()
out["assure_v1_vs_trust_anchors"]["trust_anchors_lines_24_82"]=ta[23:82]
out["assure_v1_vs_trust_anchors"]["assure_v1_lines_full"]=av

(EV/"artifact_verification.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
# compact summary print
for label,rec in out["tags"].items():
    print("\nTAG",label, rec["commit"][:10])
    for pkg,p in rec["packages"].items():
        print(" ",pkg, p["zip_sha256"][:16], p["zip_bytes"], "pj",p["dist_plugin_json"]["sha256"][:16],"ver",p["dist_plugin_json"]["version"],"crlf_pj",p["dist_plugin_json"]["crlf"],"zip==dist",p["zip_member_sha256_equals_dist_tree"],"zip_crlf_members",list(p["zip_member_crlf"]), "zip_runtime_py",p["zip_has_runtime_py"])
for label,rec in rc.items():
    print("\nRECEIPT",label, "raw_matches", rec.get("raw_log_matches_claim"), rec.get("raw_log_actual_sha256"), "tail",rec.get("raw_log_tail"))
    if "runtime_sha_checks" in rec:
        print("  runtime sha all match:",all(v["match"] for v in rec["runtime_sha_checks"].values()), "pytest_raw_matches", rec["pytest_raw_matches_receipt"], rec["pytest_receipt"]["passed"],rec["pytest_receipt"]["skipped"],rec["pytest_receipt"]["summary"])
        for pkg,a in rec["actual_vs_claim"].items(): print("  ",pkg,a)
for label,rec in out["cache"].items():
    print("\nCACHE",label)
    for pkg,c in rec.items(): print("  ",pkg,c["version_dir"],"files",c["file_count"],"tdigest",c["tdigest"][:16],"eq_repo_dist",c["equals_repo_dist"],"diff",c["diff_vs_repo_dist"],"has_py",c["has_runtime_py"],"pj_sha",(c["plugin_json"] or {}).get("sha256","")[:16])
print("\nHEAD DIST", {p: v["tdigest"][:16] for p,v in out["head_dist"].items()})
print("\nV1 vs AES S0:")
for k,v in out["v1_vs_aes"].items(): print(" ",k,"identical_bytes",v["identical_bytes"],"differing_lines",v["differing_line_numbers"],"aes sha",v["aes_s0_sha256"][:16],"pa sha",v["pa_head_sha256"][:16])
print("assure_v1 normalized_equal vs trust_anchors S0:", out["assure_v1_vs_trust_anchors"]["normalized_equal"])
print("AES runtime cache hashes:")
for l,rec in out["aes_runtime_caches"].items():
    print(" ",l, {k:(v["bytes"],v["sha256"][:10] if v["sha256"] else None) for k,v in rec.items()})


