"""Actual Linux Docker executions, not mocked isolation."""
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.services.docker_model_worker import DockerWorker, WorkerError
from tests.test_model_worker import example, tensor

pytestmark = pytest.mark.skipif(not os.environ.get("MODEL_WORKER_IMAGE"), reason="Pinned Docker worker image not configured")


def test_effective_os_isolation(monkeypatch):
    monkeypatch.setenv("DLCV_TEST_SECRET", "must-not-leak")
    code = r'''
import os,json,socket,resource,subprocess
from pathlib import Path
r={"uid":os.getuid(),"status":Path("/proc/self/status").read_text(),
   "memory":Path("/sys/fs/cgroup/memory.max").read_text().strip(),
   "cpu":Path("/sys/fs/cgroup/cpu.max").read_text().strip(),
   "pids":Path("/sys/fs/cgroup/pids.max").read_text().strip(),
   "env":dict(os.environ),"cpu_rlimit":resource.getrlimit(resource.RLIMIT_CPU)}
try:
 Path("/worker/cannot-write").write_text("x");r["readonly"]=False
except OSError:r["readonly"]=True
try:
 socket.create_connection(("1.1.1.1",443),timeout=.3);r["network"]=True
except OSError:r["network"]=False
r["interfaces"]=sorted(p.name for p in Path("/sys/class/net").iterdir())
r["host_mounts"]=any(Path(p).exists() for p in ["/var/run/docker.sock","/vault","/host","/app/test.db"])
try:
 # Two files individually below fsize; failure proves aggregate tmpfs limit.
 with open("/tmp/fill","wb") as f:f.write(b"x"*(10*1024*1024))
 with open("/tmp/fill2","wb") as f:f.write(b"x"*(10*1024*1024))
 r["tmp_limited"]=False
except OSError:r["tmp_limited"]=True
Path("/tmp/fill").unlink(missing_ok=True)
Path("/tmp/fill2").unlink(missing_ok=True)
p=Path("/tmp/script");p.write_text("#!/bin/sh\nexit 0");p.chmod(0o755)
try:subprocess.run([str(p)],check=True);r["noexec"]=False
except OSError:r["noexec"]=True
print(json.dumps(r))
'''
    worker = DockerWorker()
    raw, _ = worker._execute(b"", diagnostic=code)
    result = json.loads(raw)
    assert result["uid"] == 65532 and result["readonly"] and not result["network"]
    assert result["interfaces"] == ["lo"]
    assert result["tmp_limited"] and result["noexec"] and not result["host_mounts"]
    assert "DLCV_TEST_SECRET" not in result["env"] and "DATABASE_URL" not in result["env"]
    assert "NoNewPrivs:\t1" in result["status"] and "Seccomp:\t2" in result["status"]
    assert "CapEff:\t0000000000000000" in result["status"]
    assert result["memory"] == str(worker.memory) and result["pids"] == str(worker.pids)
    assert result["cpu"] == "100000 100000" and result["cpu_rlimit"] == [30, 30]


@pytest.mark.parametrize("code,options,error", [
    ("import time;time.sleep(60)", {"timeout": 1}, "TIMEOUT"),
    ("print('x'*(3*1024*1024))", {}, "OUTPUT_LIMIT"),
    ("x=bytearray(200*1024*1024)", {"memory": 64*1024*1024}, "MEMORY_LIMIT"),
])
def test_enforced_limits_and_cleanup(code, options, error):
    worker = DockerWorker(**options)
    before = worker._ctl("ps", "-aq", "--filter", "name=dlcv-infer-")
    with pytest.raises(WorkerError, match=error):
        worker._execute(b"", diagnostic=code)
    assert worker._ctl("ps", "-aq", "--filter", "name=dlcv-infer-") == before


def test_pid_limit():
    raw, _ = DockerWorker(pids=16)._execute(b"", diagnostic=r'''
import subprocess,json
children=[]
try:
 for i in range(30):children.append(subprocess.Popen(["sleep","20"]))
except OSError: pass
finally:
 for child in children:child.terminate()
 for child in children:child.wait()
print(json.dumps(len(children)))
''')
    assert 0 < json.loads(raw) < 16


@pytest.mark.parametrize("fmt", ["ONNX", "PyTorch", "TorchScript"])
def test_real_container_inference(fmt):
    data, name = example(fmt)
    result = DockerWorker().predict(data, hashlib.sha256(data).hexdigest(), fmt,
        [{"id":"fixed", "inputs":{name:tensor([2., -1.])}}], "linear-f32-v1")
    output = result["vectors"][0]["output"]
    if fmt == "ONNX":
        output = output["dict"]["twice"]
    assert output == tensor([4., -2.])
    assert result["runtime"]["runtime"] in {"torch", "torch.jit", "onnxruntime"}


def test_concurrent_workers_are_independent():
    def run(value):
        return json.loads(DockerWorker()._execute(b"", diagnostic=f"print({value})")[0])
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(run, [11, 22])) == [11, 22]


def test_cpu_hard_limit():
    with pytest.raises(WorkerError, match="MODEL_OR_RESOURCE_ERROR"):
        DockerWorker(timeout=40)._execute(b"", diagnostic="while True: pass")


def test_tag_configuration_is_rejected_before_execution():
    with pytest.raises(WorkerError, match="WORKER_NOT_CONFIGURED"):
        DockerWorker(image="dlcv-model-worker:step8")._execute(b"")
