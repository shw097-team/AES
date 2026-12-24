import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pa_ases.bundle import build_bundle
from pa_ases.bundle_info import summary

PACKS = {f"pack0{i}": f"# pack {i}\n" for i in range(1, 5)}

def test_bundle_info_summary(tmp_path):
    out = tmp_path / "b"
    b = build_bundle(out, mission_id="M", revision="r1", base_ref="none", target_ref="t",
                     acceptance_ref="a", scope_ref="s", packs=PACKS,
                     dag_rows=[{"task_id": "T01", "depends_on": ""}],
                     source_refs=[{"turn": "T1", "role": "explicit"}])
    s = summary(out)
    assert s["bundle_digest"] == b["bundle_digest"]
    assert s["file_count"] == len(b["files"])
