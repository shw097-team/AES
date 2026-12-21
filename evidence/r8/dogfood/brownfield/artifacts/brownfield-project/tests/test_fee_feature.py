from src.legacy_calc import legacy_total, fee_total


def test_legacy_total_still_preserved():
    assert legacy_total([4, 5]) == 9


def test_fee_total_new_feature():
    assert fee_total([4, 5], 2) == 11
