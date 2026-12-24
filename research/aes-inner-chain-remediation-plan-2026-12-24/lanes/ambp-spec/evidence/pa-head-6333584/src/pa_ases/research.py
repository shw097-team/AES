"""Pre-registered synthetic research protocol (SRC06:T-Q-SCI).

Freeze H0/H1, benchmark, cost model, trial cap, stopping and decision rules
before any trial; the holdout stays sealed until opened once and never
re-enters selection.
"""

from __future__ import annotations

from pathlib import Path

from .util import PaAsesError, canonical_json, now_iso, read_json, sha256_bytes, write_json

REQUIRED = ("h0", "h1", "benchmark", "cost_model", "trial_cap", "stopping_rule",
            "decision_rule", "dataset", "seed")


class Registry:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.data = read_json(self.path) if self.path.is_file() else {
            "schema_version": 1, "registration": None, "trials": [],
            "holdout": {"sealed": False, "opened": 0, "digest": None},
            "amendments": [],
        }

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        write_json(self.path, self.data)

    @staticmethod
    def _digest(record: dict) -> str:
        return sha256_bytes(canonical_json(record).encode())

    def preregister(self, record: dict) -> dict:
        if self.data["registration"] is not None:
            raise PaAsesError("STATE_DENIED", "已預登記；修改須走 amendment")
        missing = [k for k in REQUIRED if not record.get(k)]
        if missing:
            raise PaAsesError("MISSING_MEMBER", f"預登記缺少 {','.join(missing)}")
        frozen = dict(record)
        frozen["digest"] = self._digest(record)
        frozen["registered_at"] = now_iso()
        self.data["registration"] = frozen
        self._save()
        return frozen

    def record_trial(self, result: dict) -> dict:
        reg = self.data["registration"]
        if reg is None:
            raise PaAsesError("AUTHORITY_REQUIRED", "尚未預登記")
        if self.data["holdout"]["opened"]:
            raise PaAsesError("STATE_DENIED", "holdout 已開啟，不得再挑選策略")
        if len(self.data["trials"]) >= int(reg["trial_cap"]):
            raise PaAsesError("LIMIT_TRIALS", "已達 trial 上限")
        entry = {"index": len(self.data["trials"]) + 1, "result": result,
                 "registration_digest": reg["digest"], "at": now_iso()}
        self.data["trials"].append(entry)
        self._save()
        return entry

    def seal_holdout(self, holdout_path: Path) -> dict:
        data = Path(holdout_path).read_bytes()
        self.data["holdout"] = {"sealed": True, "opened": 0,
                                "digest": sha256_bytes(data), "bytes": len(data)}
        self._save()
        return self.data["holdout"]

    def open_holdout(self) -> dict:
        hold = self.data["holdout"]
        if not hold["sealed"]:
            raise PaAsesError("STATE_DENIED", "holdout 未封存")
        if hold["opened"] >= 1:
            raise PaAsesError("STATE_DENIED", "holdout 只能開啟一次")
        hold["opened"] = 1
        hold["opened_at"] = now_iso()
        self._save()
        return hold

    def evaluate(self, metrics: dict) -> dict:
        reg = self.data["registration"]
        if reg is None:
            raise PaAsesError("AUTHORITY_REQUIRED", "尚未預登記")
        if self._digest({k: v for k, v in reg.items() if k not in ("digest", "registered_at")}) != reg["digest"]:
            raise PaAsesError("TAMPER", "預登記內容已變更")
        rule = reg["decision_rule"]
        missing = []
        if rule.get("threshold") is None:
            missing.append("threshold")
        if not metrics.get("provider"):
            missing.append("provider")
        if not metrics.get("model"):
            missing.append("model")
        if not metrics.get("fixture_digest"):
            missing.append("fixture_digest")
        status = str(metrics.get("provider_status") or "available").lower()
        if status in ("deprecated", "unavailable"):
            missing.append("provider_status:" + status)
        if missing:
            return {"verdict": "MISSING", "missing": missing,
                    "registration_digest": reg["digest"],
                    "trials": len(self.data["trials"]),
                    "note": "證據不足不得 mock PASS"}
        passed = metrics.get("primary") is not None and metrics["primary"] >= rule.get("threshold", 0)
        return {"verdict": "PASS" if passed else "FAIL",
                "threshold": rule.get("threshold"), "metric": metrics.get("primary"),
                "registration_digest": reg["digest"],
                "trials": len(self.data["trials"]),
                "note": "不支持就記 FAIL，不調整門檻"}

    def amend(self, change: dict) -> dict:
        reg = self.data["registration"]
        if reg is None:
            raise PaAsesError("AUTHORITY_REQUIRED", "尚未預登記")
        if not change.get("reason"):
            raise PaAsesError("INVALID_REFERENCE", "amend 需理由")
        entry = {"old_digest": reg["digest"], "reason": change["reason"],
                 "effective": "NEW_REGISTRATION_ONLY", "at": now_iso()}
        self.data["amendments"].append(entry)
        self._save()
        return entry
