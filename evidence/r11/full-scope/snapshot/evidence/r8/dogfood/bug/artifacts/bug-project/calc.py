"""Patched fixture used by the R2-P8 dogfood bug scenario."""


def slugify(text):
    return "-".join(text.lower().split())
