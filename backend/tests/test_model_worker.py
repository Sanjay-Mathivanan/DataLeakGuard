"""Real CPU inference on test-created artifacts only. Never open project uploads."""
import io

import pytest

from model_worker.adapters import input_array, load_adapter, normalize


def tensor(values):
    return {"dtype": "float32", "shape": [len(values), 1], "values": values}


def example(fmt):
    if fmt == "ONNX":
        onnx = pytest.importorskip("onnx")
        pytest.importorskip("onnxruntime")
        h = onnx.helper
        spec = lambda name: h.make_tensor_value_info(name, onnx.TensorProto.FLOAT, ["batch", 1])
        graph = h.make_graph([h.make_node("Add", ["x", "x"], ["twice"])],
                             "double", [spec("x")], [spec("twice")])
        model = h.make_model(graph, opset_imports=[h.make_opsetid("", 16)], ir_version=8)
        return model.SerializeToString(), "x"
    torch = pytest.importorskip("torch")
    buf = io.BytesIO()
    if fmt == "TorchScript":
        class Double(torch.nn.Module):
            def forward(self, x):
                return x + x
        torch.jit.save(torch.jit.trace(Double(), torch.ones(2, 1)), buf)
        return buf.getvalue(), "x"
    torch.save({"weight": torch.tensor([[2.]])}, buf)
    return buf.getvalue(), "input"


@pytest.mark.parametrize("fmt", ["ONNX", "PyTorch", "TorchScript"])
def test_real_predictions_and_contract(fmt):
    data, name = example(fmt)
    adapter = load_adapter(fmt, data, "linear-f32-v1")
    assert adapter.metadata["inputs"][0]["name"] == name
    for values in [[2., -1.], [4.5]]:
        actual = adapter.predict({name: tensor(values)})
        if fmt == "ONNX":
            actual = actual["dict"]["twice"]
        assert actual == tensor([2 * v for v in values])
    with pytest.raises(ValueError, match="names"):
        adapter.predict({"wrong": tensor([1.])})
    if fmt != "TorchScript":  # Traced addition legitimately accepts other shapes and integer inputs.
        with pytest.raises(ValueError, match="Inference failed"):
            adapter.predict({name: {"dtype": "float32", "shape": [1, 2], "values": [1, 2]}})
        with pytest.raises(ValueError, match="Inference failed"):
            adapter.predict({name: {**tensor([1]), "dtype": "int32"}})
    adapter.close()


@pytest.mark.parametrize("fmt,package", [("ONNX", "onnxruntime"), ("PyTorch", "torch"), ("TorchScript", "torch")])
def test_invalid_content_is_not_a_loaded_model(fmt, package):
    pytest.importorskip(package)
    with pytest.raises(ValueError):
        load_adapter(fmt, b"not a model file", "linear-f32-v1")


def test_weights_require_declared_architecture():
    with pytest.raises(ValueError, match="architecture"):
        load_adapter("PyTorch", example("PyTorch")[0])


@pytest.mark.parametrize("payload", [
    {"dtype": "int32", "shape": [1], "values": [True]},
    {"dtype": "float32", "shape": [2], "values": [1]},
    {"dtype": "int32", "shape": [], "values": [2**40]},
    {"dtype": "bool", "shape": [1], "values": [1]},
])
def test_bad_tensor(payload):
    with pytest.raises(ValueError):
        input_array(payload)


def test_normalize_nonfinite_and_shape():
    import numpy as np
    result = normalize((np.array([[float("nan"), float("inf")]]), np.array(True)))
    assert result == {"tuple": [{"dtype": "float64", "shape": [1, 2], "values": ["nan", "inf"]},
                                {"dtype": "bool", "shape": [], "values": [True]}]}
