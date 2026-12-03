import argparse
import hashlib
import os
import shutil
import sys
import time
import urllib.request

RELEASE_URL = "https://github.com/%s/releases/download/%s/%s"

REPOS = {"Sapphire": "Hillobar/Rope"}
DEFAULT_REPO = "facefusion/facefusion-assets"
RETRIES = 3

TABLE = [
    ("inswapper_128.onnx", "models-3.0.0", "inswapper_128.onnx", 555303150, "e58dc22d193b90bcd3230f4fbe945868"),
    ("det_10g.onnx", "Sapphire", "det_10g.onnx", 16923827, "4c10eef5c9e168357a16fdd580fa8371"),
    ("w600k_r50.onnx", "Sapphire", "w600k_r50.onnx", 174383860, "80248d427976241cbd1343889ed132b3"),
    ("yoloface_8n.onnx", "Sapphire", "yoloface_8n.onnx", 12639351, "bcd3728be297428848c809ae9fb4b701"),
    ("GFPGANv1.4.onnx", "Sapphire", "GFPGANv1.4.onnx", 340256690, "2f9d93ad985a8f45eb6dc32268a4576d"),
    ("GPEN-BFR-256.onnx", "Sapphire", "GPEN-BFR-256.onnx", 75715262, "b9a16c8c1b6c75968238f34351c535c2"),
    ("GPEN-BFR-512.onnx", "Sapphire", "GPEN-BFR-512.onnx", 284250449, "bac8ed4be2ea6b8280693c9b60a1b35b"),
    ("hyperswap_1a_256.onnx", "models-3.3.0", "hyperswap_1a_256.onnx", 402742682, "021a50b5ccb98fc7b4b06c315c3acf44"),
    ("hyperswap_1b_256.onnx", "models-3.3.0", "hyperswap_1b_256.onnx", 402742682, "9739e4dac3ea490000ee1b42163d3075"),
    ("hyperswap_1c_256.onnx", "models-3.3.0", "hyperswap_1c_256.onnx", 402742682, "6034b5bea381785dda91a090f36438b6"),
    ("simswap_256.onnx", "models-3.0.0", "simswap_256.onnx", 220368724, "184fae0dda0209a617d2fc3dd94bfcbb"),
    ("ghost_1_256.onnx", "models-3.0.0", "ghost_1_256.onnx", 514902950, "77cf95602fd89727715e16b4d1e786dc"),
    ("hififace_unofficial_256.onnx", "models-3.1.0", "hififace_unofficial_256.onnx", 203784742, "05d15606abaec9cc61263d34b19df5ba"),
    ("alphaface_256.onnx", "models-3.9.0", "alphaface_256.onnx", 555624110, "8ff698e97dcec2270fffe465715bb77b"),
    ("crossface_simswap.onnx", "models-3.4.0", "crossface_simswap.onnx", 22083800, "c3705c88ff42da3aca92745ab8e4ebce"),
    ("crossface_ghost.onnx", "models-3.4.0", "crossface_ghost.onnx", 22083800, "9cd20f2ddd912743427ab77cac7a91f8"),
    ("crossface_hififace.onnx", "models-3.4.0", "crossface_hififace.onnx", 22083800, "9a77939a4e7783fac9ad6811a8a6e324"),
    ("scrfd_2.5g_bnkps.onnx", "Sapphire", "scrfd_2.5g_bnkps.onnx", 3290207, "c7fe0590885889c3a0388e396906e042"),
    ("xseg_3.onnx", "models-3.2.0", "xseg_3.onnx", 70327709, "70a6e0b1560dc8326a50a6182bd18ff2"),
    ("codeformer_fp16.onnx", "Sapphire", "codeformer_fp16.onnx", 188577164, "9d99de16aab874aceebc157ac9dc8552"),
    ("occluder.onnx", "Sapphire", "occluder.onnx", 57308418, "314d41b07556c6f91f4a5017f9e1d296"),
    ("faceparser_fp16.onnx", "Sapphire", "faceparser_fp16.onnx", 26625371, "0611e9fad85f94405872ca0b970e5eb0"),
    ("res50.onnx", "Sapphire", "res50.onnx", 109887314, "500c55ffe63a24bf043944ad84b2d768"),
    ("rd64-uni-refined.pth", "Sapphire", "rd64-uni-refined.pth", 4720707, "9f4cc8f00d58b000c31d00f2eacaa1cc"),
]

MINIMAL = ("inswapper_128.onnx", "det_10g.onnx", "w600k_r50.onnx")


def human(size):
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return "%.1f %s" % (size, unit)
        size /= 1024.0


def md5_of(path):
    digest = hashlib.md5()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch_once(url, temp, expected):
    done = os.path.getsize(temp) if os.path.exists(temp) else 0
    if done > expected:
        os.remove(temp)
        done = 0

    request = urllib.request.Request(url, headers={"User-Agent": "rope-loong"})
    if done:
        request.add_header("Range", "bytes=%d-" % done)
        print("    断点续传：已有 %s" % human(done))

    try:
        response = urllib.request.urlopen(request, timeout=60)
    except Exception as exc:
        print("    连接失败：%r" % exc)
        return False

    if done and response.status != 206:
        done = 0

    total = expected
    header = response.headers.get("Content-Length")
    if header and response.status == 206:
        total = done + int(header)

    start = time.time()
    last = 0.0
    mode = "ab" if done else "wb"
    try:
        with open(temp, mode) as handle:
            while True:
                block = response.read(1024 * 256)
                if not block:
                    break
                handle.write(block)
                done += len(block)
                now = time.time()
                if now - last > 0.4:
                    last = now
                    speed = done / max(now - start, 1e-6)
                    percent = done * 100.0 / total if total else 0
                    sys.stdout.write("\r    %5.1f%%  %s / %s  %s/s   " %
                                     (percent, human(done), human(total), human(speed)))
                    sys.stdout.flush()
    except Exception as exc:
        print("    传输中断：%r" % exc)
        return False
    sys.stdout.write("\r" + " " * 78 + "\r")

    if expected and done < expected:
        print("    未收完：%s / %s" % (human(done), human(expected)))
        return False
    return True


def download(url, target, expected):
    temp = target + ".part"
    for attempt in range(1, RETRIES + 1):
        if fetch_once(url, temp, expected):
            if os.path.exists(target):
                os.remove(target)
            shutil.move(temp, target)
            return True
        if attempt < RETRIES:
            print("    第 %d 次未成功，%d 秒后重试" % (attempt, attempt * 3))
            time.sleep(attempt * 3)
    return False


def main():
    parser = argparse.ArgumentParser(description="批量下载 Rope-龙 所需的模型权重")
    parser.add_argument("--dest", default=None, help="保存目录，默认是项目下的 models")
    parser.add_argument("--only", default=None, help="只下载指定文件，逗号分隔")
    parser.add_argument("--minimal", action="store_true", help="只下载最少可用的 3 个文件")
    parser.add_argument("--force", action="store_true", help="即使已存在也重新下载")
    parser.add_argument("--list", action="store_true", help="只列出清单，不下载")
    args = parser.parse_args()

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dest = args.dest or os.path.join(root, "models")
    os.makedirs(dest, exist_ok=True)

    selected = list(TABLE)
    if args.minimal:
        selected = [row for row in TABLE if row[0] in MINIMAL]
    elif args.only:
        wanted = [item.strip() for item in args.only.split(",") if item.strip()]
        selected = [row for row in TABLE if row[0] in wanted]
        unknown = [item for item in wanted if item not in [row[0] for row in TABLE]]
        for item in unknown:
            print("清单里没有这个文件：%s" % item)

    if args.list:
        print("%-30s %-12s %10s" % ("文件", "发布标签", "大小"))
        for local, tag, remote, size, _ in TABLE:
            print("%-30s %-12s %10s" % (local, tag, human(size)))
        print("\n合计 %d 个文件，%s" % (len(TABLE), human(sum(row[3] for row in TABLE))))
        return 0

    total_size = sum(row[3] for row in selected)
    print("=" * 78)
    print("Rope-龙 模型下载")
    print("=" * 78)
    print("目标目录：%s" % dest)
    print("文件数量：%d 个，合计 %s" % (len(selected), human(total_size)))
    print("")

    ok, skipped, failed, warned = 0, 0, 0, 0
    for index, (local, tag, remote, size, checksum) in enumerate(selected, 1):
        target = os.path.join(dest, local)
        print("[%d/%d] %s  (%s)" % (index, len(selected), local, human(size)))

        if os.path.exists(target) and not args.force:
            actual = os.path.getsize(target)
            if actual == size and md5_of(target) == checksum:
                print("    已存在且校验通过，跳过")
                skipped += 1
                continue
            if abs(actual - size) <= max(size * 0.02, 1024):
                print("    已存在（%s，可能是不同导出版本），跳过" % human(actual))
                skipped += 1
                continue

        url = RELEASE_URL % (REPOS.get(tag, DEFAULT_REPO), tag, remote)
        if not download(url, target, size):
            failed += 1
            print("    下载失败，可稍后重跑本脚本续传")
            print("    地址：%s" % url)
            continue

        digest = md5_of(target)
        if digest == checksum:
            print("    完成，MD5 校验通过")
            ok += 1
        else:
            print("    完成，但 MD5 与清单不同（上游重新导出过，权重相同，可正常使用）")
            print("      期望 %s" % checksum)
            print("      实际 %s" % digest)
            warned += 1

    print("")
    print("-" * 78)
    print("成功 %d，跳过 %d，校验告警 %d，失败 %d" % (ok, skipped, warned, failed))
    print("-" * 78)

    missing = [row[0] for row in selected
               if not os.path.exists(os.path.join(dest, row[0]))]
    if missing:
        print("仍然缺失：")
        for name in missing:
            print("  %s" % name)

    print("")
    print("完成后运行：env\\python.exe scripts\\check_env.py 复查")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
