import json, sys
from pathlib import Path
sys.path.insert(0, r"C:\Projects\Agent_Workspace\AES_Workspace\AES\src")
from aes import closure
root = Path(r"C:\Projects\Agent_Workspace\AES_Workspace\AES")
s,_ = closure.read_sources(root/"AMBP"/"sources.json")
c,_ = closure.read_cases(root/"AMBP"/"acceptance"/"cases.tsv")
ct = closure.project_universe(s, c)
ledger = {
 "schema_version":1,"mission_id":"AES",
 "plan_revision":"WRONG-REVISION-SHOULD-BE-REJECTED",
 "subject_sha256":"a"*64,"oracle_sha256":"b"*64,
 "authorization_ref":"OWNER-AUTHORIZATION-2026-12-21-r11.md",
 "environment_digest":"env",
 "tasks":{t:{"status":"ACCEPTED"} for t in ct["tasks"]},
 "acceptance":{x:{"verdict":"PASS","raw_ref":"r","review_ref":"v","subject_sha256":"a"*64,
                  "oracle_sha256":"b"*64,"evidence_kind":"RUNTIME"} for x in ct["cases"]},
}
res = closure.evaluate_ledger(ct, ledger)
print(json.dumps({"ok": res["ok"], "errors": res["errors"]}, ensure_ascii=False))
assert res["ok"] is False and any("PLAN_REVISION" in e for e in res["errors"]), "D1_REAL_DEFECT_STILL_PRESENT"
print("D1_FIXED")
