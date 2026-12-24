"""AES v1 adapter — implementation lives in the AES-CKRS plugin runtime owner runtime.

Control-plane callers keep a stable import path, while the canonical domain
implementation is owned by the inner-chain plugin.  This file contains no
copy of that implementation.
"""
from __future__ import annotations

from .child_runtime import load_ckrs_module as _load_owner_module

_impl = _load_owner_module("knowledge_v1")
for _name in dir(_impl):
    if not _name.startswith("_"):
        globals()[_name] = getattr(_impl, _name)
