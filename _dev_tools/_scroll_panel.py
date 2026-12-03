import ctypes
import ctypes.wintypes as wt
import sys
import time

try:
    ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
except Exception:
    pass

user32 = ctypes.windll.user32


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [('dx', wt.LONG), ('dy', wt.LONG), ('mouseData', wt.DWORD),
                ('dwFlags', wt.DWORD), ('time', wt.DWORD),
                ('dwExtraInfo', ctypes.POINTER(wt.ULONG))]


class INPUT(ctypes.Structure):
    _fields_ = [('type', wt.DWORD), ('mi', MOUSEINPUT)]


def find_window():
    hits = []
    CB = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)

    def cb(hwnd, lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        n = user32.GetWindowTextLengthW(hwnd)
        if n:
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            if buf.value.startswith('Rope-'):
                r = wt.RECT()
                user32.GetWindowRect(hwnd, ctypes.byref(r))
                hits.append((hwnd, buf.value, (r.left, r.top, r.right, r.bottom)))
        return True

    user32.EnumWindows(CB(cb), 0)
    return hits


def wheel(notches, x, y):
    user32.SetCursorPos(int(x), int(y))
    time.sleep(0.2)
    for _ in range(abs(notches)):
        delta = -120 if notches > 0 else 120
        inp = INPUT()
        inp.type = 0
        inp.mi.dx = 0
        inp.mi.dy = 0
        inp.mi.mouseData = ctypes.c_ulong(delta & 0xFFFFFFFF).value
        inp.mi.dwFlags = 0x0800
        inp.mi.time = 0
        inp.mi.dwExtraInfo = None
        user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        time.sleep(0.05)


if __name__ == '__main__':
    notches = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    hits = find_window()
    if not hits:
        print('window not found')
        raise SystemExit(1)
    l, t, r, b = hits[0][2]
    px = r - 60
    py = int((t + b) / 2)
    pt = wt.POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    wheel(notches, px, py)
    time.sleep(0.4)
    user32.SetCursorPos(pt.x, pt.y)
    print('scrolled', notches, 'at', (px, py))
