"""Windows desktop session guard. No MIDI, audio or GUI initialization here."""
import ctypes as C
from ctypes import wintypes as W
import os
import time

kernel = C.WinDLL('kernel32', use_last_error=True)
user = C.WinDLL('user32', use_last_error=True)
Callback = C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
NAME = r'Local\async75.TimecodeRack.Main'
_token = None


def bind(lib, name, result, *args):
    fn = getattr(lib, name)
    fn.argtypes = args
    fn.restype = result
    return fn


create = bind(kernel, 'CreateMutexW', W.HANDLE, C.c_void_p, W.BOOL, W.LPCWSTR)
close = bind(kernel, 'CloseHandle', W.BOOL, W.HANDLE)
open_process = bind(kernel, 'OpenProcess', W.HANDLE, W.DWORD, W.BOOL, W.DWORD)
image_path = bind(kernel, 'QueryFullProcessImageNameW', W.BOOL, W.HANDLE, W.DWORD,
                  W.LPWSTR, C.POINTER(W.DWORD))
enumerate_windows = bind(user, 'EnumWindows', W.BOOL, Callback, W.LPARAM)
window_pid = bind(user, 'GetWindowThreadProcessId', W.DWORD, W.HWND, C.POINTER(W.DWORD))
caption = bind(user, 'GetWindowTextW', C.c_int, W.HWND, W.LPWSTR, C.c_int)
visible = bind(user, 'IsWindowVisible', W.BOOL, W.HWND)
minimized = bind(user, 'IsIconic', W.BOOL, W.HWND)
show_async = bind(user, 'ShowWindowAsync', W.BOOL, W.HWND, C.c_int)
foreground = bind(user, 'SetForegroundWindow', W.BOOL, W.HWND)
popup = bind(user, 'GetLastActivePopup', W.HWND, W.HWND)
flash = bind(user, 'FlashWindow', W.BOOL, W.HWND, W.BOOL)


def is_rack(pid):
    process = open_process(0x1000, False, pid)  # limited query access
    if not process:
        return False
    try:
        size = W.DWORD(32768)
        path = C.create_unicode_buffer(size.value)
        return bool(image_path(process, 0, path, C.byref(size)) and
                    os.path.basename(path.value).casefold() == 'timecode-rack.exe')
    finally:
        close(process)


def find_window(legacy=False):
    found = []
    title = C.create_unicode_buffer(256)

    @Callback
    def check(hwnd, unused):
        if not visible(hwnd) or not caption(hwnd, title, len(title)):
            return True
        if not title.value.startswith('Timecode Rack ') or 'MTC + LTC' not in title.value:
            return True
        pid = W.DWORD()
        window_pid(hwnd, C.byref(pid))
        if pid.value == os.getpid() or (legacy and not is_rack(pid.value)):
            return True
        found.append(hwnd)
        return False

    enumerate_windows(check, 0)
    return found[0] if found else None


def activate(hwnd):
    if minimized(hwnd):
        show_async(hwnd, 9)  # SW_RESTORE; keep existing fullscreen/maximized state otherwise
    target = popup(hwnd)
    if not target or not visible(target):
        target = hwnd
    if target != hwnd and minimized(target):
        show_async(target, 9)
    if not foreground(target):
        flash(hwnd, True)


def first_launch(name=NAME, timeout=3.0):
    global _token
    C.set_last_error(0)
    handle = create(None, False, name)
    error = C.get_last_error()
    if not handle:
        raise C.WinError(error)
    duplicate = error == 183  # ERROR_ALREADY_EXISTS
    if duplicate:
        close(handle)
    else:
        # Retain this handle until process teardown, even during driver cleanup.
        # The OS releases it after a crash as well as on normal exit.
        _token = handle
    deadline = time.monotonic() + timeout
    while True:
        hwnd = find_window(legacy=not duplicate)
        if hwnd:
            activate(hwnd)
            return False
        if not duplicate:
            return True
        if time.monotonic() >= deadline:
            return False  # Startup still busy. Never open a second device session.
        time.sleep(.08)

