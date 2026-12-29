"""Task registry backing the native DAG (see openspec tasks.md S01-S12)."""

from __future__ import annotations

from pathlib import Path

from . import cases
from .compiler import discover
from .execution import Budget, Executor, read_dag
from .pte_helpers import Ctx
from .util import PaAsesError, now_iso, read_json, write_json

import importlib.util
import sys


class TaskContext:
    def __init__(self, root: Path, sources: dict, bundle_dir: Path | None = None,
                 product_root: Path | None = None):
        self.root = Path(root)
        self.sources = sources
        self.bundle_dir = bundle_dir
        # S10/S12 package the product, not the execution root: the root only
        # holds imports, checkpoints and artifacts.
        self.product_root = Path(product_root) if product_root else self.root
        self.artifacts = self.root / "artifacts"
        self.artifacts.mkdir(parents=True, exist_ok=True)

    def ctx(self, case_id: str) -> Ctx:
        return Ctx(case_id=case_id, workdir=self.root / "runs" / case_id.replace(":", "_"),
                   sources=self.sources, product_root=self.root)

    def record(self, name: str, data: dict) -> str:
        path = self.artifacts / f"{name}.json"
        write_json(path, {"created_at": now_iso(), **data})
        return path.relative_to(self.root).as_posix()


def load_registry(path: Path, tc: TaskContext) -> dict:
    """Load a project-specific TaskRef registry from a Python file.

    The module may expose ``registry(tc)`` returning a dict of task id ->
    callable, or a module-level ``TASKS`` dict.  This is the Native Builder
    seam for new projects: fixed S01-S12 do not have to cover every DAG.
    """
    path = Path(path).resolve()
    if not path.is_file():
        raise PaAsesError("MISSING_MEMBER", f"沒有 registry 模組 {path}")
    spec = importlib.util.spec_from_file_location(f"pa_ases_registry_{path.stem}", path)
    if spec is None or spec.loader is None:
        raise PaAsesError("SCHEMA_UNSUPPORTED", f"registry 無法載入 {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    factory = getattr(module, "registry", None)
    if callable(factory):
        result = factory(tc)
    else:
        result = getattr(module, "TASKS", None)
    if not isinstance(result, dict) or not result:
        raise PaAsesError("SCHEMA_UNSUPPORTED", "registry 必須回傳非空 dict")
    if not all(callable(fn) for fn in result.values()):
        raise PaAsesError("SCHEMA_UNSUPPORTED", "registry 每個 task 必須可呼叫")
    return result


def registry(tc: TaskContext) -> dict:
    def s01(row):
        ledger = discover(tc.sources)
        return {"ledger": tc.record("S01-intent-ledger", ledger), "items": len(ledger["items"]),
                "missing": len(ledger["missing"])}

    def s02(row):
        if not tc.bundle_dir:
            raise PaAsesError("MISSING_MEMBER", "沒有 bundle")
        from .bundle import validate_bundle
        bundle = validate_bundle(tc.bundle_dir)
        return {"bundle_digest": bundle["bundle_digest"], "packs": len(bundle["files"])}

    def s03(row):
        current = read_json(tc.root / "current.json")
        return {"bundle_digest": current["bundle_digest"], "dag_ref": current["dag_ref"]}

    def s04(row):
        hosts = tc.sources.get("hosts", [])
        states = {h["host"]: h.get("state", "UNVERIFIED") for h in hosts}
        return {"hosts": states, "chat_install": states.get("Chat", "UNVERIFIED")}

    def s05(row):
        budget = {"max_tasks": 12, "max_seconds": 3600, "remaining_tasks": 12}
        return {"plan": tc.record("S05-plan", budget), **budget}

    def s06(row):
        thin = ["SRC04:P0-01", "SRC04:P0-04", "SRC04:P0-24", "SRC04:P0-31", "SRC04:P0-32"]
        out = []
        for cid in thin:
            fn = {"SRC04:P0-01": cases.p0_01, "SRC04:P0-04": cases.p0_04, "SRC04:P0-24": cases.p0_24,
                  "SRC04:P0-31": cases.p0_31, "SRC04:P0-32": cases.p0_32}[cid]
            result = fn(tc.ctx(cid))
            out.append({"case": cid, "ok": bool(result.get("ok"))})
        ok = all(o["ok"] for o in out)
        return {"ok": ok, "cases": out, "all_ok": ok,
                "report": tc.record("S06-thin-poc0", {"cases": out})}

    def s08(row):
        result = cases.t_neg(tc.ctx("SRC06:T-NEG"))
        return {"ok": bool(result.get("ok")), "red_then_green": bool(result.get("ok")),
                "report": tc.record("S08-repair", result)}

    def s09(row):
        result = cases.t_raw(tc.ctx("SRC06:T-RAW"))
        return {"ok": bool(result.get("ok")), "verifier_rejects_raw_fail": bool(result.get("ok")),
                "report": tc.record("S09-verify", result)}

    def s10(row):
        from .deliver import build_dist, install
        manifest = build_dist(tc.product_root, tc.root / "dist")
        receipt = install(tc.root / "dist", tc.root / "private-install")
        ok = all(r["ok"] for r in receipt["readback"])
        return {"ok": ok, "version": receipt["version"], "dist_digest": manifest["dist_digest"],
                "readback": all(r["ok"] for r in receipt["readback"]),
                "receipt": tc.record("S10-install", receipt)}

    def s11(row):
        result = cases.p0_48(tc.ctx("SRC04:P0-48"))
        return {"ok": bool(result.get("ok")), "resume_ok": bool(result.get("ok")),
                "report": tc.record("S11-resume", result)}

    def s12(row):
        from .deliver import build_dist
        manifest = build_dist(tc.product_root, tc.root / "dist-vn1")
        return {"rebuilt": True, "dist_digest": manifest["dist_digest"],
                "note": "vN+1 candidate built from vN sources (B5 exit checked separately)"}

    return {"S01": s01, "S02": s02, "S03": s03, "S04": s04, "S05": s05, "S06": s06,
            "S08": s08, "S09": s09, "S10": s10, "S11": s11, "S12": s12}
