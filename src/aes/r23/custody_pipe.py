"""Minimal Windows named-pipe helper for in-memory P0-5 job transfer."""
from __future__ import annotations

import ctypes
import json
import struct
import time
from ctypes import wintypes
from typing import Any

PIPE_ACCESS_DUPLEX = 0x00000003
PIPE_TYPE_BYTE = 0x00000000
PIPE_WAIT = 0x00000000
PIPE_READMODE_BYTE = 0x00000000
GENERIC_READ = 0x80000000
GENERIC_WRITE = 0x40000000
OPEN_EXISTING = 3
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
ERROR_PIPE_CONNECTED = 535


class SECURITY_ATTRIBUTES(ctypes.Structure):
    _fields_ = [
        ("nLength", wintypes.DWORD),
        ("lpSecurityDescriptor", ctypes.c_void_p),
        ("bInheritHandle", wintypes.BOOL),
    ]


class NamedPipeError(RuntimeError):
    pass


def _kernel32():
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateNamedPipeW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
        wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
        wintypes.DWORD, ctypes.POINTER(SECURITY_ATTRIBUTES),
    ]
    k.CreateNamedPipeW.restype = wintypes.HANDLE
    k.ConnectNamedPipe.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
    k.ConnectNamedPipe.restype = wintypes.BOOL
    k.WaitNamedPipeW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD]
    k.WaitNamedPipeW.restype = wintypes.BOOL
    k.CreateFileW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
        ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
    ]
    k.CreateFileW.restype = wintypes.HANDLE
    k.ReadFile.argtypes = [
        wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p,
    ]
    k.ReadFile.restype = wintypes.BOOL
    k.WriteFile.argtypes = [
        wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p,
    ]
    k.WriteFile.restype = wintypes.BOOL
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    k.CloseHandle.restype = wintypes.BOOL
    k.LocalFree.argtypes = [ctypes.c_void_p]
    k.LocalFree.restype = ctypes.c_void_p
    return k


def _sddl_to_sa(sddl: str) -> tuple[SECURITY_ATTRIBUTES, ctypes.c_void_p]:
    adv = ctypes.WinDLL("advapi32", use_last_error=True)
    adv.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD,
        ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(wintypes.ULONG),
    ]
    adv.ConvertStringSecurityDescriptorToSecurityDescriptorW.restype = wintypes.BOOL
    psd = ctypes.c_void_p()
    if not adv.ConvertStringSecurityDescriptorToSecurityDescriptorW(
            sddl, 1, ctypes.byref(psd), None):
        raise ctypes.WinError(ctypes.get_last_error())
    sa = SECURITY_ATTRIBUTES(ctypes.sizeof(SECURITY_ATTRIBUTES), psd, False)
    return sa, psd


class PipeEndpoint:
    def __init__(self, handle: int, kernel: Any):
        self.handle = handle
        self.kernel = kernel

    def close(self) -> None:
        if self.handle and self.handle != INVALID_HANDLE_VALUE:
            self.kernel.CloseHandle(self.handle)
            self.handle = None

    def __enter__(self) -> "PipeEndpoint":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()

    def _write_all(self, data: bytes) -> None:
        off = 0
        while off < len(data):
            n = wintypes.DWORD(0)
            chunk = data[off:off + 65536]
            ok = self.kernel.WriteFile(
                self.handle, chunk, len(chunk), ctypes.byref(n), None)
            if not ok:
                raise ctypes.WinError(ctypes.get_last_error())
            off += int(n.value)

    def _read_exact(self, n: int) -> bytes:
        buf = bytearray()
        while len(buf) < n:
            need = n - len(buf)
            chunk = ctypes.create_string_buffer(min(need, 65536))
            got = wintypes.DWORD(0)
            ok = self.kernel.ReadFile(
                self.handle, chunk, len(chunk), ctypes.byref(got), None)
            if not ok or got.value == 0:
                raise ctypes.WinError(ctypes.get_last_error())
            buf.extend(chunk.raw[:got.value])
        return bytes(buf)

    def send(self, obj: Any) -> None:
        payload = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self._write_all(struct.pack("<I", len(payload)) + payload)

    def recv(self) -> Any:
        raw = self._read_exact(4)
        length = struct.unpack("<I", raw)[0]
        if length <= 0 or length > 128 * 1024 * 1024:
            raise NamedPipeError(f"PIPE_LENGTH_INVALID:{length}")
        return json.loads(self._read_exact(length).decode("utf-8"))


def create_server(name: str, sddl: str) -> PipeEndpoint:
    k = _kernel32()
    sa, psd = _sddl_to_sa(sddl)
    full = "\\\\.\\pipe\\" + name
    h = k.CreateNamedPipeW(
        full, PIPE_ACCESS_DUPLEX,
        PIPE_TYPE_BYTE | PIPE_READMODE_BYTE | PIPE_WAIT,
        1, 65536, 65536, 0, ctypes.byref(sa))
    if h == INVALID_HANDLE_VALUE:
        err = ctypes.get_last_error()
        k.LocalFree(psd)
        raise ctypes.WinError(err)
    connected = k.ConnectNamedPipe(h, None)
    if not connected and ctypes.get_last_error() != ERROR_PIPE_CONNECTED:
        err = ctypes.get_last_error()
        k.CloseHandle(h)
        k.LocalFree(psd)
        raise ctypes.WinError(err)
    k.LocalFree(psd)
    return PipeEndpoint(h, k)


def connect_client(name: str, timeout_ms: int = 30000) -> PipeEndpoint:
    k = _kernel32()
    full = "\\\\.\\pipe\\" + name
    deadline = time.monotonic() + max(0.0, timeout_ms / 1000.0)
    last_err = None
    while time.monotonic() < deadline:
        if k.WaitNamedPipeW(full, 250):
            h = k.CreateFileW(
                full, GENERIC_READ | GENERIC_WRITE, 0, None,
                OPEN_EXISTING, 0, None)
            if h != INVALID_HANDLE_VALUE:
                return PipeEndpoint(h, k)
            last_err = ctypes.get_last_error()
        else:
            last_err = ctypes.get_last_error()
        time.sleep(0.15)
    raise ctypes.WinError(last_err or 2)


def pipe_sddl(*, allowed_sids: list[str], system: bool = True) -> str:
    aces = []
    if system:
        aces.append("(A;;GA;;;SY)")
        aces.append("(A;;GA;;;BA)")
    for sid in allowed_sids:
        aces.append(f"(A;;GRGW;;;{sid})")
    return "D:P" + "".join(aces)


__all__ = [
    "NamedPipeError", "PipeEndpoint", "connect_client",
    "create_server", "pipe_sddl",
]
