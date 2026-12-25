"""Existing brownfield helper that must keep its legacy behaviour."""


def legacy_total(values):
    """Original public helper; behaviour must not regress."""
    return sum(values)
