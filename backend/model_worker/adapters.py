"""CPU adapter code for a disposable worker, NOT a loader for the web process.

No user-defined architecture, Python module, transformer, or custom op library
is accepted. Running these libraries still requires OS isolation.
"""
import io
import math
from collections.abc import Mapping

import numpy as np


TYPES = {"float32", "float64", "int32", "int64", "bool"}
MAX_ELEMENTS = 65536


def input_array(payload):
    if not isinstance(payload, dict) or set(payload) != {"dtype", "shape", "values"}:
        raise ValueError("Each input requires dtype, shape and flat values")
    dtype, shape, values = (payload[k] for k in ("dtype", "shape", "values"))
    if dtype not in TYPES or not isinstance(shape, list) or len(shape) > 8 or any(
        type(d) is not int or not 1 <= d <= MAX_ELEMENTS for d in shape
    ):
        raise ValueError("Unsupported tensor dtype or shape")
    if not isinstance(values, list) or len(values) != math.prod(shape) or len(values) > MAX_ELEMENTS:
        raise ValueError("Tensor size does not match declared shape or exceeds limit")
    for v in values:
        if dtype == "bool":
            ok = type(v) is bool
        elif dtype.startswith("int"):
            limits = np.iinfo(dtype)
            ok = type(v) is int and int(limits.min) <= v <= int(limits.max)
        else:
            ok = type(v) in (float, int) and abs(v) <= float(np.finfo(dtype).max)
        if not ok:
            raise ValueError("Value is incompatible with declared dtype")
    return np.array(values, dtype=dtype).reshape(shape)


def normalize(value, budget=None):
    """JSON tree with exact output names, structure, shapes and scalar types."""
    if budget is None:
        budget = [MAX_ELEMENTS]
    if isinstance(value, Mapping):
        if not all(isinstance(k, str) for k in value):
            raise ValueError("Only string output keys supported")
        return {"dict": {k: normalize(value[k], budget) for k in sorted(value)}}
    if isinstance(value, (list, tuple)):
        return {"tuple" if isinstance(value, tuple) else "list": [normalize(v, budget) for v in value]}
    if hasattr(value, "detach"):
        value = value.detach().cpu().numpy()
    arr = np.asarray(value)
    if arr.dtype.kind not in "biuf" or arr.dtype.itemsize > 8 or arr.size > budget[0]:
        raise ValueError("Unsupported or oversized model output")
    budget[0] -= arr.size
    flat = arr.reshape(-1).tolist()
    if arr.dtype.kind == "f":
        flat = [v if math.isfinite(v) else str(v) for v in flat]
    return {"dtype": str(arr.dtype), "shape": list(arr.shape), "values": flat}


class RuntimeAdapter:
    def predict(self, inputs):
        if not isinstance(inputs, dict) or not inputs:
            raise ValueError("Provide a nonempty mapping of named tensors")
        try:
            return self._predict(inputs)
        except ValueError:
            raise
        except Exception:
            # Native errors may contain paths, graph text, or input data.
            raise ValueError("Inference failed: incompatible inputs or unsupported model operation") from None

    def close(self):
        for attr in ("session", "model"):
            if hasattr(self, attr):
                setattr(self, attr, None)


class OnnxAdapter(RuntimeAdapter):
    def __init__(self, artifact):
        import onnxruntime as ort
        options = ort.SessionOptions()
        options.intra_op_num_threads = options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(artifact, options, providers=["CPUExecutionProvider"])
        self.inputs = self.session.get_inputs()
        self.outputs = self.session.get_outputs()
        def spec(arg):
            return {"name": arg.name, "type": arg.type, "shape": arg.shape}
        self.metadata = {"runtime": "onnxruntime", "version": ort.__version__, "provider": "CPUExecutionProvider",
                         "inputs": list(map(spec, self.inputs)), "outputs": list(map(spec, self.outputs))}

    def _predict(self, inputs):
        if set(inputs) != {v.name for v in self.inputs}:
            raise ValueError("Input names do not match ONNX graph")
        result = self.session.run(None, {k: input_array(v) for k, v in inputs.items()})
        return normalize(dict(zip((o.name for o in self.outputs), result, strict=True)))


class TorchAdapter(RuntimeAdapter):
    def __init__(self, artifact, architecture):
        import torch
        if architecture != "linear-f32-v1":
            raise ValueError("Provide a supported architecture: linear-f32-v1")
        state = torch.load(io.BytesIO(artifact), weights_only=True, map_location="cpu")
        if not isinstance(state, dict) or set(state) not in ({"weight"}, {"weight", "bias"}):
            raise ValueError("Expected bare Linear state dictionary")
        if not all(type(v) is torch.Tensor and v.dtype == torch.float32 and v.layout == torch.strided for v in state.values()):
            raise ValueError("Expected dense float32 weights")
        weight = state["weight"]
        if weight.ndim != 2 or min(weight.shape) < 1 or weight.numel() > 4000000:
            raise ValueError("Unsupported linear weight shape")
        out_dim, in_dim = weight.shape
        self.model = torch.nn.Linear(in_dim, out_dim, bias="bias" in state)
        self.model.load_state_dict(state, strict=True)
        self.model.eval()
        self.names = ["input"]
        self.metadata = {"runtime": "torch", "version": str(torch.__version__), "architecture": architecture,
                         "inputs": [{"name": "input", "type": "float32", "shape": ["...", in_dim]}],
                         "outputs": [{"type": "float32", "shape": ["...", out_dim]}]}

    def _predict(self, inputs):
        import torch
        if set(inputs) != set(self.names):
            raise ValueError("Input names do not match model")
        with torch.inference_mode():
            return normalize(self.model(*(torch.from_numpy(input_array(inputs[k])) for k in self.names)))


class ScriptAdapter(TorchAdapter):
    def __init__(self, artifact):
        import torch
        self.model = torch.jit.load(io.BytesIO(artifact), map_location="cpu").eval()
        schema = self.model.forward.schema
        args = schema.arguments[1:]
        if any(str(arg.type) != "Tensor" or arg.kwarg_only for arg in args):
            raise ValueError("Only positional TorchScript tensor arguments supported")
        self.names = [arg.name for arg in args]
        self.metadata = {"runtime": "torch.jit", "version": str(torch.__version__),
                         "inputs": [{"name": name, "type": "Tensor", "shape": None} for name in self.names],
                         "outputs": [str(r.type) for r in schema.returns]}


def load_adapter(fmt, data, architecture=None):
    try:
        if fmt == "ONNX":
            return OnnxAdapter(data)
        if fmt == "PyTorch":
            return TorchAdapter(data, architecture)
        if fmt == "TorchScript":
            return ScriptAdapter(data)
    except ImportError:
        raise RuntimeError("Requested CPU runtime is not installed") from None
    except ValueError:
        raise
    except Exception:
        raise ValueError("Invalid or incompatible model artifact") from None
    raise ValueError("Unsupported model format")
