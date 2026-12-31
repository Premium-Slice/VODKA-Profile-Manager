"""Lightweight Windows process inspection and clean external launches."""
import ctypes
from ctypes import wintypes
import ntpath
import os
from pathlib import Path
import subprocess
import sys
import threading

IDLE_POLL_MS = 2000
GAME_POLL_MS = 10000
RESULT_POLL_MS = 100
EXIT_CONFIRM_MS = 2000
LAUNCH_GRACE_SECONDS = 15
_launch_lock = threading.Lock()

class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", wintypes.LONG),
        ("dwFlags", wintypes.DWORD), ("szExeFile", wintypes.WCHAR * 260),
    ]

def process_names():
    """One kernel snapshot, no subprocesses. Enumeration failures must fail closed."""
    if os.name != "nt":
        return set()
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    snapshot = k.CreateToolhelp32Snapshot
    snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    snapshot.restype = wintypes.HANDLE
    first, next_ = k.Process32FirstW, k.Process32NextW
    for f in (first, next_):
        f.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        f.restype = wintypes.BOOL
    close = k.CloseHandle
    close.argtypes = [wintypes.HANDLE]
    close.restype = wintypes.BOOL
    handle = snapshot(0x00000002, 0)  # TH32CS_SNAPPROCESS
    if not handle or handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(entry)
        if not first(handle, ctypes.byref(entry)):
            raise ctypes.WinError(ctypes.get_last_error())
        names = set()
        while True:
            if entry.szExeFile:
                names.add(entry.szExeFile.casefold())
            if not next_(handle, ctypes.byref(entry)):
                err = ctypes.get_last_error()
                if err != 18:  # ERROR_NO_MORE_FILES
                    raise ctypes.WinError(err)
                break
        if not names:
            raise RuntimeError("Could not verify Windows processes. No files changed.")
        return names
    finally:
        close(handle)

def clean_environment(env, bundle=None):
    """Do not pass PyInstaller's private runtime paths to unrelated programs."""
    result = dict(env)
    if not bundle:
        return result
    root = ntpath.normcase(ntpath.abspath(str(bundle)))
    def inside(value):
        if not value:
            return False
        try:
            return ntpath.commonpath([root, ntpath.normcase(ntpath.abspath(value.strip('"')))]) == root
        except (ValueError, OSError):
            return False
    for key in list(result):
        upper = key.upper()
        if upper.startswith("_PYI_") or upper == "_MEIPASS2":
            result.pop(key)
        elif upper in ("TCL_LIBRARY", "TK_LIBRARY") and inside(result[key]):
            result.pop(key)
        elif upper == "PATH":
            result[key] = ";".join(p for p in result[key].split(";") if not inside(p))
    return result

def launch_external(launcher, env, args=()):
    """Launch the real program with its own working directory and normal DLL search."""
    launcher = Path(launcher)
    command=[str(launcher),*map(str,args)]
    kwargs = dict(cwd=str(launcher.parent), close_fds=True)
    if os.name != "nt":
        return subprocess.Popen(command, env=dict(env), **kwargs)
    # A new console process group is independent of the manager's console signals.
    # This does not change the actual parent PID or guarantee Task Manager grouping.
    kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    bundle = getattr(sys, "_MEIPASS", None) if getattr(sys, "frozen", False) else None
    kwargs["env"] = clean_environment(env, bundle)
    if not bundle:
        return subprocess.Popen(command, **kwargs)
    # PyInstaller uses SetDllDirectoryW; the child otherwise inherits that directory.
    # Restore the manager's own DLL path even if CreateProcess fails.
    with _launch_lock:
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        setdir = k.SetDllDirectoryW
        setdir.argtypes = [wintypes.LPCWSTR]
        setdir.restype = wintypes.BOOL
        if not setdir(None):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            return subprocess.Popen(command, **kwargs)
        finally:
            if not setdir(str(bundle)):
                raise ctypes.WinError(ctypes.get_last_error())

