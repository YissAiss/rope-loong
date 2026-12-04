# -*- coding: utf-8 -*-
"""只截 Rope 主窗口（按窗口标题定位），原生分辨率保存。

关键：截图进程必须自己先开启 Per-Monitor V2 DPI 感知，
否则 GetWindowRect / ImageGrab 拿到的是被系统虚拟化过的坐标，
会截到窗口的一部分（本机 125% 缩放时坐标被压成 1/1.25）。
"""
import ctypes
import ctypes.wintypes as wt
import os

try:
    ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
except Exception:
    pass

from PIL import ImageGrab

OUT = os.path.join(__import__("tempfile").gettempdir(), "rope_verify")
os.makedirs(OUT, exist_ok=True)


def find_windows():
    user32 = ctypes.windll.user32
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


if __name__ == '__main__':
    hits = find_windows()
    print('windows:', hits)
    if hits:
        hwnd = hits[0][0]
        ctypes.windll.user32.SetForegroundWindow(hwnd)
        __import__('time').sleep(2.0)
        hits = find_windows()
        l, t, r, b = hits[0][2]
        img = ImageGrab.grab(bbox=(l, t, r, b), all_screens=True)
        path = os.path.join(OUT, 'rope_window.png')
        img.save(path)
        print('saved', path, img.size, 'rect=', (l, t, r, b))
    else:
        print('Rope window not found')
