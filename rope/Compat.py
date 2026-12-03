import os
import threading

import numpy as np
import onnxruntime as ort

try:
    import torch
except ImportError:
    torch = None



_lock = threading.Lock()
_cached_providers = None
_cached_options = None
_cached_device = None

APP_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_VERSION = "1.0.1"


def app_path(*parts):
    return os.path.join(APP_ROOT, *parts)


def model_path(filename):
    return os.path.join(APP_ROOT, "models", filename)


def _has_cuda_runtime():
    if torch is None:
        return False
    try:
        return bool(torch.cuda.is_available()) and torch.cuda.device_count() > 0
    except Exception:
        return False


def _cuda_provider_usable():
    available = ort.get_available_providers()
    if "CUDAExecutionProvider" not in available:
        return False
    try:
        opts = ort.SessionOptions()
        opts.log_severity_level = 4
        opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
        probe = ort.InferenceSession(
            _make_probe_model(), opts, providers=["CUDAExecutionProvider"]
        )
        return "CUDAExecutionProvider" in probe.get_providers()
    except Exception:
        return False


def _make_probe_model():
    from onnx import helper, TensorProto

    node = helper.make_node("Add", ["a", "b"], ["c"])
    graph = helper.make_graph(
        [node],
        "probe",
        [
            helper.make_tensor_value_info("a", TensorProto.FLOAT, [1]),
            helper.make_tensor_value_info("b", TensorProto.FLOAT, [1]),
        ],
        [helper.make_tensor_value_info("c", TensorProto.FLOAT, [1])],
    )
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 13)])
    model.ir_version = 8
    return model.SerializeToString()


def get_execution_device():
    global _cached_device
    with _lock:
        if _cached_device is None:
            _cached_device = "cuda:0" if _has_cuda_runtime() else "cpu"
        return _cached_device


def get_providers():
    global _cached_providers, _cached_options
    with _lock:
        if _cached_providers is None:
            cuda_options = {
                "arena_extend_strategy": "kSameAsRequested",
                "cudnn_conv_algo_search": "DEFAULT",
                "do_copy_in_default_stream": True,
            }
            if _cuda_provider_usable():
                _cached_providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]
                _cached_options = [cuda_options, {}]
            else:
                _cached_providers = ["CPUExecutionProvider"]
                _cached_options = [{}]
        return list(_cached_providers), list(_cached_options)


def get_session_options(enable_mem_arena=False):
    opts = ort.SessionOptions()
    opts.log_severity_level = 4
    opts.enable_cpu_mem_arena = enable_mem_arena
    opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    return opts


def create_session(model_path, mem_arena=False):
    providers, provider_options = get_providers()
    return ort.InferenceSession(
        model_path,
        sess_options=get_session_options(mem_arena),
        providers=providers,
        provider_options=provider_options,
    )


def using_cuda():
    providers, _ = get_providers()
    return "CUDAExecutionProvider" in providers



WARP_TEMPLATES = {
    "arcface_112_v1": np.array(
        [
            [0.35473214, 0.45658929],
            [0.64526786, 0.45658929],
            [0.50000000, 0.61154464],
            [0.37913393, 0.77687500],
            [0.62086607, 0.77687500],
        ],
        dtype=np.float32,
    ),
    "arcface_128": np.array(
        [
            [0.36167656, 0.40387734],
            [0.63696719, 0.40235469],
            [0.50019687, 0.56044219],
            [0.38710391, 0.72160547],
            [0.61507734, 0.72034453],
        ],
        dtype=np.float32,
    ),
    "ffhq_512": np.array(
        [
            [0.37691676, 0.46864664],
            [0.62285697, 0.46912813],
            [0.50123859, 0.61331904],
            [0.39308822, 0.72541100],
            [0.61150205, 0.72490465],
        ],
        dtype=np.float32,
    ),
    "mtcnn_512": np.array(
        [
            [0.36562865, 0.46733799],
            [0.63305391, 0.46585885],
            [0.50019127, 0.61942959],
            [0.39032951, 0.77598822],
            [0.61178945, 0.77476328],
        ],
        dtype=np.float32,
    ),
}


def get_warp_template(name):
    return WARP_TEMPLATES.get(name, WARP_TEMPLATES["arcface_128"])



SWAPPER_MODELS = {
    "inswapper_128_fp32": {
        "file": "inswapper_128.onnx",
        "size": 128,
        "type": "inswapper",
        "template": "arcface_128",
        "mean": [0.0, 0.0, 0.0],
        "std": [1.0, 1.0, 1.0],
        "denormalize": False,
        "converter": None,
    },
    "hyperswap_1a": {
        "file": "hyperswap_1a_256.onnx",
        "size": 256,
        "type": "hyperswap",
        "template": "arcface_128",
        "mean": [0.5, 0.5, 0.5],
        "std": [0.5, 0.5, 0.5],
        "denormalize": True,
        "converter": None,
    },
    "hyperswap_1b": {
        "file": "hyperswap_1b_256.onnx",
        "size": 256,
        "type": "hyperswap",
        "template": "arcface_128",
        "mean": [0.5, 0.5, 0.5],
        "std": [0.5, 0.5, 0.5],
        "denormalize": True,
        "converter": None,
    },
    "hyperswap_1c": {
        "file": "hyperswap_1c_256.onnx",
        "size": 256,
        "type": "hyperswap",
        "template": "arcface_128",
        "mean": [0.5, 0.5, 0.5],
        "std": [0.5, 0.5, 0.5],
        "denormalize": True,
        "converter": None,
    },
    "alphaface_256": {
        "file": "alphaface_256.onnx",
        "size": 256,
        "type": "alphaface",
        "template": "arcface_128",
        "mean": [0.0, 0.0, 0.0],
        "std": [1.0, 1.0, 1.0],
        "denormalize": False,
        "converter": None,
    },
    "simswap_256": {
        "file": "simswap_256.onnx",
        "size": 256,
        "type": "simswap",
        "template": "arcface_112_v1",
        "mean": [0.485, 0.456, 0.406],
        "std": [0.229, 0.224, 0.225],
        "denormalize": False,
        "converter": "crossface_simswap.onnx",
    },
    "ghost_1_256": {
        "file": "ghost_1_256.onnx",
        "size": 256,
        "type": "ghost",
        "template": "arcface_112_v1",
        "mean": [0.5, 0.5, 0.5],
        "std": [0.5, 0.5, 0.5],
        "denormalize": True,
        "converter": "crossface_ghost.onnx",
    },
    "hififace_256": {
        "file": "hififace_unofficial_256.onnx",
        "size": 256,
        "type": "hififace",
        "template": "mtcnn_512",
        "mean": [0.5, 0.5, 0.5],
        "std": [0.5, 0.5, 0.5],
        "denormalize": True,
        "converter": "crossface_hififace.onnx",
    },
}

SWAPPER_DISPLAY_NAMES = {
    "inswapper_128_fp32": "inswapper_128 (FP32)",
    "hyperswap_1c": "HyperSwap 1C",
    "simswap_256": "SimSwap 256",
    "ghost_1_256": "Ghost 1 (256)",
    "hififace_256": "HiFiFace 256",
    "alphaface_256": "AlphaFace 256",
    "hyperswap_1a": "HyperSwap 1A",
    "hyperswap_1b": "HyperSwap 1B",
}

SWAPPER_DESCRIPTIONS = {
    "inswapper_128_fp32": "原版 InsightFace 模型，128 输入，速度快、最通用，身份保持最好",
    "hyperswap_1c": "FaceFusion 2025 新模型，256 输入，细节锐利，身份保持接近 inswapper",
    "simswap_256": "轻量 256 模型，速度快，保留原图纹理较多",
    "ghost_1_256": "Apache-2.0 开源模型，256 输入，换脸幅度适中、自然",
    "hififace_256": "256 模型，五官偏立体，适合正脸",
    "alphaface_256": "2026 新模型，色彩自然但换脸幅度偏保守",
    "hyperswap_1a": "FaceFusion 2025 模型，256 输入，风格最保守（换脸幅度小）",
    "hyperswap_1b": "FaceFusion 2025 模型，256 输入，换脸幅度小于 1A",
}

SWAPPER_ORDER = [
    "inswapper_128_fp32",
    "hyperswap_1c",
    "simswap_256",
    "ghost_1_256",
    "hififace_256",
    "alphaface_256",
    "hyperswap_1a",
    "hyperswap_1b",
]


def get_swapper_info(name):
    return SWAPPER_MODELS.get(name, SWAPPER_MODELS["inswapper_128_fp32"])


def get_swapper_display(name):
    return SWAPPER_DISPLAY_NAMES.get(name, name)


def get_swapper_description(name):
    return SWAPPER_DESCRIPTIONS.get(name, "")


SWAPPER_SHORT_NAMES = {
    "inswapper_128_fp32": "inswapper",
    "hyperswap_1c": "Hyper 1C",
    "simswap_256": "SimSwap",
    "ghost_1_256": "Ghost",
    "hififace_256": "HiFiFace",
    "alphaface_256": "AlphaFace",
    "hyperswap_1a": "Hyper 1A",
    "hyperswap_1b": "Hyper 1B",
}


def get_swapper_short_name(name):
    return SWAPPER_SHORT_NAMES.get(name, get_swapper_display(name))


def available_swappers():
    result = []
    for name in SWAPPER_ORDER:
        info = SWAPPER_MODELS.get(name)
        if not info:
            continue
        if not os.path.isfile(model_path(info["file"])):
            continue
        converter = info.get("converter")
        if converter and not os.path.isfile(model_path(converter)):
            continue
        result.append(name)
    return result


def normalize_embedding(embedding):
    e = np.asarray(embedding, dtype=np.float32).reshape(-1)
    norm = np.linalg.norm(e)
    if norm > 0:
        e = e / norm
    return e.astype(np.float32)


def imread_unicode(path, flags=1):
    import cv2
    try:
        data = np.fromfile(path, dtype=np.uint8)
        if data.size == 0:
            return None
        return cv2.imdecode(data, flags)
    except Exception:
        return None
