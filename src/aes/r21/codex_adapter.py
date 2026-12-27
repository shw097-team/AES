"""Non-core host adapter implementation for the native Codex host.

This is the only r21 module allowed to carry host-specific naming.  It keeps
the existing host behaviour (file-scoped reads/writes + plan export) and never
creates governance authority or a runtime.  Receipts name adapter/version, not
the host executable path.
"""

from __future__ import annotations

from .host_adapters import FakeSecondHostAdapter, HostAdapter


class CodexHostAdapter(HostAdapter):
    """Adapter for the native Codex host implementing the neutral contract."""

    adapter_name = "codex-native-adapter"
    adapter_version = "1.0.0"

    def __init__(self, root, *, capabilities: dict | None = None):
        self._impl = FakeSecondHostAdapter(root, capabilities=capabilities)
        self._impl.adapter_name = self.adapter_name
        self._impl.adapter_version = self.adapter_version

    def capabilities(self) -> dict:
        return self._impl.capabilities()

    def read(self, ref: str) -> bytes:
        return self._impl.read(ref)

    def write(self, ref: str, data: bytes) -> dict:
        return self._impl.write(ref, data)

    def run(self, argv: list[str], *, read_only: bool = True, timeout_s: float = 10.0) -> dict:
        return self._impl.run(argv, read_only=read_only, timeout_s=timeout_s)

    def spawn(self, spec: dict) -> dict:
        return self._impl.spawn(spec)

    def plan_export(self, plan: dict) -> dict:
        return self._impl.plan_export(plan)
