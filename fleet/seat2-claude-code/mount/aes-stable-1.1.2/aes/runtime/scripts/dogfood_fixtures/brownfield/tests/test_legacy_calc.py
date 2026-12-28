from src.legacy_calc import legacy_total


def test_legacy_total_baseline():
    assert legacy_total([1, 2, 3]) == 6
    assert legacy_total([]) == 0
