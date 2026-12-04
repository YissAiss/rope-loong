import os
import sys
import time
import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rope.VideoManager import VideoManager

torch.set_grad_enabled(False)


class FakeModels:
    def __init__(self):
        self.detect_calls = 0
        self.recognize_calls = 0

    def run_detect(self, img, mode, max_num=1, score=0.5):
        self.detect_calls += 1
        kps = np.array([[1, 2], [3, 4], [5, 6], [7, 8], [9, 10]], dtype=np.float32)
        return [kps]

    def run_recognize(self, img, kps):
        self.recognize_calls += 1
        return np.ones(512, dtype=np.float32), None


vm = VideoManager(FakeModels())
params = {'DetectTypeTextSel': 'Retinaface', 'DetectScoreSlider': 50}

r0 = vm.get_face_candidates(None, 0, params)
r1 = vm.get_face_candidates(None, 1, params)
assert vm.models.detect_calls == 1, vm.models.detect_calls
assert vm.models.recognize_calls == 1, vm.models.recognize_calls
assert r1 is r0, '隔帧未复用缓存结果'

vm.get_face_candidates(None, 2, params)
assert vm.models.detect_calls == 2
vm.get_face_candidates(None, 3, params)
assert vm.models.detect_calls == 2

params['DetectScoreSlider'] = 60
vm.get_face_candidates(None, 4, params)
assert vm.models.detect_calls == 3, '参数变化后未清空缓存'

for frame in range(5, 30):
    vm.get_face_candidates(None, frame, params)
assert len(vm.detect_cache) <= 8, len(vm.detect_cache)
print('隔帧检测: 30 帧仅检测 %d 次, 识别 %d 次, 缓存 %d 项'
      % (vm.models.detect_calls, vm.models.recognize_calls, len(vm.detect_cache)))

vm2 = VideoManager(None)
a = vm2.get_resize((512, 512))
b = vm2.get_resize((512, 512))
c = vm2.get_resize((128, 128), True)
assert a is b and a is not c
g1 = vm2.get_blur(5, 1.0)
g2 = vm2.get_blur(5, 1.0)
assert g1 is g2
print('算子缓存: resize %d 项, blur %d 项' % (len(vm2.resize_cache), len(vm2.blur_cache)))

dev = 'cuda'
swapped = torch.randint(0, 255, (3, 128, 128), device=dev, dtype=torch.uint8)
original = torch.randint(0, 255, (3, 128, 128), device=dev, dtype=torch.uint8)


def reference(swapped_face, original_face, strength):
    white = torch.tensor([0.95047, 1.0, 1.08883], dtype=torch.float32, device=swapped_face.device)
    rgb_to_xyz = torch.tensor([[0.4124564, 0.3575761, 0.1804375],
                               [0.2126729, 0.7151522, 0.0721750],
                               [0.0193339, 0.1191920, 0.9503041]], dtype=torch.float32, device=swapped_face.device)
    xyz_to_rgb = torch.tensor([[3.2404542, -1.5371385, -0.4985314],
                               [-0.9692660, 1.8760108, 0.0415560],
                               [0.0556434, -0.2040259, 1.0572252]], dtype=torch.float32, device=swapped_face.device)
    delta = 6.0 / 29.0

    def to_lab(image):
        rgb = image.permute(1, 2, 0).to(torch.float32) / 255.0
        linear = torch.where(rgb > 0.04045, ((rgb + 0.055) / 1.055).pow(2.4), rgb / 12.92)
        xyz = torch.matmul(linear, rgb_to_xyz.t()) / white
        f = torch.where(xyz > delta ** 3, xyz.clamp_min(0.0).pow(1.0 / 3.0), xyz / (3.0 * delta ** 2) + 4.0 / 29.0)
        return torch.stack((116.0 * f[..., 1] - 16.0,
                            500.0 * (f[..., 0] - f[..., 1]),
                            200.0 * (f[..., 1] - f[..., 2])), dim=-1)

    def to_rgb(lab):
        fy = (lab[..., 0] + 16.0) / 116.0
        fx = fy + lab[..., 1] / 500.0
        fz = fy - lab[..., 2] / 200.0
        f = torch.stack((fx, fy, fz), dim=-1)
        xyz = torch.where(f > delta, f.pow(3), 3.0 * delta ** 2 * (f - 4.0 / 29.0)) * white
        linear = torch.matmul(xyz, xyz_to_rgb.t()).clamp(0.0, 1.0)
        rgb = torch.where(linear > 0.0031308, 1.055 * linear.pow(1.0 / 2.4) - 0.055, 12.92 * linear)
        return (rgb * 255.0).permute(2, 0, 1)

    height, width = swapped_face.shape[1], swapped_face.shape[2]
    ys = torch.linspace(0.0, 1.0, height, dtype=torch.float32, device=swapped_face.device).view(-1, 1)
    xs = torch.linspace(0.0, 1.0, width, dtype=torch.float32, device=swapped_face.device).view(1, -1)
    weight = torch.exp(-(((xs - 0.5) ** 2) / 0.1152 + ((ys - 0.52) ** 2) / 0.18))
    weight = (weight / weight.sum()).unsqueeze(-1)
    lab_swap = to_lab(swapped_face)
    lab_ref = to_lab(original_face)
    mean_swap = (lab_swap * weight).sum(dim=(0, 1))
    mean_ref = (lab_ref * weight).sum(dim=(0, 1))
    std_swap = (((lab_swap - mean_swap) ** 2) * weight).sum(dim=(0, 1)).clamp_min(1e-4).sqrt()
    std_ref = (((lab_ref - mean_ref) ** 2) * weight).sum(dim=(0, 1)).clamp_min(1e-4).sqrt()
    matched = (lab_swap - mean_swap) / std_swap * std_ref + mean_ref
    blended = lab_swap + (matched - lab_swap) * float(strength)
    return to_rgb(blended)


expected = reference(swapped, original, 0.8)
actual = vm2.apply_color_transfer(swapped, original, 0.8)
err = float((expected - actual).abs().max())
assert err == 0.0, '色彩匹配数值改变: %g' % err
assert len(vm2.lab_cache) == 1
vm2.apply_color_transfer(swapped + 1, original, 0.8)
assert len(vm2.lab_cache) == 1

def bench(fn, n=40):
    for _ in range(3):
        fn()
    torch.cuda.synchronize()
    t = time.time()
    for _ in range(n):
        fn()
    torch.cuda.synchronize()
    return (time.time() - t) / n * 1000


ref_ms = bench(lambda: reference(swapped, original, 0.8))
cached_ms = bench(lambda: vm2.apply_color_transfer(swapped, original, 0.8))
print('色彩匹配: 数值逐位一致, 缓存 %d 项, %.3f -> %.3f ms/次 (%.1fx)'
      % (len(vm2.lab_cache), ref_ms, cached_ms, ref_ms / cached_ms))
print('ALL_OK')
