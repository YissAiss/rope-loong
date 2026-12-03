# -*- coding: utf-8 -*-
"""验证度量布局（Layout）模式下各参数控件的交互与几何是否正常。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tkinter as tk
from tkinter import font as tkfont

from rope import Theme
Theme.enable_dpi_awareness()

import rope.Styles as style
from rope.GUIElements import Layout, ModelCombo, Slider2, Switch2, TextSelection

calls = []


def on_change(argument, name, **kw):
    calls.append((argument, name))


root = tk.Tk()
root.geometry('+3000+3000')
Theme.apply_theme(root)
style.apply_font_family(Theme.get_font_family())

layout = Layout(398)
labels = ['人脸修复', '修复模型', '检测对齐', '混合度', '相似度阈值', '方向', '角度',
          '强度', '数量(倍数)', '顶部距离', '侧边距离', '底部距离', '边界混合',
          '差异度', '数量', '遮挡', '大小', 'XSeg 遮罩', '人脸解析', '背景', '嘴',
          '文本遮罩', '遮罩词', '遮罩混合度', '色彩匹配', '匹配强度', '颜色调整',
          '红', '绿', '蓝', '伽玛', '输入人脸调整', '关键点 X', '关键点 Y',
          '关键点缩放', '人脸缩放', '线程数', '检测模型', '检测分数', '录制类型',
          'FFMPEG质量', '融合方式', '换脸模型', '交换分辨率']
layout.fit_labels(labels)

frame = tk.Frame(root, bg='#28282e', width=398, height=1600)
frame.place(x=0, y=0)

ok = 0
bad = 0


def report(name, good, detail=''):
    global ok, bad
    if good:
        ok += 1
        print('  OK   %-28s %s' % (name, detail))
    else:
        bad += 1
        print('  FAIL %-28s %s' % (name, detail))


print('=== 1. 分段控件 ===')
sel = TextSelection(frame, 'RestorerTypeTextSel', '修复模型', 3, on_change,
                    'parameter', 'parameter', 398, 0, 0, 0, 0.0, layout=layout)
root.update()
for mode in sel.textselect_label:
    calls.clear()
    sel.textselect_label[mode].event_generate('<ButtonRelease-1>')
    root.update()
    got = calls[-1] if calls else None
    report('click ' + mode, got == ('parameter', 'RestorerTypeTextSel'), str(got))

sizes = set()
texts = []
for label in sel.textselect_label.values():
    f = tkfont.Font(root=root, font=label.cget('font'))
    sizes.add(f.actual('size'))
    texts.append(label.cget('text'))
report('同一行字号一致', len(sizes) == 1, str(sizes))
report('四项文字完整', texts == ['GFPGAN', 'CF', 'GPEN256', 'GPEN512'], str(texts))

print('=== 2. 开关 ===')
sw = Switch2(frame, 'XSegSwitch', 'XSeg 遮罩', 3, on_change, 'parameter', 398, 0, 0, 0, layout=layout)
root.update()
before = sw.state
calls.clear()
sw.toggle_switch(None)
root.update()
report('开关翻转', sw.state != before, '%s -> %s' % (before, sw.state))
report('开关回调', len(calls) == 1, str(calls))
report('开关文字未裁切', sw.switch_text.winfo_width() >= sw.switch_text.winfo_reqwidth() - 2,
       '%d / %d' % (sw.switch_text.winfo_width(), sw.switch_text.winfo_reqwidth()))

print('=== 3. 滑块 ===')
sl = Slider2(frame, 'BorderBlurSlider', '边界混合', 3, on_change, 'parameter', 398, 0, 0, 0, 0.0, layout=layout)
root.update()
sl.set(10)
root.update()
report('滑块取值', abs(sl.get() - 10) < 0.001, str(sl.get()))
report('滑块标签未裁切', sl.label.winfo_width() >= sl.label.winfo_reqwidth() - 2,
       '%d / %d' % (sl.label.winfo_width(), sl.label.winfo_reqwidth()))
report('滑块轨道为正', sl.slider_right > sl.slider_left + 40,
       '%d..%d' % (sl.slider_left, sl.slider_right))

print('=== 4. 换脸模型平铺 ===')
combo = ModelCombo(frame, 'SwapperModelSel', '换脸模型', 3, on_change,
                   'parameter', 'parameter', 398, 0, 0, 0, 0.0, layout=layout)
root.update()
report('行数', 1 <= len(combo.rows) <= 3, '%d 行' % len(combo.rows))
for mode in combo.modes:
    calls.clear()
    combo.textselect_label[mode].event_generate('<ButtonRelease-1>')
    root.update()
    got = calls[-1] if calls else None
    report('click ' + mode, got == ('parameter', 'SwapperModelSel'), str(got))

print('=== 5. 几何 ===')
report('无越界', not layout.overflow, str(layout.overflow))
right = 0
for label in list(sel.textselect_label.values()) + list(combo.textselect_label.values()):
    right = max(right, label.winfo_x() + label.winfo_width())
report('最右元素在面板内', right <= 398, str(right))
print('总高度 %d' % layout.bottom)
print('\n通过 %d 项, 失败 %d 项' % (ok, bad))
root.destroy()
