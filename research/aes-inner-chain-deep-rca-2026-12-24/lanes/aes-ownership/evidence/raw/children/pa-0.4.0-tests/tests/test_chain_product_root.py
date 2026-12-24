"""The thin chain must package the product, not the execution root."""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from pa_ases.chain import run_thin_chain  # noqa: E402


def test_chain_completes_with_s10_packaging_the_product(tmp_path):
    result = run_thin_chain(tmp_path / "chain", sources=REPO / "sources.json")
    if result["status"] != "COMPLETE":
        import glob
        for path in sorted(glob.glob(str(tmp_path / "chain" / "exec" / "state" / "task-*.json"))):
            doc = json.loads(Path(path).read_text(encoding="utf-8"))
            if doc.get("status") != "APPLIED":
                print("TASK", doc.get("task"), doc.get("status"), str(doc.get("error"))[:300])
        print("STEPS", result.get("steps"))
    assert result["status"] == "COMPLETE", result.get("steps")
    assert result["summary"]["installed_version"]
    dist = tmp_path / "chain" / "dist"
    assert (dist / "core" / "manifest.json").is_file()
