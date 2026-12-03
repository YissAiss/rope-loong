# -*- coding: utf-8 -*-
"""单独渲染换脸模型的平铺选择器，验证：
1. 8 个模型都在两行内放得下（不溢出 398px 面板宽度）
2. 每个选项都能点中，get() 返回内部英文键名
3. 高亮随选择切换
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

OUT = os.path.join(__import__("tempfile").gettempdir(), "rope_verify")
os.makedirs(OUT, exist_ok=True)

W = 398
selected = []


def on_change(argument, name):
    selected.append(combo.get())


root = tk.Tk()
root.title('model selection test')
Theme.apply_theme(root)
style.apply_font_family(Theme.get_font_family())

combo = ModelCombo(root, 'SwapperModelSel', '换脸模型', 3, on_change,
                   'parameter', 'parameter', W, 20, 10, 10, 0.62)

print('可用模型:', combo.modes)
print('折行结果:')
for i, row in enumerate(combo.rows):
    end = sum(w for _, _, w in row) + combo.GAP * (len(row) - 1)
    room = W - (combo.label_px + combo.GAP)
    print('  第%d行 %d 个, 宽=%d (可用 %d) %s  %s' %
          (i + 1, len(row), end, room, 'OK' if end <= room else '溢出!',
           [t for _, t, _ in row]))
print('总行数:', len(combo.rows), '字号:', combo._font.cget('size'))

root.geometry('%dx%d+40+40' % (W + 30, 30 + 20 * len(combo.rows)))
root.update_idletasks()
root.update()

# 逐个点选，验证事件真的能触发
print('\n--- 逐项点击测试 ---')
allok = True
for mode in combo.modes:
    lbl = combo.textselect_label[mode]
    lbl.event_generate('<ButtonRelease-1>')
    root.update()
    got = combo.get()
    fg = lbl.cget('fg')
    ok = (got == mode)
    allok = allok and ok
    print('  %-20s -> get()=%-20s 显示=%-12s fg=%s  %s' %
          (mode, got, lbl.cget('text'), fg, 'OK' if ok else 'FAIL'))

# 复原默认
combo.set(combo.default_data['SwapperModelSelMode'], request_frame=False)
root.update()

try:
    from PIL import ImageGrab
    root.update_idletasks()
    x = root.winfo_rootx()
    y = root.winfo_rooty()
    w = root.winfo_width()
    h = root.winfo_height()
    img = ImageGrab.grab(bbox=(x, y, x + w, y + h), all_screens=True)
    path = os.path.join(OUT, 'model_selection.png')
    img.save(path)
    print('\nsaved', path, img.size)
except Exception as e:
    print('screenshot failed:', e)

print('\n点击回调触发次数:', len(selected))
print('全部正确' if allok and len(combo.rows) <= 2 else '存在问题')
root.destroy()
