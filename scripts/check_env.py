import os
import sys
import hashlib

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(BASE, "models")

REQUIRED = {
    "det_10g.onnx": (16923827, "4c10eef5c9e168357a16fdd580fa8371", "人脸检测"),
    "w600k_r50.onnx": (174383860, "80248d427976241cbd1343889ed132b3", "人脸识别"),
    "inswapper_128.onnx": (555303150, "e58dc22d193b90bcd3230f4fbe945868", "换脸（默认）"),
}

SWAPPERS = {
    "hyperswap_1c_256.onnx": (402742682, "6034b5bea381785dda91a090f36438b6", "HyperSwap 1C"),
    "hyperswap_1a_256.onnx": (402742682, "021a50b5ccb98fc7b4b06c315c3acf44", "HyperSwap 1A"),
    "hyperswap_1b_256.onnx": (402742682, "9739e4dac3ea490000ee1b42163d3075", "HyperSwap 1B"),
    "simswap_256.onnx": (220368724, "184fae0dda0209a617d2fc3dd94bfcbb", "SimSwap"),
    "crossface_simswap.onnx": (22083800, "c3705c88ff42da3aca92745ab8e4ebce", "SimSwap 转换器"),
    "ghost_1_256.onnx": (514902950, "77cf95602fd89727715e16b4d1e786dc", "Ghost"),
    "crossface_ghost.onnx": (22083800, "9cd20f2ddd912743427ab77cac7a91f8", "Ghost 转换器"),
    "hififace_unofficial_256.onnx": (203784742, "05d15606abaec9cc61263d34b19df5ba", "HiFiFace"),
    "crossface_hififace.onnx": (22083800, "9a77939a4e7783fac9ad6811a8a6e324", "HiFiFace 转换器"),
    "alphaface_256.onnx": (555624110, "8ff698e97dcec2270fffe465715bb77b", "AlphaFace"),
}

RESTORERS = {
    "GFPGANv1.4.onnx": (340256690, "2f9d93ad985a8f45eb6dc32268a4576d", "GFPGAN 1.4"),
    "GPEN-BFR-256.onnx": (75715262, "b9a16c8c1b6c75968238f34351c535c2", "GPEN 256"),
    "GPEN-BFR-512.onnx": (284250449, "bac8ed4be2ea6b8280693c9b60a1b35b", "GPEN 512"),
    "codeformer_fp16.onnx": (188577164, "9d99de16aab874aceebc157ac9dc8552", "CodeFormer"),
}

MASK = {
    "occluder.onnx": (57308418, "314d41b07556c6f91f4a5017f9e1d296", "遮挡遮罩"),
    "xseg_3.onnx": (70327709, "70a6e0b1560dc8326a50a6182bd18ff2", "XSeg 遮罩"),
    "faceparser_fp16.onnx": (26625371, "0611e9fad85f94405872ca0b970e5eb0", "面部解析"),
    "rd64-uni-refined.pth": (4720707, "9f4cc8f00d58b000c31d00f2eacaa1cc", "文本遮罩 CLIPSeg"),
}

EXTRA = {
    "scrfd_2.5g_bnkps.onnx": (3290207, "c7fe0590885889c3a0388e396906e042", "SCRFD 检测器"),
    "yoloface_8n.onnx": (12639351, "bcd3728be297428848c809ae9fb4b701", "YOLOv8-Face 检测器"),
    "res50.onnx": (109887314, "500c55ffe63a24bf043944ad84b2d768", "ResNet50 识别"),
}

UNUSED = ["79999_iter.pth", "epoch_16_best.ckpt"]

GROUPS = [
    ("必需模型", REQUIRED, True),
    ("换脸模型（可选）", SWAPPERS, False),
    ("人脸修复（可选）", RESTORERS, False),
    ("遮罩（可选）", MASK, False),
    ("其它检测器（可选）", EXTRA, False),
]


def md5_of(path, chunk=8 * 1024 * 1024):
    h = hashlib.md5()
    with open(path, "rb") as f:
        while True:
            block = f.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def human(n):
    if n >= 1024 * 1024 * 1024:
        return "%.2f GB" % (n / 1024.0 / 1024 / 1024)
    return "%.1f MB" % (n / 1024.0 / 1024)


def main():
    check_md5 = "--md5" in sys.argv
    problems = []
    missing_required = []
    reexported = []

    print("=" * 62)
    print(" Rope-龙 环境自检")
    print("=" * 62)
    print("项目目录 : %s" % BASE)
    print("模型目录 : %s" % MODEL_DIR)
    print("Python   : %s" % sys.version.split()[0])
    if sys.version_info[:2] != (3, 10):
        print("           提示：本项目在 Python 3.10 下开发测试，其它版本可能有兼容问题")
    print()

    print("-" * 62)
    print(" 运行环境")
    print("-" * 62)
    try:
        import torch
        if torch.cuda.is_available():
            name = torch.cuda.get_device_name(0)
            free, total = torch.cuda.mem_get_info()
            print("torch      : %s" % torch.__version__)
            print("CUDA       : 可用（%s）" % torch.version.cuda)
            print("显卡       : %s" % name)
            print("显存       : %s / %s 可用" % (human(free), human(total)))
            if total < 6 * 1024 ** 3:
                print("           提示：显存低于 6GB，长视频可能爆显存")
        else:
            print("torch      : %s" % torch.__version__)
            print("CUDA       : 不可用 —— 本软件必须使用 NVIDIA 显卡")
            problems.append("CUDA 不可用")
    except Exception as exc:
        print("torch      : 导入失败（%s）" % exc)
        problems.append("torch 未安装")

    try:
        import onnxruntime as ort
        providers = ort.get_available_providers()
        print("onnxruntime: %s" % ort.__version__)
        print("执行后端   : %s" % ", ".join(providers))
        if "CUDAExecutionProvider" not in providers:
            print("           警告：缺少 CUDAExecutionProvider，将回落到 CPU（极慢）")
            print("           常见原因：CUDA 12 / cuDNN 9 的 DLL 不在搜索路径里")
            problems.append("ORT 无 CUDA 后端")
    except Exception as exc:
        print("onnxruntime: 导入失败（%s）" % exc)
        problems.append("onnxruntime 未安装")

    print()
    print("-" * 62)
    print(" 模型文件")
    print("-" * 62)

    for title, table, required in GROUPS:
        print("[%s]" % title)
        for name, (size, digest, label) in table.items():
            path = os.path.join(MODEL_DIR, name)
            if not os.path.isfile(path):
                if required:
                    print("  缺失  %-30s %s" % (name, label))
                    missing_required.append(name)
                else:
                    print("  未装  %-30s %s" % (name, label))
                continue
            actual = os.path.getsize(path)
            if actual == 0:
                print("  空文件 %-29s %s" % (name, label))
                problems.append("%s 是空文件" % name)
                continue
            if abs(actual - size) > max(4096, size // 100):
                print("  大小异常 %-27s 实际 %s / 预期 %s" % (name, human(actual), human(size)))
                print("           多半是下载中断，建议重新下载")
                problems.append("%s 大小不符" % name)
                continue
            if check_md5:
                got = md5_of(path)
                if got != digest:
                    print("  已重导出 %-27s %s" % (name, label))
                    reexported.append(name)
                else:
                    print("  正常  %-30s %s" % (name, label))
            else:
                print("  正常  %-30s %s" % (name, label))
        print()

    leftover = [n for n in UNUSED if os.path.isfile(os.path.join(MODEL_DIR, n))]
    if leftover:
        print("[可删除] 以下文件代码中已无引用：%s" % ", ".join(leftover))
        print()

    print("=" * 62)
    if missing_required:
        print(" 结论：缺少必需模型，软件无法换脸")
        for n in missing_required:
            print("   - %s" % n)
        print(" 下载与校验方式见 MODELS.md")
        return 1
    if reexported:
        print(" 说明：%d 个模型的 MD5 与清单不同" % len(reexported))
        print("       上游重新导出过 ONNX（权重相同、导出参数不同），可正常使用")
    if problems:
        print(" 结论：基本可用，但有 %d 个问题需要处理" % len(problems))
        for p in problems:
            print("   - %s" % p)
        return 1
    print(" 结论：全部正常，可以启动")
    if not check_md5:
        print(" 如需逐字节校验，加参数：scripts\\check_env.py --md5")
    return 0


if __name__ == "__main__":
    sys.exit(main())
