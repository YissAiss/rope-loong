# -*- coding: utf-8 -*-
"""不依赖截图，直接验证「点击 -> 参数 -> 引擎」整条链路。

构造一个真实的 ModelCombo 控件，模拟点击每个选项，然后：
1. 检查回调收到的参数值（GUI.update_data 会把它写进 parameters 字典）
2. 把该值喂给 Models.set_swapper()，确认引擎真的能切换并加载对应模型
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tkinter as tk

from rope import Theme
Theme.enable_dpi_awareness()

import rope.Styles as style
from rope import Compat
from rope.GUIElements import ModelCombo

callbacks = []


def fake_update_data(argument, name):
    """模拟 GUI.update_data：读控件当前值。"""
    callbacks.append((argument, name, combo.get()))


root = tk.Tk()
# 不能用 withdraw()：窗口不可见时 event_generate 不会派发到控件，
# 会导致回调测不到（引擎测试不受影响）。放到屏幕外即可。
root.geometry('+3000+3000')
Theme.apply_theme(root)
style.apply_font_family(Theme.get_font_family())

combo = ModelCombo(root, 'SwapperModelSel', '换脸模型', 3, fake_update_data,
                   'parameter', 'parameter', 398, 20, 1, 1, 0.62)
root.update()

print('=== 1. 点击 -> 回调参数 ===')
ok_ui = 0
for mode in combo.modes:
    callbacks.clear()
    combo.textselect_label[mode].event_generate('<ButtonRelease-1>')
    root.update()
    expected = ('parameter', 'SwapperModelSel', mode)
    got = callbacks[-1] if callbacks else None
    good = (got == expected)
    ok_ui += 1 if good else 0
    print('  %-20s 回调=%-46s %s' % (mode, str(got), 'OK' if good else 'FAIL'))

print('\n=== 2. 参数值 -> 引擎 set_swapper ===')
try:
    from rope.Models import Models
    m = Models()
    ok_engine = 0
    for mode in combo.modes:
        try:
            m.set_swapper(mode)
            good = (m.swapper_name == mode)
        except Exception as e:
            print('  %-20s 抛异常: %r' % (mode, e))
            good = False
        ok_engine += 1 if good else 0
        print('  %-20s -> swapper_name=%-20s %s' %
              (mode, getattr(m, 'swapper_name', '?'), 'OK' if good else 'FAIL'))
except Exception as e:
    print('  引擎测试跳过:', repr(e))
    ok_engine = 0

root.destroy()
print('\n界面链路 %d/%d, 引擎链路 %d/8' % (ok_ui, len(combo.modes), ok_engine))
print('全部通过' if ok_ui == len(combo.modes) and ok_engine == 8 else '存在问题')
