"""CKRS CLI dispatcher with honest extension discovery."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from . import builtin
from .core import CliError, resolve_product_root
from .extension_api import ExtensionRegistry


def _configure_utf8_stdio() -> None:
    """Keep the JSON protocol parseable on non-UTF-8 Windows consoles."""
    for name in ("stdout", "stderr"):
        stream = getattr(sys, name, None)
        reconfigure = getattr(stream, "reconfigure", None)
        if not callable(reconfigure):
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass


def _emit(obj) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def main(argv: list[str] | None = None) -> int:
    _configure_utf8_stdio()
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    argv_clean = [a for a in raw_argv if a != "--json"]
    plugin_root = Path(__file__).resolve().parents[2]
    product_root = resolve_product_root()
    registry = ExtensionRegistry(plugin_root, product_root)
    context = {
        "plugin_root": plugin_root,
        "product_root": product_root,
        "registry": registry,
    }
    try:
        builtin.register(
            type("API", (), {
                "command": lambda self, name, handler, help_="", aliases=():
                    registry.add(name, handler, help_, aliases)
            })(),
            context,
        )
        registry.load_extensions()
        if not argv_clean or argv_clean[0] in ("-h", "--help", "help"):
            _emit({
                "ok": True,
                "name": "ckrs",
                "usage": "python plugin-dist/ckrs/scripts/ckrs.py <command> [options]",
                "commands": registry.describe()["commands"],
                "load_errors": registry.load_errors,
            })
            return 0
        command = registry.resolve(argv_clean[0])
        handler = registry.handlers.get(command)
        if handler is None:
            raise CliError(
                "UNKNOWN_COMMAND",
                f"未知或尚未註冊的能力：{argv_clean[0]}；先執行 plugins 查看",
                2)
        from .orchestration import (
            GENERIC_GATED_COMMANDS, dispatch_gate, prepare_generic_dispatch,
        )
        handler_args = argv_clean[1:]
        decor: dict = {}
        if command in GENERIC_GATED_COMMANDS:
            handler_args, decor = prepare_generic_dispatch(
                command, handler_args)
        else:
            dispatch_gate(command, handler_args)
        result = handler(handler_args, context)
        code = 0
        if isinstance(result, tuple) and len(result) == 2:
            result, code = result
        if isinstance(result, dict) and decor:
            result.update(decor)
        _emit(result)
        return int(code)
    except CliError as exc:
        payload = {
            "ok": False,
            "error": {"code": exc.code, "message": exc.message},
        }
        payload.update(exc.payload)
        _emit(payload)
        return int(exc.exit_code)
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else 2
        return code
    except Exception as exc:  # noqa: BLE001
        _emit({
            "ok": False,
            "error": {
                "code": "INTERNAL_ERROR",
                "message": f"{type(exc).__name__}: {exc}",
            },
        })
        return 2
