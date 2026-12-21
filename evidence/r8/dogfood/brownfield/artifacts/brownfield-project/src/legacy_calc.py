"""Existing brownfield helper that must keep its legacy behaviour."""


def legacy_total(values):
    """Original public helper; behaviour must not regress."""
    return sum(values)


def fee_total(values, fee):
    """New brownfield helper; legacy_total remains unchanged."""
    return legacy_total(values) + fee
