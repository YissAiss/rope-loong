# 模型清单

本项目**不包含任何模型权重**。`models/` 目录下的文件需要你自行获取并放入。

## 一键下载

双击 **`download_models.bat`**，脚本会从上游公开的模型发布页下载下列 **24 个文件**到 `models/`，逐个校验 MD5，已存在的自动跳过，支持断点续传与失败自动重试：

```cmd
download_models.bat                  :: 下载全部
download_models.bat --minimal        :: 只下最少可用的 3 个
download_models.bat --only ghost_1_256.onnx,crossface_ghost.onnx
download_models.bat --list           :: 只看清单，不下载
```

合计约 4.7GB（23 个模型 + 1 个 CLIPSeg 权重），**全部都能自动下载**，不需要手动找文件。

来源分两处：facefusion 官方资源库提供换脸 / 修复 / 检测模型，`Hillobar/Rope` 的 `Sapphire` 发布页提供 `codeformer_fp16`、`occluder`、`faceparser_fp16`、`res50`、`rd64-uni-refined.pth` 以及两个检测器（这两处文件名相同但导出版本不同，脚本取的是与本项目实测一致的那份，MD5 完全对得上）。

## 为什么不分发

1. 全部模型合计约 **4.7GB**，其中 13 个文件超过 GitHub 的 100MB 单文件上限。
2. 多数权重的授权**比本项目代码更严格**，部分明确限定"仅限非商业研究用途"。
   分发权重会违反原作者许可，因此本项目只提供清单与校验值。

## 必需模型

缺了这些软件无法完成最基本的换脸。

| 文件 | 用途 | 大小 | MD5 |
|---|---|---|---|
| `det_10g.onnx` | RetinaFace 人脸检测（默认检测器） | 16.1 MB | `4c10eef5c9e168357a16fdd580fa8371` |
| `w600k_r50.onnx` | ArcFace 人脸识别 / 特征提取 | 166.3 MB | `80248d427976241cbd1343889ed132b3` |
| `inswapper_128.onnx` | 换脸模型（默认，身份保持最好） | 529.6 MB | `e58dc22d193b90bcd3230f4fbe945868` |

## 换脸模型（可任选，放入即出现在选择列表）

| 文件 | 用途 | 大小 | MD5 |
|---|---|---|---|
| `hyperswap_1c_256.onnx` | HyperSwap 1C，256 输入，细节锐利 | 384.1 MB | `6034b5bea381785dda91a090f36438b6` |
| `hyperswap_1a_256.onnx` | HyperSwap 1A，换脸幅度保守 | 384.1 MB | `021a50b5ccb98fc7b4b06c315c3acf44` |
| `hyperswap_1b_256.onnx` | HyperSwap 1B，换脸幅度更保守 | 384.1 MB | `9739e4dac3ea490000ee1b42163d3075` |
| `simswap_256.onnx` | SimSwap，轻量快速 | 210.2 MB | `184fae0dda0209a617d2fc3dd94bfcbb` |
| `crossface_simswap.onnx` | SimSwap 的 embedding 转换器（必须与上一行配套） | 21.1 MB | `c3705c88ff42da3aca92745ab8e4ebce` |
| `ghost_1_256.onnx` | Ghost，换脸自然 | 491.0 MB | `77cf95602fd89727715e16b4d1e786dc` |
| `crossface_ghost.onnx` | Ghost 的 embedding 转换器（配套） | 21.1 MB | `9cd20f2ddd912743427ab77cac7a91f8` |
| `hififace_unofficial_256.onnx` | HiFiFace，五官偏立体 | 194.3 MB | `05d15606abaec9cc61263d34b19df5ba` |
| `crossface_hififace.onnx` | HiFiFace 的 embedding 转换器（配套） | 21.1 MB | `9a77939a4e7783fac9ad6811a8a6e324` |
| `alphaface_256.onnx` | AlphaFace，色彩自然、幅度保守 | 529.9 MB | `8ff698e97dcec2270fffe465715bb77b` |

> SimSwap / Ghost / HiFiFace 使用 112 或 512 对齐模板，需要对应的 `crossface_*.onnx`
> 做 embedding 转换，缺了会报错。只放换脸模型不放转换器是常见踩坑点。

## 人脸修复模型（可选）

| 文件 | 用途 | 大小 | MD5 |
|---|---|---|---|
| `GFPGANv1.4.onnx` | GFPGAN v1.4（默认修复器） | 324.5 MB | `2f9d93ad985a8f45eb6dc32268a4576d` |
| `GPEN-BFR-256.onnx` | GPEN 256 | 72.2 MB | `b9a16c8c1b6c75968238f34351c535c2` |
| `GPEN-BFR-512.onnx` | GPEN 512 | 271.1 MB | `bac8ed4be2ea6b8280693c9b60a1b35b` |
| `codeformer_fp16.onnx` | CodeFormer（fp16） | 179.8 MB | `9d99de16aab874aceebc157ac9dc8552` |

## 遮罩与辅助模型（可选）

| 文件 | 用途 | 大小 | MD5 |
|---|---|---|---|
| `occluder.onnx` | 遮挡遮罩 | 54.7 MB | `314d41b07556c6f91f4a5017f9e1d296` |
| `xseg_3.onnx` | XSeg 遮罩（v1.0.1 新增，界面里叫「XSeg 遮罩」） | 67.1 MB | `70a6e0b1560dc8326a50a6182bd18ff2` |
| `faceparser_fp16.onnx` | 面部解析遮罩 | 25.4 MB | `0611e9fad85f94405872ca0b970e5eb0` |
| `rd64-uni-refined.pth` | CLIPSeg 权重，用于「文本遮罩」 | 4.5 MB | `9f4cc8f00d58b000c31d00f2eacaa1cc` |

## 其它检测器（可选，切换检测模式时才用到）

| 文件 | 用途 | 大小 | MD5 |
|---|---|---|---|
| `scrfd_2.5g_bnkps.onnx` | SCRFD 检测器 | 3.1 MB | `c7fe0590885889c3a0388e396906e042` |
| `yoloface_8n.onnx` | YOLOv8-Face 检测器 | 12.1 MB | `bcd3728be297428848c809ae9fb4b701` |
| `res50.onnx` | ResNet50 人脸识别（备用） | 104.8 MB | `500c55ffe63a24bf043944ad84b2d768` |

## 本项目未使用（可删除）

| 文件 | 说明 | 大小 |
|---|---|---|
| `79999_iter.pth` | 上游遗留的 BiSeNet 面部解析权重，代码中已无引用 | 50.8 MB |
| `2d106det.onnx` | 上游 106 点关键点模型，v1.0.1 起代码中已无引用 | 4.8 MB |
| `epoch_16_best.ckpt` | 上游遗留检查点，代码中已无引用 | 54.8 MB |

## 来源与授权

| 类别 | 上游 | 授权 |
|---|---|---|
| 检测 / 识别 / 关键点 | [InsightFace model zoo](https://github.com/deepinsight/insightface/tree/master/model_zoo) | MIT（代码），权重另有条款 |
| `inswapper_128.onnx` | [InsightFace](https://github.com/deepinsight/insightface) | **仅限非商业研究用途** |
| `GFPGANv1.4.onnx` | [TencentARC/GFPGAN](https://github.com/TencentARC/GFPGAN) | Apache-2.0 |
| `GPEN-BFR-*.onnx` | [yangxy/GPEN](https://github.com/yangxy/GPEN) | Apache-2.0 |
| `codeformer_fp16.onnx` | [sczhou/CodeFormer](https://github.com/sczhou/CodeFormer) | **S-Lab License 1.0，非商业** |
| `rd64-uni-refined.pth` | [timojl/clipseg](https://github.com/timojl/clipseg) | MIT |
| `xseg_3.onnx` | [facefusion/facefusion-assets](https://github.com/facefusion/facefusion-assets)（源自 DeepFaceLab） | 见原始作者 |
| `occluder` / `faceparser_fp16` / `res50` / `rd64-uni-refined.pth` | [Hillobar/Rope](https://github.com/Hillobar/Rope/releases/tag/Sapphire) 的 `Sapphire` 发布页 | 见各模型原始作者 |
| 其余换脸 / 遮罩 / 转换器 | [facefusion/facefusion-assets](https://github.com/facefusion/facefusion-assets) | 见各模型原始作者 |

> 上表按文件命名与来源仓库推断，**仅供参考**。不同权重的授权差异很大，
> 商用前请逐个核对原始作者的许可条款。本项目不对这些权重的授权状态作任何保证。

## 校验下载是否完整

模型动辄几百 MB，下载中断会得到一个能加载但输出错乱的残文件。建议下完就校验：

```powershell
Get-FileHash .\models\inswapper_128.onnx -Algorithm MD5
```

```cmd
certutil -hashfile models\inswapper_128.onnx MD5
```

也可以运行仓库自带的检查脚本，一次性列出缺哪些、哪个大小不对：

> 上游会不定期重新导出权重（**权重相同，只是 ONNX 导出参数不同**，体积几乎不变）。
> 若 `--md5` 报「不符」但文件大小正确，模型可以正常使用，不必重下。

```cmd
env\python.exe scripts\check_env.py
```
