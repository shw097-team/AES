"""Fail-closed guard for destructive filesystem operations.

Origin: the R25 near-miss where a PowerShell ``$HOME`` collision pointed
``Remove-Item`` at ``C:\\Users\\user``.  Every delete or move must name an
explicit allow-root; the target must be strictly inside it and must not be a
protected profile/system path.  Dry-run is the default: ``--apply`` is needed
to act.
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path


class GuardError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


def _resolve(path) -> Path:
    return Path(os.path.abspath(os.path.expanduser(os.fspath(path)))).resolve()


def protected_paths() -> set[Path]:
    home = Path.home().resolve()
    system_root = _resolve(os.environ.get("SystemRoot", r"C:\Windows"))
    items = {home, system_root, home.parent}
    for name in ("Documents", "Desktop", "Downloads", ".codex", ".ssh", ".aws"):
        items.add(home / name)
    return {p.resolve() for p in items if p.exists()}


def check(path, root) -> Path:
    """Return the resolved target or raise ``GuardError``."""
    target = _resolve(path)
    base = _resolve(root)
    if not base.exists():
        raise GuardError("ROOT_MISSING", f"允許根不存在：{base}")
    if target == base:
        raise GuardError("TARGET_IS_ROOT", "不得對允許根本身執行破壞性操作")
    if len(target.parts) <= 1:
        raise GuardError("TARGET_IS_DRIVE", "不得操作磁碟根")
    if base not in target.parents:
        raise GuardError("OUTSIDE_ROOT", f"{target} 不在允許根 {base} 內")
    for item in protected_paths():
        if target == item:
            raise GuardError("PROTECTED_PATH", f"{target} 是受保護路徑")
        if target in item.parents:
            raise GuardError("PROTECTED_ANCESTOR", f"{target} 是受保護路徑的上層")
    return target


def safe_rmtree(path, root, *, apply: bool = False) -> str:
    target = check(path, root)
    if not target.exists():
        return f"ABSENT {target}"
    if not apply:
        return f"WOULD_DELETE {target}"
    if target.is_dir():
        shutil.rmtree(target)
    else:
        target.unlink()
    return f"DELETED {target}"


def safe_move(src, dst, root, *, apply: bool = False) -> str:
    source = check(src, root)
    destination = check(dst, root)
    if not source.exists():
        raise GuardError("SOURCE_MISSING", f"來源不存在：{source}")
    if destination.exists():
        raise GuardError("DEST_EXISTS", f"目的已存在：{destination}")
    if not apply:
        return f"WOULD_MOVE {source} -> {destination}"
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(source), str(destination))
    return f"MOVED {source} -> {destination}"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="fail-closed delete/move guard")
    sub = parser.add_subparsers(dest="action", required=True)
    rm = sub.add_parser("rmtree")
    rm.add_argument("path")
    rm.add_argument("--root", required=True)
    rm.add_argument("--apply", action="store_true")
    mv = sub.add_parser("move")
    mv.add_argument("src")
    mv.add_argument("dst")
    mv.add_argument("--root", required=True)
    mv.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.action == "rmtree":
            print(safe_rmtree(args.path, args.root, apply=args.apply))
        else:
            print(safe_move(args.src, args.dst, args.root, apply=args.apply))
    except GuardError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
