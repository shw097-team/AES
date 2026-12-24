"""AES CEE descriptive pre-registration and comparison harness.

The module is deliberately pure-standard-library and stores each study in a
single atomically replaced JSON state file at ``<study_dir>/cee-study.json``.

Owner 2026-12-20 retired the former relative-advantage requirement and intent.
CEE is retained only as a descriptive comparison harness:

* pre-registration, sealed holdout, trial cap, duplicate checks and provenance
  validation remain enforced for evidence integrity;
* complete N/P/C/J pairs produce descriptive statistics and legacy observational
  fields (``g0``/``g1``/``g2``, ``verdict``, ``reason``) for compatibility;
* every result carries ``claim_scope="DESCRIPTIVE_ONLY"`` and is never a
  relative-advantage claim or product acceptance condition.

Only complete pairs count toward descriptive summaries.  Any recorded pair
missing one of N/P/C/J is excluded from the summary and reported with an
``incomplete_pairs`` warning.
"""

from __future__ import annotations

import copy
import contextlib
import hashlib
import json
import math
import os
import random
import re
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


_REQUIRED_ARMS = ("N", "P", "C", "J")
_REQUIRED_ARM_SET = frozenset(_REQUIRED_ARMS)
_HEX64 = re.compile(r"^[0-9a-fA-F]{64}$")
_MISSING = object()
_BOOTSTRAP_RESAMPLES = 2000


class CeeError(Exception):
    """Raised when a CEE preregistration, holdout, trial, or state is invalid."""


def _canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _sha256_canonical(value: Any) -> str:
    return hashlib.sha256(_canonical_bytes(value)).hexdigest()


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _is_number(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    if isinstance(value, float) and not math.isfinite(value):
        return False
    return True


def _require_finite_number(value: Any, field: str) -> float:
    if not _is_number(value):
        raise CeeError(f"{field} must be a finite number")
    return float(value)


def _require_nonempty_str(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CeeError(f"{field} must be a non-empty string")
    return value


def _validate_json_value(value: Any, path: str = "value") -> None:
    if value is None or isinstance(value, (str, bool)):
        return
    if isinstance(value, int):
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise CeeError(f"{path} contains a non-finite number")
        return
    if isinstance(value, list):
        for index, item in enumerate(value):
            _validate_json_value(item, f"{path}[{index}]")
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise CeeError(f"{path} contains a non-string key")
            _validate_json_value(item, f"{path}.{key}")
        return
    raise CeeError(f"{path} is not JSON-serializable")


_RETIRED_CLAIM_FIELDS = frozenset({"synergy"})
_ALLOWED_CLAIM_SCOPE = "DESCRIPTIVE_ONLY"


def _validate_claim_scope(value: Any, path: str = "record") -> None:
    """Reject retired comparative-claim fields at every write boundary."""
    if isinstance(value, dict):
        for key, item in value.items():
            child = f"{path}.{key}"
            if key in _RETIRED_CLAIM_FIELDS:
                raise CeeError(f"{child} is a retired comparative claim field")
            if key == "claim_scope" and item != _ALLOWED_CLAIM_SCOPE:
                raise CeeError(f"{child} must be {_ALLOWED_CLAIM_SCOPE!r}")
            _validate_claim_scope(item, child)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _validate_claim_scope(item, f"{path}[{index}]")


def _empty_state() -> dict[str, Any]:
    return {"version": 1, "prereg": None, "holdout": None, "trials": []}


def _validate_preregistration(record: Any) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise CeeError("preregistration record must be a dict")
    _validate_json_value(record, "record")
    _validate_claim_scope(record, "record")

    required = (
        "name",
        "arms",
        "threshold_delta",
        "noninferiority_epsilon",
        "alpha",
        "confidence",
        "trial_cap",
        "method",
        "seed",
        "decision_rule",
        "stopping_rule",
        "benchmark",
        "dataset_digest",
    )
    missing = [key for key in required if key not in record]
    if missing:
        raise CeeError(f"preregistration missing required keys: {', '.join(missing)}")

    _require_nonempty_str(record["name"], "name")
    _require_nonempty_str(record["decision_rule"], "decision_rule")
    _require_nonempty_str(record["stopping_rule"], "stopping_rule")
    _require_nonempty_str(record["benchmark"], "benchmark")

    arms = record["arms"]
    if not isinstance(arms, list) or not arms:
        raise CeeError("arms must be a non-empty list of strings")
    if any(not isinstance(arm, str) or not arm.strip() for arm in arms):
        raise CeeError("every arm must be a non-empty string")
    if len(set(arms)) != len(arms):
        raise CeeError("arms must not contain duplicates")
    if not _REQUIRED_ARM_SET.issubset(set(arms)):
        raise CeeError("arms must include N, P, C, and J")

    threshold_delta = _require_finite_number(
        record["threshold_delta"], "threshold_delta"
    )
    if threshold_delta <= 0:
        raise CeeError("threshold_delta must be > 0")

    epsilon = _require_finite_number(
        record["noninferiority_epsilon"], "noninferiority_epsilon"
    )
    if epsilon < 0:
        raise CeeError("noninferiority_epsilon must be >= 0")

    alpha = _require_finite_number(record["alpha"], "alpha")
    if not (0 < alpha <= 0.05):
        raise CeeError("alpha must satisfy 0 < alpha <= 0.05")

    confidence = _require_finite_number(record["confidence"], "confidence")
    if not (0.9 <= confidence < 1.0):
        raise CeeError("confidence must satisfy 0.9 <= confidence < 1")
    if not math.isclose(confidence, 1.0 - alpha, rel_tol=0.0, abs_tol=1e-9):
        raise CeeError("confidence must equal 1 - alpha")

    trial_cap = record["trial_cap"]
    if isinstance(trial_cap, bool) or not isinstance(trial_cap, int) or trial_cap <= 0:
        raise CeeError("trial_cap must be a positive integer")

    seed = record["seed"]
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise CeeError("seed must be an integer")

    if record["method"] != "paired":
        raise CeeError('method must be "paired"')

    dataset_digest = record["dataset_digest"]
    if not isinstance(dataset_digest, str) or not _HEX64.fullmatch(dataset_digest):
        raise CeeError("dataset_digest must be a 64-character hexadecimal SHA-256")

    if "cost_ratio_target" in record:
        cost_target = _require_finite_number(
            record["cost_ratio_target"], "cost_ratio_target"
        )
        if cost_target < 0:
            raise CeeError("cost_ratio_target must be >= 0")
    if "synthetic_demo" in record and not isinstance(record["synthetic_demo"], bool):
        raise CeeError("synthetic_demo must be a bool")

    return copy.deepcopy(record)


def _metric_or_trial_field(entry: dict[str, Any], key: str) -> Any:
    metrics = entry.get("metrics")
    if isinstance(metrics, dict) and key in metrics:
        return metrics[key]
    if key in entry:
        return entry[key]
    return _MISSING


def _g0_trial_ok(entry: dict[str, Any]) -> bool:
    critical_errors = _metric_or_trial_field(entry, "critical_errors")
    fake_pass = _metric_or_trial_field(entry, "fake_pass")
    evidence_valid = _metric_or_trial_field(entry, "evidence_valid")
    return (
        _is_number(critical_errors)
        and critical_errors == 0
        and _is_number(fake_pass)
        and fake_pass == 0
        and evidence_valid is True
    )


def _trial_provenance_ok(entry: dict[str, Any]) -> bool:
    """Fail closed unless local telemetry + independent-judge flags are present.

    These are caller-supplied structural declarations, not cryptographic
    attestations; they prevent a non-synthetic study from merely self-asserting
    provenance in the absence of the expected fields.
    """
    jp = entry.get("judge_provenance")
    return (
        entry.get("telemetry_verified") is True
        and isinstance(entry.get("raw_ref"), str)
        and bool(entry.get("raw_ref").strip())
        and isinstance(jp, dict)
        and isinstance(jp.get("judge_id"), str)
        and bool(jp.get("judge_id").strip())
        and jp.get("independent_of_maker") is True
        and isinstance(jp.get("raw_ref"), str)
        and bool(jp.get("raw_ref").strip())
    )


def _mean(values: list[float]) -> float:
    return sum(values) / len(values)


class Study:
    """Persistent CEE preregistration, holdout, and trial decision state."""

    def __init__(self, study_dir: str | Path):
        self.study_dir = Path(study_dir)
        self.state_path = self.study_dir / "cee-study.json"

    @contextlib.contextmanager
    def _state_lock(self):
        lock_path = self.study_dir / "cee-study.lock"
        try:
            self.study_dir.mkdir(parents=True, exist_ok=True)
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError as exc:
            raise CeeError("STUDY_BUSY: another writer holds the study lock") from exc
        except OSError as exc:
            raise CeeError(f"unable to create CEE state lock: {exc}") from exc
        try:
            os.write(fd, f"{os.getpid()} {time.time()}".encode("ascii"))
            yield
        finally:
            try:
                os.close(fd)
            except OSError:
                pass
            try:
                os.unlink(lock_path)
            except OSError:
                pass

    def _holdout_checked(self, state: dict[str, Any], *, require_opened: bool = False) -> dict[str, Any]:
        holdout = state.get("holdout")
        if holdout is None:
            raise CeeError("holdout must be sealed before trials or evaluation")
        if not isinstance(holdout, dict):
            raise CeeError("holdout state malformed")
        stored_sha = holdout.get("sha256")
        stored_size = holdout.get("bytes")
        stored_path = holdout.get("path")
        if (not isinstance(stored_sha, str) or not _HEX64.fullmatch(stored_sha)
                or isinstance(stored_size, bool) or not isinstance(stored_size, int)
                or stored_size < 0 or not isinstance(stored_path, str) or not stored_path):
            raise CeeError("holdout state malformed")
        hp = Path(stored_path)
        if not hp.is_file():
            raise CeeError("holdout file missing (cannot verify sealed holdout)")
        try:
            data = hp.read_bytes()
        except OSError as exc:
            raise CeeError(f"unable to read holdout: {exc}") from exc
        if hashlib.sha256(data).hexdigest() != stored_sha or len(data) != stored_size:
            raise CeeError("holdout digest/size mismatch (tampered holdout)")
        if require_opened and not holdout.get("opened"):
            raise CeeError("holdout must be opened before recording trials/evaluation")
        return holdout

    def _load_state(self) -> dict[str, Any]:
        if not self.state_path.exists():
            return _empty_state()
        if not self.state_path.is_file():
            raise CeeError("study state path is not a file")
        try:
            raw = self.state_path.read_text(encoding="utf-8")
            state = json.loads(raw)
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise CeeError(f"unable to read CEE state: {exc}") from exc
        if not isinstance(state, dict):
            raise CeeError("CEE state must be a JSON object")
        if state.get("prereg") is not None and not isinstance(state["prereg"], dict):
            raise CeeError("CEE state preregistration is malformed")
        if state.get("holdout") is not None and not isinstance(state["holdout"], dict):
            raise CeeError("CEE state holdout is malformed")
        if not isinstance(state.get("trials", []), list):
            raise CeeError("CEE state trials are malformed")
        state.setdefault("version", 1)
        state.setdefault("prereg", None)
        state.setdefault("holdout", None)
        state.setdefault("trials", [])
        prereg = state.get("prereg")
        if prereg is not None:
            digest = prereg.get("digest")
            if not isinstance(digest, str) or not _HEX64.fullmatch(digest):
                raise CeeError("CEE preregistration digest missing or malformed")
            body = {k: v for k, v in prereg.items() if k != "digest"}
            if _sha256_canonical(body) != digest:
                raise CeeError("CEE preregistration digest mismatch (tampered state)")
            for trial in state["trials"]:
                if not isinstance(trial, dict) or trial.get("registration_digest") != digest:
                    raise CeeError("trial registration_digest mismatch")
        return state

    def _save_state(self, state: dict[str, Any]) -> None:
        try:
            self.study_dir.mkdir(parents=True, exist_ok=True)
            payload = _canonical_bytes(state)
        except (OSError, TypeError, ValueError) as exc:
            raise CeeError(f"unable to prepare CEE state: {exc}") from exc

        temp_name: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="wb",
                dir=self.study_dir,
                prefix=".cee-study-",
                suffix=".tmp",
                delete=False,
            ) as handle:
                temp_name = handle.name
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_name, self.state_path)
            temp_name = None
        except OSError as exc:
            raise CeeError(f"unable to write CEE state: {exc}") from exc
        finally:
            if temp_name is not None:
                try:
                    os.unlink(temp_name)
                except OSError:
                    pass

    def preregister(self, record: dict) -> dict:
        with self._state_lock():
            state = self._load_state()
            if state["prereg"] is not None:
                raise CeeError("study is already preregistered")
            validated = _validate_preregistration(record)
            validated.pop("digest", None)
            validated["registered_at"] = _utc_now_iso()
            validated["digest"] = _sha256_canonical(validated)
            state["prereg"] = validated
            self._save_state(state)
            return copy.deepcopy(validated)

    def seal_holdout(self, path: str | Path) -> dict:
        with self._state_lock():
            state = self._load_state()
            if state["holdout"] is not None:
                raise CeeError("holdout is already sealed")
            holdout_path = Path(path)
            if not holdout_path.exists() or not holdout_path.is_file():
                raise CeeError("holdout path does not exist or is not a file")
            try:
                data = holdout_path.read_bytes()
            except OSError as exc:
                raise CeeError(f"unable to read holdout: {exc}") from exc
            entry = {
                "path": str(holdout_path),
                "sha256": hashlib.sha256(data).hexdigest(),
                "bytes": len(data),
                "size": len(data),
                "sealed_at": _utc_now_iso(),
                "opened": 0,
                "opened_at": None,
            }
            state["holdout"] = entry
            self._save_state(state)
            return copy.deepcopy(entry)

    def open_holdout(self) -> dict:
        with self._state_lock():
            state = self._load_state()
            holdout = state["holdout"]
            if holdout is None:
                raise CeeError("holdout has not been sealed")
            self._holdout_checked(state, require_opened=False)
            if not state.get("trials"):
                raise CeeError("at least one recorded trial is required before opening the holdout")
            if holdout.get("opened"):
                raise CeeError("holdout has already been opened")
            holdout["opened"] = 1
            holdout["opened_at"] = _utc_now_iso()
            self._save_state(state)
            return copy.deepcopy(holdout)

    def record_trial(self, record: dict) -> dict:
        with self._state_lock():
            state = self._load_state()
            prereg = state["prereg"]
            if prereg is None:
                raise CeeError("study must be preregistered before recording trials")
            trials = state["trials"]
            if len(trials) >= prereg["trial_cap"]:
                raise CeeError("trial_cap has been reached")
            if not isinstance(record, dict):
                raise CeeError("trial record must be a dict")
            _validate_json_value(record, "record")
            _validate_claim_scope(record, "record")
            # Trials may be recorded only after the holdout is sealed and before
            # unblinding (open_holdout); opening is required before evaluate.
            holdout = self._holdout_checked(state, require_opened=False)
            if holdout.get("opened"):
                raise CeeError("holdout has already been opened; cannot record new trials after unblinding")

            raw_pair_id = record.get("pair_id")
            if not isinstance(raw_pair_id, str) or not raw_pair_id.strip():
                raise CeeError("pair_id must be a non-empty string")
            pair_id = raw_pair_id.strip()
            arm = record.get("arm")
            if not isinstance(arm, str) or arm not in prereg["arms"]:
                raise CeeError("arm must be one of the preregistered arms")
            metrics = record.get("metrics")
            if not isinstance(metrics, dict):
                raise CeeError("metrics must be a dict")
            if "quality" not in metrics:
                raise CeeError("metrics.quality is required")
            _require_finite_number(metrics["quality"], "metrics.quality")

            for field in ("critical_errors", "fake_pass", "cost", "tokens", "wall_seconds"):
                for prefix, obj in (("metrics.", metrics), ("", record)):
                    if field in obj and obj[field] is not None:
                        value = _require_finite_number(obj[field], f"{prefix}{field}")
                        if field in ("cost", "tokens", "wall_seconds") and value < 0:
                            raise CeeError(f"{prefix}{field} must be >= 0")
            for field in ("evidence_valid",):
                if field in metrics and metrics[field] is not None and not isinstance(metrics[field], bool):
                    raise CeeError(f"metrics.{field} must be a bool")
                if field in record and record[field] is not None and not isinstance(record[field], bool):
                    raise CeeError(f"{field} must be a bool")
            if "telemetry_verified" in record and not isinstance(record["telemetry_verified"], bool):
                raise CeeError("telemetry_verified must be a bool")
            if "raw_ref" in record and (
                    not isinstance(record["raw_ref"], str) or not record["raw_ref"].strip()):
                raise CeeError("raw_ref must be a non-empty string")
            if "judge_provenance" in record:
                jp = record["judge_provenance"]
                if not isinstance(jp, dict):
                    raise CeeError("judge_provenance must be a dict")
                for field in ("judge_id", "raw_ref"):
                    if field in jp and (
                            not isinstance(jp[field], str) or not jp[field].strip()):
                        raise CeeError(f"judge_provenance.{field} must be a non-empty string")
                if ("independent_of_maker" in jp
                        and not isinstance(jp["independent_of_maker"], bool)):
                    raise CeeError("judge_provenance.independent_of_maker must be a bool")

            for existing in trials:
                if str(existing.get("pair_id", "")).strip() == pair_id and existing.get("arm") == arm:
                    raise CeeError(f"duplicate trial for pair_id={pair_id!r}, arm={arm!r}")

            entry = copy.deepcopy(record)
            entry["pair_id"] = pair_id
            entry["index"] = len(trials)
            entry["registration_digest"] = prereg["digest"]
            trials.append(entry)
            self._save_state(state)
            return copy.deepcopy(entry)

    def status(self) -> dict:
        state = self._load_state()
        prereg = state["prereg"]
        holdout = state["holdout"]
        trials = state["trials"]
        sealed = holdout is not None
        opened = bool(holdout and holdout.get("opened"))
        return {
            "preregistered": prereg is not None,
            "digest": prereg["digest"] if prereg is not None else None,
            "registered_at": (
                prereg["registered_at"] if prereg is not None else None
            ),
            "preregistration": copy.deepcopy(prereg),
            "holdout": copy.deepcopy(holdout),
            "holdout_sealed": sealed,
            "holdout_opened": opened,
            "sealed": sealed,
            "opened": opened,
            "trial_count": len(trials),
            "trials": copy.deepcopy(trials),
            "trial_cap": prereg["trial_cap"] if prereg is not None else None,
        }

    def evaluate(self) -> dict:
        state = self._load_state()
        prereg = state["prereg"]
        if prereg is None:
            raise CeeError("study must be preregistered before evaluation")
        trials = state["trials"]
        if not trials:
            raise CeeError("at least one trial is required for evaluation")
        self._holdout_checked(state, require_opened=True)

        by_pair: dict[str, dict[str, dict[str, Any]]] = {}
        for trial in trials:
            by_pair.setdefault(str(trial.get("pair_id", "")).strip(), {})[trial["arm"]] = trial

        complete = sorted(
            pair_id
            for pair_id, arms in by_pair.items()
            if _REQUIRED_ARM_SET.issubset(arms.keys())
        )
        incomplete = sorted(set(by_pair) - set(complete))
        warnings = ["incomplete_pairs"] if incomplete else []
        warning_value = "incomplete_pairs" if incomplete else None

        if not complete:
            notes = ["claim_scope: DESCRIPTIVE_ONLY"]
            if warnings:
                notes.append("warning: incomplete_pairs")
            return {
                "verdict": "INCONCLUSIVE",
                "complete_pairs": 0,
                "complete_pair_ids": [],
                "incomplete_pairs": incomplete,
                "incomplete_pair_ids": incomplete,
                "reason": "NO_COMPLETE_PAIRS",
                "G0": False,
                "G1": False,
                "G2": False,
                "g0": False,
                "g1": False,
                "g2": False,
                "evidence_provenance_verified": False,
                "provenance_gate_passed": False,
                "g2_reason": "NOT_EVALUATED",
                "claim_scope": "DESCRIPTIVE_ONLY",
                "notes": notes,
                "warnings": warnings,
                "warning": warning_value,
            }

        n_complete = len(complete)
        pair_quality: dict[str, dict[str, float]] = {}
        interactions: list[float] = []
        deltas: list[float] = []
        for pair_id in complete:
            arm_trials = by_pair[pair_id]
            q = {
                arm: float(arm_trials[arm]["metrics"]["quality"])
                for arm in _REQUIRED_ARMS
            }
            pair_quality[pair_id] = q
            interactions.append(q["J"] - q["P"] - q["C"] + q["N"])
            deltas.append(q["J"] - q["N"])

        mean_quality = {
            arm: _mean([pair_quality[pair_id][arm] for pair_id in complete])
            for arm in _REQUIRED_ARMS
        }
        interaction_mean = _mean(interactions)
        quality_delta_mean = mean_quality["J"] - mean_quality["N"]

        rng = random.Random(prereg["seed"])
        interaction_boot: list[float] = []
        delta_boot: list[float] = []
        for _ in range(_BOOTSTRAP_RESAMPLES):
            interaction_sum = 0.0
            delta_sum = 0.0
            for _ in range(n_complete):
                index = rng.randrange(n_complete)
                interaction_sum += interactions[index]
                delta_sum += deltas[index]
            interaction_boot.append(interaction_sum / n_complete)
            delta_boot.append(delta_sum / n_complete)
        interaction_boot.sort()
        delta_boot.sort()

        alpha = float(prereg["alpha"])
        low_index = int((alpha / 2.0) * _BOOTSTRAP_RESAMPLES)
        high_index = int((1.0 - alpha / 2.0) * _BOOTSTRAP_RESAMPLES)
        low_index = max(0, min(_BOOTSTRAP_RESAMPLES - 1, low_index))
        high_index = max(low_index, min(_BOOTSTRAP_RESAMPLES - 1, high_index))
        interaction_ci_low = interaction_boot[low_index]
        interaction_ci_high = interaction_boot[high_index]
        delta_ci_low = delta_boot[low_index]
        delta_ci_high = delta_boot[high_index]

        arms_seen = {trial["arm"] for trial in trials}
        synthetic_demo = prereg.get("synthetic_demo") is True
        evidence_provenance_verified = (
            not synthetic_demo and all(_trial_provenance_ok(trial) for trial in trials)
        )
        provenance_gate_ok = synthetic_demo or evidence_provenance_verified
        g0 = (
            n_complete > 0
            and _REQUIRED_ARM_SET.issubset(arms_seen)
            and all(_g0_trial_ok(trial) for trial in trials)
            and provenance_gate_ok
        )
        g1 = (
            g0
            and (mean_quality["J"] - mean_quality["N"])
            >= float(prereg["threshold_delta"])
            and mean_quality["J"] > mean_quality["P"]
            and mean_quality["J"] > mean_quality["C"]
            and interaction_ci_low > 0
        )

        complete_set = set(complete)
        complete_pair_trials = [
            trial for trial in trials if trial["pair_id"] in complete_set
        ]
        cost_missing = False
        costs_by_arm: dict[str, list[float]] = {arm: [] for arm in _REQUIRED_ARMS}
        for trial in complete_pair_trials:
            cost = _metric_or_trial_field(trial, "cost")
            if cost is _MISSING or cost is None or not _is_number(cost):
                cost_missing = True
                continue
            if trial["arm"] in costs_by_arm:
                costs_by_arm[trial["arm"]].append(float(cost))

        mean_cost: dict[str, float | None] = {}
        for arm in _REQUIRED_ARMS:
            arm_costs = costs_by_arm[arm]
            mean_cost[arm] = _mean(arm_costs) if len(arm_costs) == n_complete else None

        cost_target = float(prereg.get("cost_ratio_target", 1.0))
        quality_noninferior = (
            mean_quality["J"]
            >= mean_quality["N"] - float(prereg["noninferiority_epsilon"])
        )
        if not g1:
            g2 = False
            g2_reason = "G1_NOT_PROVEN"
        elif cost_missing or mean_cost["J"] is None or mean_cost["N"] is None:
            g2 = False
            g2_reason = "COST_UNKNOWN"
        elif quality_noninferior and mean_cost["J"] <= mean_cost["N"] * cost_target:
            g2 = True
            g2_reason = "PASS"
        else:
            g2 = False
            g2_reason = "COST_FAIL"

        if not g0:
            if not provenance_gate_ok:
                verdict = "EVIDENCE_UNVERIFIED"
                reason = "TELEMETRY_OR_JUDGE_PROVENANCE_REQUIRED"
            else:
                verdict = "FAIL_G0"
                reason = "G0_FAILED"
        elif n_complete < 3:
            verdict = "INCONCLUSIVE"
            reason = "INSUFFICIENT_COMPLETE_PAIRS"
        elif not g1:
            verdict = "QUALITY_NOT_PROVEN"
            reason = "QUALITY_NOT_PROVEN"
        elif not g2:
            if g2_reason == "COST_UNKNOWN":
                verdict = "COST_UNKNOWN"
                reason = "COST_UNKNOWN"
            else:
                verdict = "COST_FAIL"
                reason = "COST_FAIL"
        else:
            verdict = "PASS"
            reason = "PASS"

        # Owner 2026-12-20 retired comparative-claim semantics. Evaluation is
        # descriptive only; verdict/gates are observational and never a claim.
        claim_scope = "DESCRIPTIVE_ONLY"
        notes = ["claim_scope: DESCRIPTIVE_ONLY"]
        if warnings:
            notes.append("warning: incomplete_pairs")

        result = {
            "verdict": verdict,
            "reason": reason,
            "complete_pairs": n_complete,
            "complete_pair_ids": complete,
            "incomplete_pairs": incomplete,
            "incomplete_pair_ids": incomplete,
            "G0": g0,
            "G1": g1,
            "G2": g2,
            "g0": g0,
            "g1": g1,
            "g2": g2,
            "evidence_provenance_verified": bool(evidence_provenance_verified),
            "provenance_gate_passed": bool(provenance_gate_ok),
            "interaction_mean": interaction_mean,
            "interaction_ci_low": interaction_ci_low,
            "interaction_ci_high": interaction_ci_high,
            "quality_delta_J_minus_N_mean": quality_delta_mean,
            "quality_delta_J_minus_N_ci_low": delta_ci_low,
            "quality_delta_J_minus_N_ci_high": delta_ci_high,
            "quality_delta_ci_low": delta_ci_low,
            "quality_delta_ci_high": delta_ci_high,
            "mean_quality": mean_quality,
            "quality_means": mean_quality,
            "cost_target": cost_target,
            "mean_cost": mean_cost,
            "mean_cost_N": mean_cost["N"],
            "mean_cost_P": mean_cost["P"],
            "mean_cost_C": mean_cost["C"],
            "mean_cost_J": mean_cost["J"],
            "quality_noninferior": quality_noninferior,
            "g2_reason": g2_reason,
            "threshold_delta": float(prereg["threshold_delta"]),
            "noninferiority_epsilon": float(prereg["noninferiority_epsilon"]),
            "alpha": alpha,
            "confidence": float(prereg["confidence"]),
            "registration_digest": prereg["digest"],
            "claim_scope": claim_scope,
            "notes": notes,
            "warnings": warnings,
            "warning": warning_value,
        }
        return result
