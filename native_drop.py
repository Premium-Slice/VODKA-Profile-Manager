"""Optional Windows shell file-drop support; never imports automatically."""
import os
import ctypes
from ctypes import wintypes


def attach(window, on_paths):
    if os.name != 'nt':
        return False
    # Tk toplevel has an outer native wrapper. Subclass only this dialog.
    window.update_idletasks()
    user = ctypes.WinDLL('user32', use_last_error=True)
    shell = ctypes.WinDLL('shell32', use_last_error=True)
    pointer = ctypes.c_ssize_t
    user.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    user.GetAncestor.restype = wintypes.HWND
    hwnd = user.GetAncestor(window.winfo_id(), 2) or window.winfo_id()
    setter = getattr(user, 'SetWindowLongPtrW', None) or user.SetWindowLongW
    setter.argtypes = [wintypes.HWND, ctypes.c_int, pointer]
    setter.restype = pointer
    user.CallWindowProcW.argtypes = [pointer, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user.CallWindowProcW.restype = pointer
    shell.DragAcceptFiles.argtypes = [wintypes.HWND, wintypes.BOOL]
    shell.DragQueryFileW.argtypes = [wintypes.HANDLE, wintypes.UINT, wintypes.LPWSTR, wintypes.UINT]
    shell.DragQueryFileW.restype = wintypes.UINT
    shell.DragFinish.argtypes = [wintypes.HANDLE]
    PROC = ctypes.WINFUNCTYPE(pointer, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
    previous = 0
    @PROC
    def proc(h, msg, wp, lp):
        if msg == 0x0233:  # WM_DROPFILES
            paths = []
            try:
                count = shell.DragQueryFileW(wp, 0xffffffff, None, 0)
                for i in range(count):
                    size = shell.DragQueryFileW(wp, i, None, 0)
                    buf = ctypes.create_unicode_buffer(size + 1)
                    shell.DragQueryFileW(wp, i, buf, size + 1)
                    paths.append(buf.value)
                window.after_idle(lambda: on_paths(paths) if window.winfo_exists() else None)
            except Exception:
                pass
            finally:
                shell.DragFinish(wp)
            return 0
        return user.CallWindowProcW(previous, h, msg, wp, lp)
    previous = setter(hwnd, -4, ctypes.cast(proc, ctypes.c_void_p).value)
    if not previous:
        raise ctypes.WinError(ctypes.get_last_error())
    window._drop_callback = proc  # retain callback for the lifetime of the native window
    shell.DragAcceptFiles(hwnd, True)
    def detach(event):
        if event.widget is window:
            shell.DragAcceptFiles(hwnd, False)
            setter(hwnd, -4, previous)
    window.bind('<Destroy>', detach, add='+')
    return True
