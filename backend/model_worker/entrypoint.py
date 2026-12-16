"""One bounded JSON request per disposable container. Never log model details."""
import base64
import hashlib
import json
import os
import sys

MAX_REQUEST = 142 * 1024 * 1024
MAX_OUTPUT = 2 * 1024 * 1024


def main():
    raw = sys.stdin.buffer.read(MAX_REQUEST + 1)
    if len(raw) > MAX_REQUEST:
        raise ValueError("request_size")
    request = json.loads(raw)
    if request.get("operation") == "fit_linear_v1":
        sys.path.insert(0, "/worker")
        from controlled_fit import fit
        sys.stdout.buffer.write(fit(request))
        return
    data = base64.b64decode(request["artifact"], validate=True)
    if len(data) > 100 * 1024 * 1024 or hashlib.sha256(data).hexdigest() != request["sha256"]:
        raise ValueError("artifact_integrity")
    # Explicit fixed module location under immutable root filesystem.
    sys.path.insert(0, "/worker")
    from adapters import load_adapter
    adapter = load_adapter(request["format"], data, request.get("architecture"))
    results = []
    try:
        for vector in request["vectors"]:
            try:
                output = adapter.predict(vector["inputs"])
                results.append({"id": vector["id"], "status": "PASS", "output": output})
            except Exception:
                results.append({"id": vector["id"], "status": "ERROR", "error": "INPUT_OR_EXECUTION_ERROR"})
        response = {"status": "PASS", "runtime": adapter.metadata, "vectors": results,
                    "artifact_sha256": request["sha256"]}
    finally:
        adapter.close()
    encoded = json.dumps(response, allow_nan=False, separators=(",", ":")).encode()
    if len(encoded) > MAX_OUTPUT:
        raise ValueError("output_size")
    sys.stdout.buffer.write(encoded)


if __name__ == "__main__":
    # Native stdout is untrusted and bounded by the supervisor. Never interpret
    # partial/noisy JSON as success.
    try:
        main()
    except Exception:
        sys.stdout.write('{"status":"ERROR","error":"INVALID_OR_UNSUPPORTED_MODEL"}')
        sys.exit(2)
