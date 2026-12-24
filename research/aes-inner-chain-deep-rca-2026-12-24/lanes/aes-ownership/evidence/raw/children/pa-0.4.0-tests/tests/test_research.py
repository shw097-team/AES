import pytest

from pa_ases import research
from pa_ases.util import PaAsesError


def reg(tmp_path):
    r = research.Registry(tmp_path / "r.json")
    r.preregister({"h0": "none", "h1": "edge", "benchmark": "b", "cost_model": "c",
                   "trial_cap": 2, "stopping_rule": "s",
                   "decision_rule": {"threshold": 0.5}, "dataset": "d", "seed": 1})
    return r


def test_preregister_required_fields(tmp_path):
    r = research.Registry(tmp_path / "r.json")
    with pytest.raises(PaAsesError) as exc:
        r.preregister({"h0": "x"})
    assert exc.value.code == "MISSING_MEMBER"


def test_trial_cap_and_holdout_once(tmp_path):
    r = reg(tmp_path)
    r.record_trial({"primary": 0.4})
    r.record_trial({"primary": 0.6})
    with pytest.raises(PaAsesError) as exc:
        r.record_trial({"primary": 0.7})
    assert exc.value.code == "LIMIT_TRIALS"
    with pytest.raises(PaAsesError):
        r.open_holdout()
    h = tmp_path / "h.json"
    h.write_text("{}", encoding="utf-8")
    assert r.seal_holdout(h)["sealed"] is True
    assert r.open_holdout()["opened"] == 1
    with pytest.raises(PaAsesError):
        r.open_holdout()


def test_evaluate_uses_frozen_threshold(tmp_path):
    r = reg(tmp_path)
    base = {"provider": "synthetic", "model": "m1", "fixture_digest": "a" * 64}
    assert r.evaluate({**base, "primary": 0.49})["verdict"] == "FAIL"
    assert r.evaluate({**base, "primary": 0.50})["verdict"] == "PASS"
    assert r.evaluate({"primary": 0.9})["verdict"] == "MISSING"
    assert r.evaluate({**base, "primary": 0.9,
                       "provider_status": "deprecated"})["verdict"] == "MISSING"
    with pytest.raises(PaAsesError):
        r.amend({"reason": ""})
    assert r.amend({"reason": "new hypothesis"})["effective"] == "NEW_REGISTRATION_ONLY"
