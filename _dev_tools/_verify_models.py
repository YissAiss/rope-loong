"""
模型验证脚本：对照 FaceFusion 官方实现，验证 Rope 每个换脸模型的
输入预处理、embedding 构造与输出反归一化是否一致。

用法：
    python _verify_models.py                # 全部模型
    python _verify_models.py hyperswap_1a   # 指定模型
"""

import os
import sys
import time

import cv2
import numpy as np
import torch
import torch.nn.functional as F

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rope import Compat
from rope.Models import Models

INPIC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "inpic")


# ---------------------------------------------------------------------------
# FaceFusion 官方实现的参照函数（逐行对照 facefusion/processors/modules/face_swapper/core.py）
# ---------------------------------------------------------------------------

def ff_warp_template(template_name, crop_size):
    """ff: face_helper.py WARP_TEMPLATE_SET * crop_size"""
    t = Compat.get_warp_template(template_name)
    return t * np.array([crop_size, crop_size], dtype=np.float32)


def ff_prepare_crop_frame(crop_rgb, mean, std):
    """ff: prepare_crop_frame — 输入是 RGB（FaceFusion 内部先做了 BGR->RGB 翻转）"""
    x = crop_rgb.astype(np.float32) / 255.0
    x = (x - np.array(mean, dtype=np.float32)) / np.array(std, dtype=np.float32)
    x = x.transpose(2, 0, 1)
    return np.expand_dims(x, axis=0).astype(np.float32)


def ff_normalize_crop_frame(out_rgb, model_type, mean, std):
    """ff: normalize_crop_frame（不含最后的 BGR 翻转）"""
    x = out_rgb.transpose(1, 2, 0)
    if model_type in ("ghost", "hififace", "hyperswap", "uniface"):
        x = x * np.array(std, dtype=np.float32) + np.array(mean, dtype=np.float32)
    x = x.clip(0, 1)
    return x


# ---------------------------------------------------------------------------
# Rope 侧的实现
# ---------------------------------------------------------------------------

def rope_align_face(img_rgb, kps, template_name, size):
    """Rope 用的 skimage SimilarityTransform 对齐。"""
    from skimage import transform as trans

    dst = ff_warp_template(template_name, size)
    tform = trans.SimilarityTransform()
    tform.estimate(kps, dst)
    out = cv2.warpAffine(
        img_rgb,
        cv2.getRotationMatrix2D(
            (tform.translation[0], tform.translation[1]),
            tform.rotation * 57.2958,
            tform.scale,
        ),
        (size, size),
        borderMode=cv2.BORDER_REPLICATE,
        flags=cv2.INTER_AREA,
    )
    return out


def main():
    targets = sys.argv[1:] or Compat.SWAPPER_ORDER
    models = Models()

    # 找两张不同的图片
    files = sorted(
        os.path.join(INPIC, f) for f in os.listdir(INPIC)
        if f.lower().endswith((".jpg", ".jpeg", ".png"))
    )
    if len(files) < 2:
        print("需要 inpic 下至少 2 张图片")
        return 1
    src_path, tgt_path = files[0], files[1]

    src_bgr = Compat.imread_unicode(src_path)
    tgt_bgr = Compat.imread_unicode(tgt_path)
    src_rgb = cv2.cvtColor(src_bgr, cv2.COLOR_BGR2RGB)
    tgt_rgb = cv2.cvtColor(tgt_bgr, cv2.COLOR_BGR2RGB)

    # 应用内部统一用 CUDA tensor (3, H, W) 处理
    src_t = torch.from_numpy(src_rgb).to("cuda").permute(2, 0, 1)
    tgt_t = torch.from_numpy(tgt_rgb).to("cuda").permute(2, 0, 1)

    # 检测 + 对齐 + 识别源脸
    src_kps = models.run_detect(src_t)
    if src_kps is None or len(src_kps) == 0:
        print("源图未检测到人脸")
        return 1
    emb, _ = models.run_recognize(src_t, src_kps[0])

    tgt_kps = models.run_detect(tgt_t)
    if tgt_kps is None or len(tgt_kps) == 0:
        print("目标图未检测到人脸")
        return 1

    print("源图 embedding 维度:", np.asarray(emb).shape)
    print("检测到源脸:", len(src_kps), "目标脸:", len(tgt_kps))
    print()

    ok_all = True
    for name in targets:
        info = Compat.get_swapper_info(name)
        model_path = os.path.join(".", "models", info["file"])
        if not os.path.isfile(model_path):
            print(f"[SKIP] {name}: 模型文件缺失 {model_path}")
            continue
        conv = info.get("converter")
        if conv and not os.path.isfile(os.path.join(".", "models", conv)):
            print(f"[SKIP] {name}: 转换器缺失 {conv}")
            continue

        size = info["size"]
        template = info["template"]
        try:
            models.set_swapper(name)
            session = models.get_swapper_session()
        except Exception as e:
            print(f"[FAIL] {name}: 加载失败 {e!r}")
            ok_all = False
            continue

        try:
            # --- Rope 侧：按模型模板对齐目标脸 ---
            rope_crop = rope_align_face(tgt_rgb, tgt_kps[0], template, size)

            # --- 参照侧：FaceFusion 官方 prepare_crop_frame ---
            ff_crop = ff_prepare_crop_frame(rope_crop, info["mean"], info["std"])

            # --- embedding 构造 ---
            rope_lat = models.calc_swapper_latent(emb)
            rope_lat = rope_lat.reshape(1, -1).astype(np.float32)

            # 参照侧的 embedding（按官方逻辑复算）
            e = np.asarray(emb, dtype=np.float32).reshape(-1)
            mtype = info["type"]
            if mtype == "inswapper":
                import onnx
                graph = onnx.load(os.path.join(".", "models", info["file"])).graph
                emap = onnx.numpy_helper.to_array(graph.initializer[-1])
                # 参照实现：insightface 官方 INSwapper 的写法
                #   latent = dot(emb, emap); latent /= ||latent||
                # 注：FaceFusion 写的是 dot(emb, emap)/||emb||（不做输出归一化）。
                # 实测（_quality_check.py）两者对身份保真度 sim(src) 分别为
                #   0.347（归一化）vs 0.319（不归一化），归一化版本明显更好，
                #   故 Rope 保留 insightface 的写法。
                ref_lat = np.dot(e.reshape(1, -1), emap)
                ref_lat = ref_lat / np.linalg.norm(ref_lat)
            elif mtype == "alphaface":
                ref_lat = e.reshape(1, -1)
            elif mtype == "hyperswap":
                ref_lat = (e / np.linalg.norm(e)).reshape(1, -1)
            else:
                conv_out = models.run_embedding_converter(e.reshape(1, -1), conv)
                if mtype == "ghost":
                    # FaceFusion: ghost 分支用【未归一化】的转换结果
                    ref_lat = conv_out.reshape(1, -1)
                else:
                    ref_lat = (conv_out / np.linalg.norm(conv_out)).reshape(1, -1)

            emb_diff = float(np.abs(rope_lat - ref_lat).max())

            # --- 推理：用同一份输入喂给模型，比较输出 ---
            dev = "cuda" if torch.cuda.is_available() else "cpu"
            img_t = torch.from_numpy(rope_crop).permute(2, 0, 1).unsqueeze(0).float().to(dev) / 255.0
            lat_t = torch.from_numpy(rope_lat).float().to(dev)
            out = torch.empty((1, 3, size, size), dtype=torch.float32, device=dev).contiguous()
            models.run_swapper(img_t, lat_t, out)
            rope_out = out.squeeze(0).cpu().numpy()

            # 参照输出
            ref_in = torch.from_numpy(ff_crop).float().to(dev)
            ref_lat_t = torch.from_numpy(ref_lat).float().to(dev)
            ref_out_t = torch.empty((1, 3, size, size), dtype=torch.float32, device=dev).contiguous()
            in_names = [i.name for i in session.get_inputs()]
            out_names = [o.name for o in session.get_outputs()]
            feeds = {}
            for n in in_names:
                feeds[n] = ref_in if n == "target" else ref_lat_t
            res = session.run([out_names[0]], {k: v.cpu().numpy() for k, v in feeds.items()})[0]
            if info.get("denormalize"):
                res = (res * np.array(info["std"], np.float32).reshape(1, 3, 1, 1)
                       + np.array(info["mean"], np.float32).reshape(1, 3, 1, 1))
            ref_out = np.clip(res, 0, 1)[0]

            out_diff = float(np.abs(rope_out - ref_out).max())
            rope_mean = float(rope_out.mean())
            ref_mean = float(ref_out.mean())
            status = "OK " if (emb_diff < 2e-3 and out_diff < 2e-2) else "DIFF"
            if status != "OK ":
                ok_all = False
            print(f"[{status}] {name:22s} emb_diff={emb_diff:.3e} out_diff={out_diff:.3e} "
                  f"rope_mean={rope_mean:.4f} ref_mean={ref_mean:.4f} "
                  f"range=[{rope_out.min():.3f},{rope_out.max():.3f}]")
        except Exception as e:
            import traceback
            print(f"[FAIL] {name}: {e!r}")
            traceback.print_exc()
            ok_all = False

    print()
    print("全部一致" if ok_all else "存在差异，见上")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
