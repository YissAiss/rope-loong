# 更新记录 / Changelog

本文件记录 Rope-龙（Rope-loong）相对于上游 **Rope-Pearl-00**（`Hillobar/Rope` 的 `Pearl` 标签，2024-05-27，Tk 界面版本的最后一版）的全部改动。

上游的 Opal → Pearl 这条 Tk 线在 2024-05 之后停止更新，代码停留在 torch 2.0.1 + CUDA 11.8 时代。本项目的目标很直接：**让这套代码在 2026 年的新显卡、新驱动、新 Windows 上重新跑起来，并且好用**。

---

## v1.0.0 — 2026-12-04

首个发布版本。相对上游 Pearl-00 的改动如下。

### 1. 能跑了：适配 RTX 50 系与 CUDA 12.8

这是最核心的一条。原版在 RTX 50 系（Blackwell，sm_120）上**看起来能启动，实际没在用显卡**：torch 2.0.1 不认识 sm_120，onnxruntime-gpu 1.16.2 加载 CUDA DLL 失败后静默回落到 CPU，表现为「每秒不到 1 帧、显存却照占」。

| 组件 | 上游 Pearl-00 | 本版本 |
|---|---|---|
| torch | 2.0.1+cu118 | **2.7.1+cu128** |
| torchvision | 0.15.2 | **0.22.1+cu128** |
| onnxruntime-gpu | 1.16.2 | **1.22.0** |
| numpy | 1.23.5 | **1.26.4** |

- 新增 `rope/Compat.py` 执行后端探测层：统一创建 ONNX session、统一 provider 配置；CUDA 不可用时**显式**回落 CPU 并写日志，不再静默降级。
- 启动时打印实际生效的 provider，一眼能看出是不是真的在 GPU 上跑。
- 显存占用查询改用 `torch.cuda.mem_get_info()`，不再每次轮询都启动一个 `nvidia-smi` 进程。

### 2. 换脸模型：1 个 → 8 个

原版只有 `inswapper_128` 的 fp16 一个权重，没有模型选择功能；界面上的「交换分辨率」是分块数，不是模型。

现在可选 8 个，按实测身份保持度从高到低排列：

| 模型 | 输入 | 特点 |
|---|---|---|
| inswapper_128_fp32 | 128 | 原版风格，fp32 精度，默认 |
| HyperSwap 1C | 256 | 细节最好，速度中等 |
| HyperSwap 1A / 1B | 256 | 幅度偏保守（权重特性） |
| SimSwap | 512 | 侧脸与大角度更稳 |
| Ghost | 256 | 轻量，速度快 |
| HiFiFace | 256 | 纹理保留好 |
| AlphaFace | 256 | 幅度偏保守（权重特性） |

- 对齐模板不再写死 `arcface_128`，改为按模型元数据取（`arcface_128` / `arcface_112_v1` / `mtcnn_512`）。
- 输入归一化与输出反归一化按 FaceFusion 官方 `face_swapper/core.py` 实现，逐位对照验证（embedding 差值 0，输出差值 < 5e-6）。
- 移除上游的 `blendswap_256`（需额外源脸图像，效果不稳定）。

### 3. 界面：从「能用」到「看得下去」

- **全量汉化**，字体统一微软雅黑，深色主题；移除界面里的外部链接。
- **Per-Monitor V2 DPI 感知**：2560×1440 / 4K 下文字不再发虚，也不再出现「窗口比屏幕大」。
- **参数面板重排**：行距统一 26px（20px 控件 + 6px 间隙），分组分隔线前后各 16px。原版是 20 / 25 / 30 混搭，观感上松下挤。
- **换脸模型选择改为平铺点选**。原版用 `ttk.Combobox`，弹出列表是独立 toplevel，在自绘滚动面板里会被裁剪、抢不到焦点，点了没反应。现在 8 个模型直接平铺，点名字即生效，面板宽 398px 时自动折两行。
- 主图与图标重绘（水墨金龙主图 + 微软雅黑「龍」字图标）。

### 4. 缺陷修复

- 修复 `VideoManager.clear_mem()` 误删 `Models` 属性导致的 `AttributeError`。
- 修复 `Models.set_swapper()` 弹出错误键名，导致旧 ONNX session 泄漏、显存不释放。
- 修复「释放显存」清理路径整体失效。
- 修复切换模型时的显存泄漏（旧 session 未释放）。
- 修复 DPI 感知开启后，历史窗口几何被按错误单位解释（窗口缩小、右侧面板被裁）。
- 修复最大化状态在重启后丢失（负坐标需还原为 `state('zoomed')`，直接喂 `geometry()` 会变成普通窗口）。
- 修复 GUI 进程调用 `nvidia-smi` / `ffmpeg` / `ffplay` 时反复弹出控制台黑窗——所有子进程统一加 `CREATE_NO_WINDOW`。
- 移除 `Coordinator` 中的 `eval()` 动态求值，改为白名单分派。
- 修复人脸检测选 **Yolov8** 时误调用 Retinaface 会话，直接 `AttributeError` 崩溃（该分支此前完全不可用）。
- 修复标记点参数回退：位于第一个标记之前的帧会误用**最后一个**标记的参数（`bisect` 结果减 1 后为 -1）。
- 修复删除已保存 embedding 时沿用循环残留变量，可能误删最后一条，或在没有选中项时 `NameError`。
- 修复参数存档里含有旧版本已删除的键时，读取参数直接 `KeyError` 崩溃。
- 修复图片读取失败（损坏文件 / 非图片）时 `cv2.cvtColor(None)` 崩溃。
- 修复音频预览时 `ffplay` 输出异常导致的 `IndexError` 与无限等待，以及未播放时点停止触发的 `AttributeError`。
- 修复音轨合成后临时文件不存在时 `os.remove` 抛异常，导致整个录制流程中断。
- 修复「自动换脸」在画面中没有人脸时 `target_faces[0]` 索引越界。
- 修复从任意目录启动时找不到模型与存档：所有模型、`data.json`、`saved_parameters.json`、`merged_embeddings.txt` 的路径改为基于程序目录的绝对路径。
- 选择文件夹对话框点「取消」不再把已保存的路径清空。

### 5. 代码清理

- 删除无调用且已失效的实现：`detect_retinaface2`、`detect_yoloface2`、`run_swap_stg1/2`、`run_align`（共约 400 行）。
- 清理未使用的 import、无效赋值与自赋值语句。

### 6. 工程与分发

- 启动器重写为 `rope-loong.exe`（PyInstaller `--onefile --noconsole`，带图标），找不到环境时弹窗并写 `launcher.log`，不再闪退。
- 新增 `setup.bat`：一键建虚拟环境并安装依赖，装完自动跑自检。
- 新增 `scripts/check_env.py`：检查 Python 版本、CUDA provider、26 个模型是否齐全，`--md5` 可校验权重完整性。
- 新增 `MODELS.md`：全部模型的体积、MD5、来源与授权说明。
- 新增 `NOTICE`：GPL-3.0 要求的修改声明与上游关系。
- 移除全部代码注释与 docstring（约 740 行），再清掉约 400 行无调用代码，源码 6300 → 5100 行。
- 清理上游残留：旧启动器、benchmark 素材、`__pycache__`、一次性脚本。

### 7. 与 Rope-Bronze 的差异

2026-07-11，上游把默认分支切到 `Rope-Bronze`，那是一套**基于 Qt 的完全重写**（PySide6 界面、TensorRT 引擎、PyAV/NVDEC 播放器、OpenGL 零拷贝预览、LAB 色彩匹配、XSeg 遮罩、批处理 256/512），`main` 分支的旧代码已被删除。它与本项目**没有共同代码**，双方补丁无法互相移植。本项目仍以 Pearl 的 Tk 流水线为基础，只做「让它在新硬件上稳定好用」这件事。因此：

- 没有 TensorRT 加速（ORT CUDA 已足够，且免去引擎编译的麻烦）
- 没有 512 输出的批量推理
- 没有 LAB 色彩匹配与 XSeg 遮罩（本版本用的是 CLIPSeg 文本遮罩、遮挡遮罩、面部解析遮罩）
- 不支持 AMD / Intel 显卡，也不支持纯 CPU 运行

---

## 计划中

- 参数预设（按场景保存整套设置，而不是只存上次的值）
- 批量任务队列
- 换脸模型显存占用实测表，方便按显卡选模型

---

## 版本号说明

`v1.0.0` 是本项目自己的版本号，与上游的 `Pearl-00` 无继承关系。上游版本号仅用于标注代码基线。
