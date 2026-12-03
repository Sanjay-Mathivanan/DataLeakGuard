"""Pure numeric comparison. Digests and toleranced equality are independent."""
import hashlib
import json
import math

NORMALIZATION_VERSION = "tensor-tree-v1"
FINGERPRINT_VERSION = "sha256-canonical-json-v1"


def validate_output(tree):
    budget = [65536, 256]
    def walk(node, depth):
        budget[1] -= 1
        if depth > 16 or budget[1] < 0 or not isinstance(node, dict):
            raise ValueError("Unsupported output structure")
        if set(node) == {"dtype", "shape", "values"}:
            dtype, shape, values = node["dtype"], node["shape"], node["values"]
            if not isinstance(dtype, str) or dtype not in {"float16", "float32", "float64", "bool", "int8", "int16", "int32", "int64",
                             "uint8", "uint16", "uint32", "uint64"}:
                raise ValueError("Unsupported output dtype")
            if not isinstance(shape, list) or len(shape) > 8 or any(type(d) is not int or d < 0 or d > 65536 for d in shape):
                raise ValueError("Invalid output shape")
            if not isinstance(values, list) or len(values) != math.prod(shape):
                raise ValueError("Output shape/value mismatch")
            budget[0] -= len(values)
            if budget[0] < 0:
                raise ValueError("Output exceeds element limit")
            for v in values:
                if dtype == "bool":
                    ok = type(v) is bool
                elif "int" in dtype:
                    unsigned = dtype.startswith("u")
                    bits = int(dtype[4:] if unsigned else dtype[3:])
                    low, high = (0, 2**bits) if unsigned else (-(2**(bits-1)), 2**(bits-1))
                    ok = type(v) is int and low <= v < high
                else:
                    maximum = {"float16": 65504, "float32": 3.4028234663852886e38, "float64": 1.7976931348623157e308}[dtype]
                    ok = (type(v) in (float, int) and abs(v) <= maximum) or (type(v) is str and v in {"nan", "inf", "-inf"})
                if not ok:
                    raise ValueError("Output value incompatible with dtype")
            return
        if set(node) == {"dict"}:
            children = node["dict"]
            if not isinstance(children, dict) or any(not isinstance(k, str) or len(k) > 128 for k in children):
                raise ValueError("Invalid output names")
            for child in children.values():
                walk(child, depth+1)
        elif set(node) in ({"list"}, {"tuple"}):
            children = next(iter(node.values()))
            if not isinstance(children, list):
                raise ValueError("Invalid sequence output")
            for child in children:
                walk(child, depth+1)
        else:
            raise ValueError("Invalid output schema")
    walk(tree, 0)
    if budget[0] == 65536:
        raise ValueError("Model must return at least one output value")
    return tree


def fingerprint(outputs):
    for output in outputs.values():
        validate_output(output)
    payload = {"normalization": NORMALIZATION_VERSION, "outputs": outputs}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                                     allow_nan=False).encode("ascii")).hexdigest()


def compare(expected, actual, policy):
    validate_output(expected)
    validate_output(actual)
    absolute, relative, distributions = [], [], []
    mismatches, schemas, nonfinite = [], [], []
    discrete = [0, 0]
    def walk(a, b, path):
        if set(a) != set(b):
            schemas.append(path)
            return
        if "dtype" in a:
            if a["dtype"] != b["dtype"] or a["shape"] != b["shape"]:
                schemas.append(path)
                return
            floats = a["dtype"].startswith("float")
            finite_a, finite_b = [], []
            for i, (x, y) in enumerate(zip(a["values"], b["values"], strict=True)):
                if type(x) is str or type(y) is str:
                    nonfinite.append(path)
                    same = policy["nonfinite"] == "equal" and type(x) is str and x == y
                else:
                    diff = abs(x-y)
                    rel = diff / max(abs(x), policy["relative_floor"])
                    # Overflow is represented as unavailable metrics, not NaN/Infinity in JSON.
                    absolute.append(diff)
                    relative.append(rel)
                    finite_a.append(x)
                    finite_b.append(y)
                    same = diff <= policy["absolute"] + policy["relative"] * abs(x) if floats else x == y
                    if not floats:
                        discrete[0] += 1
                        discrete[1] += x != y
                if not same and len(mismatches) < 64:
                    mismatches.append(f"{path}[{i}]")
            if finite_a:
                distributions.append(sum(abs(x-y) for x,y in zip(sorted(finite_a), sorted(finite_b))) / len(finite_a))
        elif "dict" in a:
            if set(a["dict"]) != set(b["dict"]):
                schemas.append(path)
            else:
                for key in sorted(a["dict"]):
                    walk(a["dict"][key], b["dict"][key], path + "/" + key)
        else:
            key = next(iter(a))
            if len(a[key]) != len(b[key]):
                schemas.append(path)
            else:
                for i, (x,y) in enumerate(zip(a[key], b[key])):
                    walk(x,y,f"{path}/{i}")
    walk(expected, actual, "$")
    def safe(value):
        return value if math.isfinite(value) else None
    metrics = {"max_absolute": safe(max(absolute, default=0)), "mean_absolute": safe(sum(absolute)/len(absolute)) if absolute else 0,
               "max_relative": safe(max(relative, default=0)), "mean_relative": safe(sum(relative)/len(relative)) if relative else 0,
               "distribution_distance": safe(max(distributions, default=0)),
               "discrete_change_fraction": discrete[1]/discrete[0] if discrete[0] else None}
    return {"match": not mismatches and not schemas, "schema_changes": schemas[:64], "differences": mismatches,
            "nonfinite_values": bool(nonfinite), "metrics": metrics}


def drift_status(comparisons, thresholds):
    if not thresholds:
        return {"status": "NOT_CONFIGURED", "affected_vector_ids": []}
    affected, warning = [], False
    for vector_id, comparison in comparisons.items():
        if comparison["match"]:
            continue
        if comparison["schema_changes"]:
            affected.append(vector_id)
            continue
        exceeded = False
        for rule in thresholds:
            value = comparison["metrics"][rule["metric"]]
            if value is None:
                warning = True
            elif (value > rule["threshold"] if rule["direction"] == "gt" else value >= rule["threshold"]):
                exceeded = True
        if exceeded:
            affected.append(vector_id)
        else:
            warning = True
    return {"status": "DRIFT_DETECTED" if affected else "WARNING" if warning else "NO_DRIFT_DETECTED",
            "affected_vector_ids": affected}
