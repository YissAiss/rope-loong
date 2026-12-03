import os
import sys
import tkinter as tk
from tkinter import font as tkfont



def enable_dpi_awareness():
    if sys.platform != "win32":
        return False

    if os.environ.get("ROPE_NO_DPI") == "1":
        return False

    try:
        import ctypes
    except Exception:
        return False

    try:
        if ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
            return True
    except Exception:
        pass

    try:
        result = ctypes.windll.shcore.SetProcessDpiAwareness(2)
        if result == 0:
            return True
    except Exception:
        pass

    try:
        if ctypes.windll.user32.SetProcessDPIAware():
            return True
    except Exception:
        pass

    return False


def get_dpi_scale(root=None):
    try:
        if root is None:
            root = tk._default_root
        if root is None:
            return 1.0
        dpi = float(root.winfo_fpixels('1i'))
        if dpi <= 0:
            return 1.0
        return dpi / 96.0
    except Exception:
        return 1.0



_FONT_CANDIDATES = ("Microsoft YaHei UI", "Microsoft YaHei", "微软雅黑")

_font_family = "Microsoft YaHei UI"

SIZE_TINY = 8
SIZE_SMALL = 9
SIZE_NORMAL = 10
SIZE_LARGE = 20


def pick_font_family(root=None):
    try:
        if root is None:
            root = tk._default_root
        families = set(tkfont.families(root))
        for name in _FONT_CANDIDATES:
            if name in families:
                return name
    except Exception:
        pass
    return _font_family


def set_font_family(family):
    global _font_family
    if family:
        _font_family = family
    return _font_family


def get_font_family():
    return _font_family


def font(size=SIZE_NORMAL, weight="normal", italic=False):
    if weight in ("semibold", "demibold"):
        weight = "bold"
    spec = (_font_family, size)
    if weight != "normal":
        spec += (weight,)
    if italic:
        spec += ("italic",)
    return spec


def make_font(root=None, size=SIZE_NORMAL, weight="normal", italic=False):
    family = pick_font_family(root)
    kwargs = {"family": family, "size": size, "weight": weight}
    if italic:
        kwargs["italic"] = True
    try:
        return tkfont.Font(root=root, **kwargs)
    except Exception:
        return tkfont.Font(family=family, size=size)


def apply_theme(root):
    family = pick_font_family(root)
    set_font_family(family)

    for name in ("TkDefaultFont", "TkTextFont", "TkFixedFont",
                 "TkMenuFont", "TkHeadingFont", "TkCaptionFont",
                 "TkSmallCaptionFont", "TkIconFont", "TkTooltipFont"):
        try:
            tkfont.nametofont(name, root=root).configure(family=family, size=SIZE_NORMAL)
        except Exception:
            pass

    try:
        from rope import Styles
        Styles.apply_font_family(family)
    except Exception:
        pass

    _apply_ttk_theme(root)

    return family



TTK_BG = '#28282e'
TTK_FG = '#D0D0D0'
TTK_ACTIVE_BG = '#212126'
TTK_ACTIVE_FG = '#FFFFFF'
TTK_BORDER = '#3a3a44'


def _apply_ttk_theme(root):
    try:
        import tkinter.ttk as ttk
    except Exception:
        return

    try:
        style = ttk.Style(root)
    except Exception:
        return

    try:
        style.theme_use('clam')
    except Exception:
        pass

    try:
        style.configure(
            'Rope.TCombobox',
            fieldbackground=TTK_BG,
            background=TTK_BG,
            foreground=TTK_FG,
            arrowcolor=TTK_FG,
            bordercolor=TTK_BORDER,
            darkcolor=TTK_BORDER,
            lightcolor=TTK_BORDER,
            selectbackground=TTK_ACTIVE_BG,
            selectforeground=TTK_ACTIVE_FG,
            relief='flat',
            padding=(4, 2))
        style.map(
            'Rope.TCombobox',
            fieldbackground=[('readonly', TTK_BG), ('disabled', TTK_BG)],
            foreground=[('readonly', TTK_FG), ('disabled', '#7a7a80')],
            selectbackground=[('readonly', TTK_ACTIVE_BG)],
            selectforeground=[('readonly', TTK_ACTIVE_FG)],
            bordercolor=[('focus', TTK_BORDER)],
            arrowcolor=[('disabled', '#7a7a80')])

        style.configure(
            'Rope.Vertical.TScrollbar',
            background=TTK_BORDER,
            troughcolor=TTK_BG,
            bordercolor=TTK_BG,
            arrowcolor=TTK_FG,
            darkcolor=TTK_BORDER,
            lightcolor=TTK_BORDER,
            relief='flat')
    except Exception:
        pass

    for opt, value in (
        ('*TCombobox*Listbox.background', TTK_BG),
        ('*TCombobox*Listbox.foreground', TTK_FG),
        ('*TCombobox*Listbox.selectbackground', TTK_ACTIVE_BG),
        ('*TCombobox*Listbox.selectforeground', TTK_ACTIVE_FG),
        ('*TCombobox*Listbox.font', '%s %d' % (get_font_family(), SIZE_NORMAL)),
    ):
        try:
            root.option_add(opt, value)
        except Exception:
            pass
