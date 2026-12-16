"""Fail-closed Docker supervisor. No model runtime imports, bind mounts or shell."""
import base64
import hashlib
import json
import os
import re
import subprocess
import threading
import time
import uuid
from dataclasses import dataclass

MAX_ARTIFACT = 100 * 1024 * 1024
MAX_OUTPUT = 2 * 1024 * 1024
_slots = threading.BoundedSemaphore(2)


class WorkerError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


@dataclass
class DockerWorker:
    image: str = ""
    timeout: float = 45
    memory: int = 1024 * 1024 * 1024
    pids: int = 64

    def __post_init__(self):
        self.image = self.image or os.environ.get("MODEL_WORKER_IMAGE", "")
        distro = os.environ.get("MODEL_WORKER_WSL_DISTRO")
        self.command = ["wsl.exe", "-d", distro, "--exec", "docker"] if distro else ["docker"]

    def _ctl(self, *args, timeout=15):
        try:
            proc = subprocess.run(self.command + list(args), capture_output=True, timeout=timeout)
        except (OSError, subprocess.TimeoutExpired):
            raise WorkerError("DOCKER_UNAVAILABLE") from None
        if proc.returncode or len(proc.stdout) > MAX_OUTPUT:
            raise WorkerError("DOCKER_CONTROL_FAILED")
        return proc.stdout

    def preflight(self):
        if not re.fullmatch(r"sha256:[a-f0-9]{64}", self.image):
            raise WorkerError("WORKER_NOT_CONFIGURED")
        info = json.loads(self._ctl("info", "--format", "{{json .}}"))
        if info.get("OSType") != "linux" or str(info.get("CgroupVersion")) != "2" or not any(
            "seccomp" in s for s in info.get("SecurityOptions", [])
        ):
            raise WorkerError("ISOLATION_UNSUPPORTED")
        actual = self._ctl("image", "inspect", self.image, "--format", "{{.Id}}").decode().strip()
        if actual != self.image:
            raise WorkerError("UNTRUSTED_IMAGE")

    def create_args(self, name, diagnostic=None):
        args = ["create", "--name", name, "--pull", "never", "--interactive",
                "--network", "none", "--read-only", "--user", "65532:65532",
                "--cap-drop", "ALL", "--security-opt", "no-new-privileges=true",
                "--cpus", "1", "--memory", str(self.memory), "--memory-swap", str(self.memory),
                "--pids-limit", str(self.pids), "--ipc", "none", "--log-driver", "none",
                "--ulimit", "cpu=30:30", "--ulimit", "nofile=128:128",
                "--ulimit", "fsize=16777216:16777216",
                "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=16777216,mode=1777",
                "--env", "OMP_NUM_THREADS=1", "--env", "MKL_NUM_THREADS=1",
                "--env", "OPENBLAS_NUM_THREADS=1"]
        if diagnostic is not None:
            # Only test code supplies this; never reachable through an API schema.
            args += ["--entrypoint", "python"]
        args += [self.image]
        if diagnostic is not None:
            args += ["-I", "-c", diagnostic]
        return args

    def _inspect_controls(self, name):
        record = json.loads(self._ctl("inspect", name))[0]
        h, c = record["HostConfig"], record["Config"]
        valid = (h["NetworkMode"] == "none" and h["ReadonlyRootfs"] and c["User"] == "65532:65532"
                 and h["Memory"] == h["MemorySwap"] == self.memory and h["NanoCpus"] == 1000000000
                 and h["PidsLimit"] == self.pids and h["CapDrop"] == ["ALL"] and not h["Privileged"]
                 and not h.get("Binds") and not record.get("Mounts")
                 and h["LogConfig"]["Type"] == "none" and h["IpcMode"] == "none"
                 and "no-new-privileges=true" in h["SecurityOpt"]
                 and not any("unconfined" in s for s in h["SecurityOpt"])
                 and h["Tmpfs"] == {"/tmp": "rw,noexec,nosuid,nodev,size=16777216,mode=1777"}
                 and {u["Name"]: (u["Soft"], u["Hard"]) for u in h["Ulimits"]} ==
                 {"cpu": (30, 30), "nofile": (128, 128), "fsize": (16777216, 16777216)})
        if not valid:
            raise WorkerError("ISOLATION_MISMATCH")
        return record

    def _execute(self, payload, diagnostic=None):
        if not _slots.acquire(blocking=False):
            raise WorkerError("WORKER_BUSY")
        name = "dlcv-infer-" + uuid.uuid4().hex
        proc = None
        attempted = False
        started = time.monotonic()
        try:
            self.preflight()
            attempted = True
            self._ctl(*self.create_args(name, diagnostic))
            self._inspect_controls(name)  # Verify effective settings before uploaded code runs.
            proc = subprocess.Popen(self.command + ["start", "--attach", "--interactive", name],
                                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            output, overflow = bytearray(), threading.Event()
            def drain(stream, sink, limit):
                try:
                    while chunk := stream.read(65536):
                        if sink is not None:
                            if len(sink) + len(chunk) > limit:
                                overflow.set()
                                break
                            sink.extend(chunk)
                        # stderr is drained and discarded, never logged or returned.
                finally:
                    stream.close()
            readers = [threading.Thread(target=drain, args=(proc.stdout, output, MAX_OUTPUT), daemon=True),
                       threading.Thread(target=drain, args=(proc.stderr, None, 0), daemon=True)]
            def send():
                try:
                    proc.stdin.write(payload)
                    proc.stdin.close()
                except (OSError, ValueError):
                    pass
            for thread in readers:
                thread.start()
            writer = threading.Thread(target=send, daemon=True)
            writer.start()
            deadline = time.monotonic() + self.timeout
            while proc.poll() is None:
                if overflow.is_set():
                    raise WorkerError("OUTPUT_LIMIT")
                if time.monotonic() > deadline:
                    raise WorkerError("TIMEOUT")
                time.sleep(.025)
            for thread in readers:
                thread.join(timeout=2)
            if overflow.is_set():
                raise WorkerError("OUTPUT_LIMIT")
            state = json.loads(self._ctl("inspect", name))[0]["State"]
            if state.get("OOMKilled"):
                raise WorkerError("MEMORY_LIMIT")
            if proc.returncode or state["ExitCode"]:
                raise WorkerError("MODEL_OR_RESOURCE_ERROR")
            return bytes(output), {"image": self.image, "duration_ms": round((time.monotonic()-started)*1000),
                                   "isolation": "docker-cgroup-v2-v1"}
        finally:
            try:
                # The name is generated here, never supplied by a user. No prune,
                # volume removal or cleanup of unrelated containers is performed.
                try:
                    if attempted:
                        self._ctl("rm", "--force", name)
                except WorkerError:
                    # Distinguish absence (preflight/create failed) from an orphan.
                    try:
                        remaining = self._ctl("ps", "-aq", "--filter", f"name=^{name}$").strip()
                    except WorkerError:
                        remaining = b"unknown"
                    if remaining:
                        raise WorkerError("WORKER_CLEANUP_FAILED")
            finally:
                if proc is not None and proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=5)
                _slots.release()

    def predict(self, data, expected_sha256, fmt, vectors, architecture=None):
        if len(data) > MAX_ARTIFACT or hashlib.sha256(data).hexdigest() != expected_sha256:
            raise WorkerError("ARTIFACT_MISMATCH")
        payload = json.dumps({"artifact": base64.b64encode(data).decode("ascii"), "sha256": expected_sha256,
                              "format": fmt, "architecture": architecture, "vectors": vectors},
                             allow_nan=False, separators=(",", ":")).encode()
        output, execution = self._execute(payload)
        try:
            result = json.loads(output)
            if not isinstance(result, dict) or set(result) != {"status", "artifact_sha256", "runtime", "vectors"}:
                raise ValueError()
            if result["status"] != "PASS" or result["artifact_sha256"] != expected_sha256:
                raise ValueError()
            if not isinstance(result["vectors"], list) or [v["id"] for v in result["vectors"]] != [v["id"] for v in vectors]:
                raise ValueError()
            runtime = result["runtime"]
            expected_runtime = {"ONNX": "onnxruntime", "PyTorch": "torch", "TorchScript": "torch.jit"}[fmt]
            if not isinstance(runtime, dict) or runtime.get("runtime") != expected_runtime:
                raise ValueError()
            if not isinstance(runtime.get("version"), str) or len(runtime["version"]) > 128:
                raise ValueError()
            if not all(isinstance(runtime.get(key), list) for key in ("inputs", "outputs")):
                raise ValueError()
            from app.services.model_comparison import validate_output
            for vector in result["vectors"]:
                if vector.get("status") == "PASS" and set(vector) == {"id", "status", "output"}:
                    validate_output(vector["output"])
                elif vector.get("status") == "ERROR" and set(vector) == {"id", "status", "error"}:
                    # Native/model-provided text must not be reflected as an API error.
                    vector["error"] = "INPUT_OR_EXECUTION_ERROR"
                else:
                    raise ValueError()
        except (ValueError, KeyError, TypeError):
            raise WorkerError("INVALID_WORKER_RESPONSE") from None
        return {**result, "execution": execution}

    def discover(self, data, expected_sha256, fmt, architecture=None):
        """Inspect runtime metadata inside the same isolated worker boundary."""
        runtime = self.predict(data, expected_sha256, fmt, [], architecture)["runtime"]
        if len(runtime["inputs"]) > 8 or len(runtime["outputs"]) > 32 or len(json.dumps(runtime)) > 32768:
            raise WorkerError("SIGNATURE_LIMIT")
        return {"signature": runtime}

    def fit_linear(self, request):
        payload = json.dumps({"operation": "fit_linear_v1", **request}, allow_nan=False).encode()
        if len(payload) > 2 * 1024 * 1024:
            raise WorkerError("TRAINING_INPUT_LIMIT")
        raw, execution = self._execute(payload)
        try:
            result = json.loads(raw)
            if (not isinstance(result, dict)
                    or set(result) != {"status", "state", "torch", "numpy"}
                    or not all(isinstance(result.get(key), str) and len(result[key]) <= 128
                               for key in ("torch", "numpy"))
                    or not isinstance(result.get("state"), str) or len(result["state"]) > 100_000):
                raise ValueError()
            data = base64.b64decode(result["state"], validate=True)
            if not 0 < len(data) <= 65536 or result["status"] != "FITTED":
                raise ValueError()
            return data, {"execution": execution, "torch": result["torch"], "numpy": result["numpy"]}
        except (KeyError, TypeError, ValueError):
            raise WorkerError("INVALID_TRAINING_RESPONSE") from None
