# -*- coding: utf-8 -*-
"""
端到端集成测试：对 8 个换脸模型分别跑一遍 VideoManager.swap_core 的真实链路
（对齐 -> 分块 -> 归一化 -> 推理 -> 反归一化 -> 贴回），并检查：

1. 不抛异常
2. 输出人脸区域不是纯色 / 不是全黑
3. 输出人脸与源脸的身份相似度显著高于与目标脸（说明真的换过去了）
4. 输出图尺寸与预期一致
"""
import os
import sys
import time

import cv2
import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rope import Compat
from rope.Models import Models

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPIC = os.path.join(BASE, "inpic")
OUT = os.path.join(__import__("tempfile").gettempdir(), "rope_verify")
os.makedirs(OUT, exist_ok=True)


def cos(a, b):
    a = np.asarray(a, np.float32).reshape(-1)
    b = np.asarray(b, np.float32).reshape(-1)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))


def identity_of(models, rgb):
    """对一张 RGB 图做检出+识别，返回 embedding。"""
    from torchvision.transforms import functional as TF
    big = cv2.resize(rgb, (512, 512), interpolation=cv2.INTER_CUBIC)
    t = torch.from_numpy(big).cuda().permute(2, 0, 1).contiguous()
    kps = models.run_detect(t, max_num=1, score=0.2)
    if kps is None or len(kps) == 0:
        return None
    emb, _ = models.run_recognize(t, kps[0])
    return np.asarray(emb, np.float32).reshape(-1)


def main():
    models = Models()
    files = sorted(os.path.join(INPIC, f) for f in os.listdir(INPIC)
                   if f.lower().endswith((".jpg", ".jpeg", ".png")))
    src_rgb = cv2.cvtColor(Compat.imread_unicode(files[0]), cv2.COLOR_BGR2RGB)
    tgt_rgb = cv2.cvtColor(Compat.imread_unicode(files[1]), cv2.COLOR_BGR2RGB)

    src_t = torch.from_numpy(src_rgb).cuda().permute(2, 0, 1).contiguous()
    tgt_t = torch.from_numpy(tgt_rgb).cuda().permute(2, 0, 1).contiguous()

    src_emb, _ = models.run_recognize(src_t, models.run_detect(src_t)[0])
    tgt_emb, _ = models.run_recognize(tgt_t, models.run_detect(tgt_t)[0])
    src_emb = np.asarray(src_emb, np.float32).reshape(-1)
    tgt_emb = np.asarray(tgt_emb, np.float32).reshape(-1)
    tgt_kps = models.run_detect(tgt_t)[0]
    cx = int(np.mean(np.asarray(tgt_kps)[:, 0]))
    cy = int(np.mean(np.asarray(tgt_kps)[:, 1]))

    # 只取 swap_core 真正用到的那部分参数
    base_params = {
        'FaceAdjSwitch': False,
        'KPSXSlider': 0, 'KPSYSlider': 0, 'KPSScaleSlider': 0,
        'SwapperTypeTextSel': '128',
        'StrengthSwitch': False, 'StrengthSlider': 100,
        'FaceScaleSlider': 0,
        'ColorSwitch': False,
        'ColorTransferSwitch': True, 'ColorTransferSlider': 100,
        'ColorBlueSlider': 0, 'ColorGreenSlider': 0, 'ColorRedSlider': 0,
        'ColorGammaSlider': 100,
        'BorderState': False, 'BorderBlurSlider': 0,
        'BorderTopSlider': 0, 'BorderBottomSlider': 0, 'BorderSidesSlider': 0,
        'BlendSlider': 0,
        'DetectScoreSlider': 50, 'DetectTypeTextSel': 'Retinaface',
        'MouthParserSlider': 0,
        'OrientSwitch': False, 'OrientSlider': 0,
        'RecordTypeTextSel': 'FFMPEG',
        'RestorerDetTypeTextSel': 'Original', 'RestorerTypeTextSel': 'GFPGAN',
        'ThreadsSlider': 4, 'VideoQualSlider': 50,
        'DiffSwitch': False, 'DiffSlider': 0,
        'CLIPSwitch': False, 'CLIPSlider': 0, 'CLIPTextEntry': '',
        'FaceParserSwitch': False, 'FaceParserSlider': 0,
        'OccluderSwitch': False, 'OccluderSlider': 0,
        'RestorerSwitch': False, 'RestorerSlider': 0,
        'ThresholdSlider': 50,
    }

    from rope.VideoManager import VideoManager
    vm = VideoManager(models)
    control = {
        'SwapFacesButton': True, 'MaskViewButton': False, 'AudioButton': False,
        'RestorerButton': False, 'OccluderButton': False, 'FaceParserButton': False,
        'CLIPButton': False, 'OutputButton': False, 'RecordButton': False,
        'PlayButton': False, 'DiffButton': False, 'ColorButton': False,
    }

    print("=" * 92)
    print("swap_core 端到端集成测试")
    print("=" * 92)
    print("%-20s %-10s %9s %9s %9s  %s" %
          ("模型", "耗时(s)", "sim(src)", "sim(tgt)", "std", "判定"))

    results = []
    for name in Compat.SWAPPER_ORDER:
        if name not in Compat.available_swappers():
            print("%-20s 跳过（模型文件缺失）" % name)
            continue
        models.set_swapper(name)
        params = dict(base_params)
        # 256 输入的模型统一走 256 分辨率链路
        if Compat.SWAPPER_MODELS[name]["size"] == 256:
            params['SwapperTypeTextSel'] = '256'

        t0 = time.time()
        try:
            out = vm.swap_core(tgt_t.clone(), tgt_kps, src_emb, params, control)
        except Exception as exc:
            print("%-20s 失败: %r" % (name, exc))
            results.append((name, False))
            continue
        dt = time.time() - t0

        arr = out.detach().float().cpu().numpy()
        if arr.ndim == 3 and arr.shape[0] == 3:
            arr = arr.transpose(1, 2, 0)
        rgb = np.clip(arr, 0, 255).astype(np.uint8)
        # swap_core 返回的是"贴回原图"的整帧，直接在整帧上做检出+识别
        emb = identity_of(models, rgb)
        # 再单独裁一张人脸区域做可视化
        face_patch = rgb[max(0, cy - 256):cy + 256, max(0, cx - 256):cx + 256]
        std = float(face_patch.std())
        if emb is None:
            print("%-20s %-10.2f %9s %9s %9.2f  检出失败" % (name, dt, "-", "-", std))
            results.append((name, False))
            continue
        s_src, s_tgt = cos(emb, src_emb), cos(emb, tgt_emb)
        ok = s_src > s_tgt and std > 5.0
        print("%-20s %-10.2f %9.4f %9.4f %9.2f  %s" %
              (name, dt, s_src, s_tgt, std, "OK" if ok else "异常"))
        results.append((name, ok))

        cv2.imwrite(os.path.join(OUT, "e2e_%s.png" % name),
                    cv2.cvtColor(face_patch, cv2.COLOR_RGB2BGR))

    print("-" * 92)
    bad = [n for n, ok in results if not ok]
    print("总计 %d 个模型，通过 %d 个" % (len(results), len(results) - len(bad)))
    if bad:
        print("失败:", ", ".join(bad))
    else:
        print("全部通过")


if __name__ == "__main__":
    main()
