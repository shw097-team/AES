"""B5 self-host: use the qualified vN entry to build and verify an isolated vN+1."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pa_ases import cases  # noqa: E402
from pa_ases.assure import run_exact_set  # noqa: E402
from pa_ases.bundle import import_bundle, validate_bundle as vb  # noqa: E402
from pa_ases.compiler import revise  # noqa: E402
from pa_ases.deliver import build_dist, install  # noqa: E402
from pa_ases.execution import Budget, Executor, read_dag  # noqa: E402
from pa_ases.pte_helpers import Ctx  # noqa: E402
from pa_ases.tasks import TaskContext, registry  # noqa: E402
from pa_ases.util import read_json, sha256_file, write_json  # noqa: E402

THIN = ["SRC06:T-E2E", "SRC06:T-NEG", "SRC06:T-RAW", "SRC04:P0-01", "SRC04:P0-04",
        "SRC04:P0-24", "SRC04:P0-31", "SRC04:P0-32", "SRC04:P0-48"]


def main(product: Path, vn_bundle: Path, out: Path) -> int:
    product = Path(product).resolve()
    vn_bundle = Path(vn_bundle).resolve()
    out = Path(out).resolve()
    if out.exists():
        import shutil
        shutil.rmtree(out)
    out.mkdir(parents=True)
    steps = {}

    vn = vb(vn_bundle)
    vn_files_before = {f["path"]: f["sha256"] for f in vn["files"]}
    steps["vn_validated"] = {"digest": vn["bundle_digest"], "revision": vn["revision"]}

    change = {
        "reason": "B5 self-host: product-led revision of the approved thin bundle",
        "affected_cases": ["SRC04:P0-01", "SRC04:P0-04"],
        "revision": vn["revision"] + "+selfhost",
        "source_refs": ["B5-SELFHOST"],
    }
    rev = revise(vn_bundle, change, out / "bundle-vn1")
    v2 = vb(out / "bundle-vn1")
    steps["revise"] = {"digest": v2["bundle_digest"], "base_digest": rev["revision_record"]["base_digest"],
                       "affected": rev["revision_record"]["affected_cases"]}

    imported = import_bundle(out / "bundle-vn1", out / "exec")
    steps["import"] = imported

    sources = read_json(product / "sources.json")
    dag = read_dag(out / "exec" / imported["dag_ref"])
    tc = TaskContext(out / "exec", sources, out / "bundle-vn1", product_root=product)
    run = Executor(out / "exec" / "state", registry(tc), Budget(20, 900)).run(dag, imported["bundle_digest"])
    steps["execute"] = {"status": run["status"],
                        "applied": sum(1 for v in run["results"].values() if v["status"] == "APPLIED")}

    oracle = {
        "SRC06:T-E2E": "self-host chain readback",
        "SRC06:T-NEG": "seed defect RED then GREEN",
        "SRC06:T-RAW": "raw non-zero rejected despite summary",
        "SRC04:P0-01": "content/name/id saved",
        "SRC04:P0-04": "bytes match original",
        "SRC04:P0-24": "document survives restart",
        "SRC04:P0-31": "browser-operable UI",
        "SRC04:P0-32": "success or explicit error",
        "SRC04:P0-48": "checkpoint resume without redo",
    }
    runs = out / "runs"

    def runner(cid):
        fn = {"SRC04:P0-01": cases.p0_01, "SRC04:P0-04": cases.p0_04, "SRC04:P0-24": cases.p0_24,
              "SRC04:P0-31": cases.p0_31, "SRC04:P0-32": cases.p0_32, "SRC04:P0-48": cases.p0_48,
              "SRC06:T-NEG": cases.t_neg, "SRC06:T-RAW": cases.t_raw}[cid]
        return lambda: fn(Ctx(cid, runs / cid.replace(":", "_"), sources, product))

    runners = {cid: runner(cid) for cid in THIN if cid != "SRC06:T-E2E"}
    runners["SRC06:T-E2E"] = lambda: {"ok": v2["bundle_digest"] != vn["bundle_digest"]
                                      and imported["bundle_digest"] == v2["bundle_digest"]
                                      and all(v["status"] == "APPLIED" for v in run["results"].values()),
                                      "vn_plus_one": v2["bundle_digest"], "vn": vn["bundle_digest"]}
    receipt = run_exact_set(exact_ids=THIN, runners=runners, oracle=oracle,
                            subject_dir=out / "bundle-vn1", out_dir=out / "assurance",
                            raw_dir=out / "assurance" / "raw", scope="B5-selfhost-local")
    steps["assure"] = {"verdict": receipt["verdict"], "failures": receipt["failures"]}

    dist = build_dist(product, out / "dist-vn1")
    inst = install(out / "dist-vn1", out / "installed-vn1")
    steps["deliver"] = {"version": inst["version"], "dist_digest": dist["dist_digest"],
                        "readback": all(r["ok"] for r in inst["readback"])}

    vn_after = vb(vn_bundle)
    preserved = ({f["path"]: f["sha256"] for f in vn_after["files"]} == vn_files_before
                 and vn_after["bundle_digest"] == vn["bundle_digest"])
    steps["vn_preserved"] = {"digest_unchanged": preserved,
                             "file_count": len(vn_after["files"])}

    ok = (steps["execute"]["status"] == "COMPLETE" and receipt["verdict"] == "PASS"
          and steps["deliver"]["readback"] and preserved
          and v2["bundle_digest"] != vn["bundle_digest"])
    record = {
        "schema_version": 1,
        "kind": "B5_SELFHOST_EVIDENCE",
        "product_head_file": str(product / "core" / "manifest.json"),
        "core_manifest_sha256": sha256_file(product / "core" / "manifest.json"),
        "vn": {"bundle": vn["bundle_digest"], "revision": vn["revision"]},
        "vn_plus_one": {"bundle": v2["bundle_digest"], "revision": v2["revision"],
                        "assurance_receipt": receipt["receipt_digest"]},
        "steps": steps,
        "verdict": "PASS_LOCAL" if ok else "FAIL",
        "qualification": "TEST_ENV_ONLY",
    }
    write_json(out / "selfhost.json", record)
    print(json.dumps({"verdict": record["verdict"], "vn": vn["bundle_digest"][:12],
                      "vn1": v2["bundle_digest"][:12], "assurance": receipt["verdict"],
                      "preserved": preserved}, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])))
