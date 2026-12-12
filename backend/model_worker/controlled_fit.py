"""Allowlisted deterministic Linear/Logistic estimator fitting in the worker."""
import base64
import io
import json

import numpy as np
import torch


def fit(request):
    allowed = {"operation", "task", "features", "targets", "seed", "iterations", "learning_rate"}
    if not allowed <= set(request) or set(request) - allowed - {"class_labels"}:
        raise ValueError("invalid configuration")
    x = np.asarray(request["features"], dtype=np.float32)
    y_raw = request["targets"]
    if (x.ndim != 2 or not 1 <= x.shape[0] <= 3000 or not 1 <= x.shape[1] <= 512
            or not np.isfinite(x).all() or not isinstance(y_raw, list) or len(y_raw) != len(x)):
        raise ValueError("invalid training data")
    task = request["task"]
    iterations = request["iterations"]
    seed = request["seed"]
    lr = request["learning_rate"]
    if (task not in {"classification", "regression"} or type(iterations) is not int
            or not 1 <= iterations <= 500 or type(seed) is not int or not 0 <= seed <= 2**31 - 1
            or type(lr) not in (int, float) or not 1e-5 <= lr <= 1):
        raise ValueError("invalid training configuration")
    torch.manual_seed(seed)
    tx = torch.from_numpy(x)
    if task == "classification":
        labels = request.get("class_labels")
        if not isinstance(labels, list) or not 2 <= len(labels) <= 50 or len(set(labels)) != len(labels):
            raise ValueError("invalid labels")
        lookup = {label: index for index, label in enumerate(labels)}
        if any(str(value) not in lookup for value in y_raw):
            raise ValueError("unknown label")
        ty = torch.tensor([lookup[str(value)] for value in y_raw], dtype=torch.long)
        model = torch.nn.Linear(x.shape[1], len(labels))
        loss_fn = torch.nn.CrossEntropyLoss()
    else:
        ty = torch.tensor([float(v) for v in y_raw], dtype=torch.float32).reshape(-1, 1)
        if not torch.isfinite(ty).all():
            raise ValueError("invalid regression targets")
        model = torch.nn.Linear(x.shape[1], 1)
        loss_fn = torch.nn.MSELoss()
    optimizer = torch.optim.SGD(model.parameters(), lr=float(lr))
    model.train()
    for _ in range(iterations):
        optimizer.zero_grad(set_to_none=True)
        loss = loss_fn(model(tx), ty)
        if not torch.isfinite(loss):
            raise ValueError("nonfinite loss")
        loss.backward()
        optimizer.step()
    model.eval()
    state = io.BytesIO()
    torch.save(model.state_dict(), state)
    return json.dumps({
        "status": "FITTED",
        "state": base64.b64encode(state.getvalue()).decode("ascii"),
        "torch": str(torch.__version__), "numpy": np.__version__,
    }, allow_nan=False, separators=(",", ":")).encode()
