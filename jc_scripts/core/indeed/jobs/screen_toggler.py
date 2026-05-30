"""Windows-only window-topmost helper. No-op on macOS/Linux."""
import platform
import time

_IS_WINDOWS = platform.system().lower().startswith("win")

if _IS_WINDOWS:
    import ctypes
    from ctypes import wintypes

    SWP_NOSIZE = 0x0001
    SWP_NOMOVE = 0x0002
    HWND_TOPMOST = -1
    HWND_NOTOPMOST = -2

    user32 = ctypes.WinDLL('user32', use_last_error=True)
    SetWindowPos = user32.SetWindowPos
    SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                             ctypes.c_int, ctypes.c_int, ctypes.c_uint]
    SetWindowPos.restype = wintypes.BOOL

    EnumWindows = user32.EnumWindows
    EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    GetWindowText = user32.GetWindowTextW
    GetWindowTextLength = user32.GetWindowTextLengthW
    IsWindowVisible = user32.IsWindowVisible

    def _get_window_titles():
        windows = []

        @EnumWindowsProc
        def _enum(hWnd, lParam):
            if IsWindowVisible(hWnd):
                length = GetWindowTextLength(hWnd)
                if length > 0:
                    buff = ctypes.create_unicode_buffer(length + 1)
                    GetWindowText(hWnd, buff, length + 1)
                    windows.append((hWnd, buff.value))
            return True
        EnumWindows(_enum, 0)
        return windows

    def set_window_topmost_by_title(substring, topmost=True, timeout=10):
        deadline = time.time() + timeout
        while time.time() < deadline:
            for hWnd, title in _get_window_titles():
                if substring.lower() in title.lower():
                    SetWindowPos(hWnd,
                                 HWND_TOPMOST if topmost else HWND_NOTOPMOST,
                                 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE)
                    return True
            time.sleep(0.2)
        return False
else:
    def _get_window_titles():
        return []

    def set_window_topmost_by_title(substring, topmost=True, timeout=10):  # noqa: ARG001
        return False
