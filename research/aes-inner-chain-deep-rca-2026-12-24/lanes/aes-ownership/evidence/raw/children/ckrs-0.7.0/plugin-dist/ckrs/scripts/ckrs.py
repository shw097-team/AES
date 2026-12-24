#!/usr/bin/env python3
"""CKRS private plugin CLI entrypoint."""
from __future__ import annotations

import sys
from pathlib import Path

# Background-only operation: never create a visible console window for any
# child process (QMD, parser helpers, Python workers, tests). 
import os as _os
if _os.name == "nt":
    import subprocess as _sp
    _orig_popen_init = _sp.Popen.__init__
    def _hidden_popen_init(self, *args, **kwargs):
        kwargs["creationflags"] = int(kwargs.get("creationflags", 0) or 0) | getattr(
            _sp, "CREATE_NO_WINDOW", 0x08000000)
        si = kwargs.get("startupinfo") or _sp.STARTUPINFO()
        si.dwFlags |= getattr(_sp, "STARTF_USESHOWWINDOW", 0x00000001)
        si.wShowWindow = 0
        kwargs["startupinfo"] = si
        return _orig_popen_init(self, *args, **kwargs)
    _sp.Popen.__init__ = _hidden_popen_init

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from ckrs_runtime.cli import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
