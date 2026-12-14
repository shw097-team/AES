"""Auto-discovery seam for capability modules added under DAG write scopes."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


EXTENSION_SUBDIRS = (
    "skills/knowledge-search",
    "skills/knowledge-search/references/parsing",
    "skills/knowledge-search/references/connectors",
    "skills/knowledge-search/references/shared",
    "skills/research",
    "skills/research/references/orchestration",
    "skills/research/references/specialists",
    "skills/research/references/evidence",
    "skills/research/references/knowledge",
    "skills/technical-investigation",
    "skills/technical-investigation/references",
    "skills/technical-investigation/references/shared",
)


class ExtensionAPI:
    def __init__(self, registry: "ExtensionRegistry"):
        self.registry = registry
        self.plugin_root = registry.plugin_root
        self.product_root = registry.product_root

    def command(self, name: str, handler, help_: str = "", aliases=()):
        self.registry.add(name, handler, help_, aliases, source="extension")


class ExtensionRegistry:
    def __init__(self, plugin_root: Path, product_root: Path):
        self.plugin_root = Path(plugin_root).resolve()
        self.product_root = Path(product_root).resolve()
        self.handlers: dict = {}
        self.helpers: dict[str, str] = {}
        self.aliases: dict[str, str] = {}
        self.extensions: list[dict] = []
        self.load_errors: list[dict] = []

    def add(self, name: str, handler, help_: str = "", aliases=(),
            source: str = "builtin") -> None:
        if name in self.handlers:
            raise ValueError(f"duplicate command: {name}")
        self.handlers[name] = handler
        self.helpers[name] = help_
        for alias in aliases:
            if alias in self.handlers or alias in self.aliases:
                raise ValueError(f"duplicate alias: {alias}")
            self.aliases[alias] = name

    def resolve(self, name: str) -> str:
        return self.aliases.get(name, name)

    def describe(self) -> dict:
        return {
            "commands": [
                {"name": name, "help": self.helpers.get(name, "")}
                for name in sorted(self.handlers)
            ],
            "extensions": list(self.extensions),
            "load_errors": list(self.load_errors),
        }

    def load_extensions(self) -> None:
        candidates: list[tuple[str, Path]] = []
        for rel in EXTENSION_SUBDIRS:
            candidates.append((rel, self.plugin_root / rel / "ckrs_module.py"))
        candidates.append(("scripts", self.product_root / "scripts" / "ckrs_module.py"))
        for label, path in candidates:
            if not path.is_file():
                continue
            module_name = "ckrs_ext_" + "_".join(
                part if part.isalnum() else "_" for part in label.split("/"))
            try:
                spec = importlib.util.spec_from_file_location(module_name, path)
                if spec is None or spec.loader is None:
                    raise RuntimeError("cannot create module spec")
                module = importlib.util.module_from_spec(spec)
                sys.modules[module_name] = module
                spec.loader.exec_module(module)
                register = getattr(module, "register", None)
                if not callable(register):
                    raise RuntimeError("missing register(api)")
                before = set(self.handlers)
                register(ExtensionAPI(self))
                added = sorted(set(self.handlers) - before)
                self.extensions.append({
                    "name": label, "path": str(path), "loaded": True,
                    "commands": added,
                })
            except Exception as exc:  # noqa: BLE001
                self.load_errors.append({
                    "name": label, "path": str(path),
                    "error": f"{type(exc).__name__}: {exc}",
                })
