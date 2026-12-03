![Rope-龙](rope/media/splash.png)

# Rope-龙 / Rope-loong

**本地离线运行的 AI 视频 / 图片换脸工具**，Windows 桌面程序，全部计算在本机显卡完成，不联网、不上传素材。

> **代码基线**：本仓库基于 [`Hillobar/Rope`](https://github.com/Hillobar/Rope) 的 **`Pearl` 标签**（Rope-Pearl-00，2024-05-27，上游 Tk 界面版本的最后一版）开发，**不是**从零重写，也**不是**上游 2026-07 转向的 Qt 重写版 `Rope-Bronze`。上游的 Opal → Pearl 这条 Tk 线在 2024-05 之后停更，本项目在该基线上继续维护。
>
> 按 GNU GPL v3.0 发布，改动清单见 [NOTICE](NOTICE)，逐条更新记录见 [CHANGELOG.md](CHANGELOG.md)。

> 本仓库**不包含模型权重**（约 4.7GB，且授权条款各异）。双击 `download_models.bat` 可一键下载，详见 [MODELS.md](MODELS.md)。

---

## 界面

![主界面](docs/screenshots/main.png)

右侧参数面板（换脸模型在面板底部，8 个模型平铺点选，点名字即生效）：

![参数面板](docs/screenshots/panel.png)

---

## 特性

- **8 种换脸模型**：inswapper、HyperSwap 1A/1B/1C、SimSwap、Ghost、HiFiFace、AlphaFace，按实测身份保持度排序，界面内一键切换
- **4 种人脸修复**：GFPGAN 1.4、GPEN 256 / 512、CodeFormer，可与换脸串联
- **遮罩系统**：文本遮罩（CLIPSeg）、XSeg 遮罩、遮挡遮罩、面部解析遮罩
- **LAB 色彩匹配**：换脸结果自动对齐原图的肤色、色温与亮度分布，强度可调（v1.0.1 新增）
- **视频与图片**：视频逐帧处理并保留音轨，图片批量处理
- **中文界面**：全量汉化，微软雅黑，深色主题
- **高 DPI 清晰**：Per-Monitor V2 DPI 感知，2K / 4K 下文字不发虚；参数面板按字体实测值布局，换分辨率、换缩放下文字都不会被裁切（v1.0.2）
- **离线运行**：无任何网络请求，素材不出本机

## 系统要求

| 项目 | 要求 |
|---|---|
| 操作系统 | Windows 10 / 11 x64 |
| 显卡 | NVIDIA，显存 **6GB 以上**（1080p 视频建议 8GB+） |
| 驱动 | NVIDIA 驱动支持 CUDA 12.x |
| Python | **3.10**（仅首次安装依赖时需要，之后用内置环境） |
| 磁盘 | 约 25GB（依赖约 19GB + 模型约 4.7GB） |

不支持 AMD / Intel 显卡，也不支持纯 CPU 运行——所有模型都是 CUDA 版本。

---

## 快速开始

### 1. 安装 Python 3.10

从 [python.org](https://www.python.org/downloads/) 下载 Python 3.10 x64 安装包，安装时**勾选 "Add python.exe to PATH"**。

> 只有这一步需要系统 Python，之后所有依赖都装在项目自带的 `env\` 里，不会污染系统环境。

### 2. 安装依赖

双击 **`setup.bat`**。它会自动创建虚拟环境 `env\` 并安装 `requirements.txt` 里的全部依赖（装完 `env\` 约 19GB，视网速需要较长时间）。

装完会自动跑一次环境自检。也可以随时手动运行：

```cmd
env\python.exe scripts\check_env.py
```

### 3. 准备 CUDA / cuDNN 运行库

`onnxruntime-gpu` 的 pip 包**不含** CUDA 和 cuDNN 的 DLL，缺了会静默回落到 CPU（速度慢几十倍）。两种做法任选：

**做法 A（简单）** 从 [CUDA Toolkit 12.x](https://developer.nvidia.com/cuda-downloads) 与 [cuDNN 9](https://developer.nvidia.com/cudnn) 中提取以下 DLL，复制到 `env\` 目录（与 `python.exe` 同级）：

```
cudart64_12.dll
cublas64_12.dll
cublasLt64_12.dll
cudnn64_9.dll
```

**做法 B** 完整安装 CUDA Toolkit 12.x + cuDNN 9，并确保它们的 `bin` 目录在系统 `PATH` 里。

验证是否生效：

```cmd
env\python.exe -c "import onnxruntime; print(onnxruntime.get_available_providers())"
```

输出里必须出现 `CUDAExecutionProvider`，否则回去检查 DLL 位置。

### 4. 下载模型

**推荐：双击 `download_models.bat`**，自动下载 24 个文件到 `models\`，逐个校验 MD5，已存在的跳过，断点续传，网络抖动自动重试：

```cmd
download_models.bat              :: 全部（约 4.7GB）
download_models.bat --minimal    :: 只下最少可用的 3 个
download_models.bat --list       :: 只看清单
```

手动下载的话，按 [MODELS.md](MODELS.md) 的清单放进 `models\`。最少需要这 3 个才能换脸：

```
det_10g.onnx
w600k_r50.onnx
inswapper_128.onnx
```

下完建议校验一次，避免下载中断导致的残文件：

```cmd
env\python.exe scripts\check_env.py --md5
```

### 5. 启动

双击 **`rope-loong.exe`**，或者双击 **`run.bat`**（跑源码版，改过代码后用它）。命令行等价于：

```cmd
env\pythonw.exe Rope.py
```

`run.bat debug` 会用带控制台的 `python.exe` 前台运行，出错时 traceback 直接打在窗口里，排查问题用这个。

首次启动会生成 `data.json` 记录窗口位置和上次用的文件夹，下次自动恢复。

---

## 使用流程

1. 点「选择视频文件夹」/「选择源人脸文件夹」/「选择保存文件夹」设定三个目录
2. 左侧选中要处理的视频或图片
3. 右侧参数面板调设置：
   - **换脸模型** 在面板最底部，8 个模型平铺显示，点名字即切换
   - **交换分辨率** 决定输出清晰度，256 比 128 慢但更清楚
   - **人脸修复** 建议开 GFPGAN，能显著改善换脸后的五官
4. 点「开始处理」，进度条走完后到保存目录取结果

视频处理速度取决于显卡、输出分辨率和所选模型。建议先用一段 5~10 秒的短片段试跑，确认速度和效果后再处理长视频。

---

## 项目结构

```
Rope-龙/
├─ rope-loong.exe         启动器（PyInstaller 打包）
├─ Rope.py                程序入口
├─ launcher.py            启动器源码
├─ run.bat                源码版启动脚本（run.bat debug 可看控制台）
├─ setup.bat              一键安装依赖
├─ download_models.bat    一键下载模型
├─ requirements.txt
├─ MODELS.md              模型清单与校验值
├─ CHANGELOG.md           相对上游的逐条更新记录
├─ NOTICE                 上游关系与改动声明
├─ rope/
│  ├─ GUI.py              主界面与布局
│  ├─ GUIElements.py      自定义控件
│  ├─ Models.py           全部 ONNX 推理
│  ├─ VideoManager.py     换脸 / 修复 / 遮罩流水线
│  ├─ Coordinator.py      主循环与动作队列
│  ├─ Compat.py           模型注册表、对齐模板、归一化参数
│  ├─ Theme.py            DPI 感知与字体
│  ├─ Styles.py           深色样式
│  ├─ Dicts.py            界面文案
│  ├─ media/              主图与图标
│  └─ external/           CLIPSeg 等第三方代码
├─ models/                模型权重（自行下载，不入库）
├─ scripts/
│  ├─ check_env.py        环境与模型自检
│  └─ download_models.py  模型下载脚本
├─ docs/screenshots/
├─ inpic/  invideo/  out/ 素材与输出目录
└─ _dev_tools/            开发期验证脚本
```

## 常见问题

**双击 exe 没反应，或闪一下就消失**
`rope-loong.exe` 只是个启动器，它去找 `env\python.exe` 跑 `Rope.py`。缺环境会弹错误框并写 `launcher.log`。先看这个日志，再跑 `setup.bat`。

**右上角 VRAM 条一直是空的 / 显示 0**
说明没拿到显卡信息。跑 `scripts\check_env.py` 看 CUDA 是否可用。

**处理速度极慢（每秒不到 1 帧）**
十有八九是 `CUDAExecutionProvider` 没生效，ORT 在跑 CPU。见上面「准备 CUDA / cuDNN 运行库」。

**提示显存不足 / 程序崩溃**
降低「交换分辨率」（256 → 128），或关掉人脸修复，或减少同时加载的模型。切换模型时旧模型的显存会自动释放。

**中文显示成方块**
系统缺少微软雅黑。这是 Windows 自带字体，一般不会缺；若确实缺失，可在 `rope/Theme.py` 里改字体名。

**换了台显示器后窗口变小、面板被裁**
删掉 `data.json` 重启，会重新按当前屏幕生成。

## 与上游的关系

本项目 fork 自 [`Hillobar/Rope`](https://github.com/Hillobar/Rope) 的 **`Pearl` 标签**（Rope-Pearl-00，2024-05-27），不是从零重写。原始版权归上游作者，本项目同样以 GPL-3.0 发布。

上游的 Tk 界面版本（`Opal` → `Pearl`）在 2024-05 之后停止更新。2026-07-11，上游把默认分支切到 `Rope-Bronze`，那是一套**基于 Qt 的完全重写**（PySide6 + TensorRT 引擎 + PyAV/NVDEC 播放器 + OpenGL 零拷贝预览），`main` 分支的旧代码已被删除，与本项目**没有共同代码**，补丁无法互相移植。本项目留在 Pearl 的 Tk 基线上，专注解决「在 2026 年的新显卡和新系统上稳定运行」这件事：

- 依赖升级到 torch 2.7.1+cu128 / onnxruntime-gpu 1.22.0，原生支持 RTX 50 系
- 换脸模型从 1 个扩充到 8 个，预处理按 FaceFusion 参考实现逐位对齐
- 新增 LAB 色彩匹配（对齐原图肤色色温）与 XSeg 遮罩（剔除压在脸上的头发、手）
- 全量汉化、Per-Monitor V2 DPI 感知、参数面板重排、模型选择改为平铺点选
- 修复多处显存泄漏与清理路径缺陷，消除控制台黑窗
- 提供 `setup.bat`（装依赖）与 `download_models.bat`（24 个权重一键下载 + MD5 校验），上游需要用户自己凑模型

逐条记录见 [CHANGELOG.md](CHANGELOG.md)，GPL 要求的修改声明见 [NOTICE](NOTICE)。

## 免责声明

本软件仅供**学习研究**与**个人创作**使用。

- 不得用于制作、传播侵犯他人肖像权、名誉权的内容
- 不得用于伪造他人身份、诈骗、敲诈或任何违法用途
- 使用他人肖像前必须取得本人明确授权
- 在中国境内发布深度合成内容，须遵守《互联网信息服务深度合成管理规定》，对生成内容作显著标识

软件按 GPL-3.0 "AS IS" 提供，不附带任何担保。**使用本软件产生的一切后果由使用者自行承担。**

## 许可证

代码：[GNU General Public License v3.0](LICENSE)

模型权重：版权归各自作者，**不在本许可证覆盖范围内**，详见 [MODELS.md](MODELS.md)。

---

## English

**Rope-loong** is a local, offline AI face-swap tool for Windows, built on **Rope-Pearl** (tag `Pearl`, 2024-05-27, the last Tk-GUI release of [Hillobar/Rope](https://github.com/Hillobar/Rope)) and released under GPL-3.0.

- 8 swapper models, 4 face restorers, CLIP-based text masking
- Video (with audio preserved) and image processing
- Chinese UI, per-monitor V2 DPI aware, dark theme
- **No network access** — everything runs on your local GPU

**Requirements:** Windows 10/11 x64, NVIDIA GPU with 6GB+ VRAM, Python 3.10 (setup only).

**Quick start:**

```cmd
setup.bat                    :: create venv and install dependencies
env\python.exe scripts\check_env.py   :: verify CUDA and models
rope-loong.exe                  :: launch
run.bat                      :: launch from source (run.bat debug for console)
```

Model weights are **not** included — see [MODELS.md](MODELS.md) for the file list, MD5 checksums and licensing notes.

This project is a derivative work of Rope-Pearl. Upstream's 2026-07 `Rope-Bronze` branch is an independent Qt rewrite with no shared code, so patches cannot be ported between the two. See [NOTICE](NOTICE) for the full list of changes.

**Disclaimer:** For research and personal creative use only. Do not use it to create or distribute non-consensual or defamatory content. You are solely responsible for how you use this software.
