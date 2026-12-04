import os
import sys
import time
import tempfile
import subprocess
import shutil
import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rope.Dicts import DEFAULT_DATA
from rope.VideoManager import VideoManager

W, H, FPS, SECONDS = 320, 240, 30, 2
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
work = tempfile.mkdtemp(prefix="rope_record_")
src = os.path.join(work, "src.mp4")

subprocess.run(
    ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
     "-f", "lavfi", "-i", "testsrc=size=%dx%d:rate=%d:duration=%d" % (W, H, FPS, SECONDS),
     "-pix_fmt", "yuv420p", src],
    creationflags=NO_WINDOW, check=True)

cap = cv2.VideoCapture(src)
total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

vm = VideoManager(None)
vm.capture = cap
vm.video_file = src
vm.target_video = src
vm.fps = FPS
vm.video_frame_total = total
vm.current_frame = 0
vm.is_video_loaded = True
vm.saved_video_path = work
vm.stop_marker = -1
vm.parameters = DEFAULT_DATA.copy()
vm.parameters["ThreadsSlider"] = 4
vm.parameters["RecordTypeTextSel"] = "FFMPEG"
vm.parameters["VideoQualSlider"] = 23
vm.control = {"SwapFacesButton": False, "AudioButton": False}

t0 = time.time()
vm.play_video("record")
guard = 0
while vm.record and guard < total * 30:
    vm.process()
    guard += 1
    time.sleep(0.001)
elapsed = time.time() - t0

outs = [os.path.join(work, f) for f in os.listdir(work)
        if f.endswith(".mp4") and f != "src.mp4" and "_temp" not in f]
assert len(outs) == 1, "录制输出文件数量异常: %r" % outs
out = outs[0]

probe = subprocess.run(
    ["ffprobe", "-v", "error", "-select_streams", "v:0",
     "-show_entries", "stream=width,height,nb_frames,r_frame_rate",
     "-of", "csv=p=0", out],
    creationflags=NO_WINDOW, capture_output=True, text=True)
info = probe.stdout.strip()
parts = info.split(",")
assert int(parts[0]) == W and int(parts[1]) == H, info

cap2 = cv2.VideoCapture(src)
ok1, frame1 = cap2.read()
cap3 = cv2.VideoCapture(out)
ok2, frame2 = cap3.read()
assert ok1 and ok2, "无法读取首帧"
diff = float(np.abs(frame1.astype(np.int16) - frame2.astype(np.int16)).mean())
assert diff < 12.0, "首帧偏差过大: %.2f" % diff
print("集成录制: %d 帧, %s, 首帧平均偏差 %.2f, 耗时 %.2fs" % (total, info, diff, elapsed))


def bench(mode, frames=45):
    path = os.path.join(work, "bench_%s.mp4" % mode)
    args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-an"]
    if mode == "bmp":
        args += ["-r", str(FPS), "-i", "pipe:"]
    else:
        args += ["-f", "rawvideo", "-pixel_format", "rgb24",
                 "-video_size", "%dx%d" % (W, H), "-framerate", str(FPS), "-i", "pipe:0"]
    args += ["-vf", "format=yuvj420p", "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "23", "-r", str(FPS), "-s", "%dx%d" % (W, H), path]
    p = subprocess.Popen(args, stdin=subprocess.PIPE, creationflags=NO_WINDOW)
    image = np.random.randint(0, 255, (H, W, 3), dtype=np.uint8)
    for _ in range(3):
        if mode == "bmp":
            Image.fromarray(image).save(p.stdin, "BMP")
        else:
            p.stdin.write(image.tobytes())
    t = time.time()
    for _ in range(frames):
        if mode == "bmp":
            Image.fromarray(image).save(p.stdin, "BMP")
        else:
            p.stdin.write(image.tobytes())
    dt = (time.time() - t) / frames * 1000
    p.stdin.close()
    p.wait()
    return dt


bmp_ms = bench("bmp")
raw_ms = bench("raw")
print("单帧写入: BMP %.2f ms, RAW %.2f ms, 快 %.1f 倍" % (bmp_ms, raw_ms, bmp_ms / raw_ms))
print("ALL_OK")
shutil.rmtree(work, ignore_errors=True)
