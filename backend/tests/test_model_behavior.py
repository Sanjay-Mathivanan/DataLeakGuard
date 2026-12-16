import copy
import hashlib
import io
import json
import os

import pytest
from pydantic import ValidationError

from app.schemas.model_behavior import InferenceRequest, GoldenSetRequest, Tolerance
from app.services.model_comparison import compare, fingerprint, drift_status, validate_output
from app.utils import artifact_storage
from tests.test_model_worker import example, tensor
from tests.test_model_integrity_api import vault, ROOT
from tests.test_authentication import auth_client


POLICY = Tolerance(absolute=0.000001, relative=0.000001).model_dump()
docker = pytest.mark.skipif(not os.environ.get("MODEL_WORKER_IMAGE"), reason="Pinned Docker worker image not configured")


def set_request(fmt, name):
    expected = tensor([4., -2.])
    if fmt == "ONNX":
        expected = {"dict": {"twice": expected}}
    return {"name": "Fixed probes", "version": "v1", "approved": True, "reason": "Approved synthetic probes",
            "architecture": "linear-f32-v1" if fmt == "PyTorch" else None,
            "vectors": [{"id": "probe-a", "inputs": {name: tensor([2., -1.])}, "expected": expected}],
            "tolerance": POLICY, "drift_thresholds": [{"metric": "max_absolute", "threshold": .01, "direction": "gt"}]}


def register(client, fmt, suffix=None):
    data, name = example(fmt)
    extension = suffix or {"ONNX":"onnx","PyTorch":"pth","TorchScript":"torchscript"}[fmt]
    r = client.post(ROOT, data={"name": "real-runtime", "version":"1"},
                    files={"file":("model."+extension, data)})
    assert r.status_code == 201, r.text
    return r.json(), data, set_request(fmt, name)


def make_baseline(client, url, spec):
    vector_set = client.post(url + "/golden-sets", json=spec)
    assert vector_set.status_code == 201, vector_set.text
    r = client.post(url + "/fingerprints", json={"vector_set_id": vector_set.json()["id"],
                    "approved": True, "reason": "Approve actual outputs"})
    assert r.status_code == 200 and r.json()["status"] == "APPROVED", r.text
    return vector_set.json(), r.json()


@docker
@pytest.mark.parametrize("fmt,suffix", [("ONNX","onnx"),("PyTorch","pt"),("PyTorch","pth"),("TorchScript","torchscript")])
def test_registered_upload_complete_workflow(client, vault, fmt, suffix):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.db import session, models
    a, content, spec = register(client, fmt, suffix)
    url = ROOT + "/" + a["id"]
    request = {"architecture": spec["architecture"], "vectors": [{"id": v["id"],"inputs":v["inputs"]} for v in spec["vectors"]]}
    prediction = client.post(url + "/inference", json=request).json()
    assert prediction["data"]["inference"] == "PASS", prediction
    assert prediction["data"]["vectors"][0]["output"] == spec["vectors"][0]["expected"]
    assert prediction["data"]["actual_sha256"] == hashlib.sha256(content).hexdigest()
    vector_set, base = make_baseline(client, url, spec)
    check = client.post(url + "/behavior/verify", json={"baseline_id":base["id"]}).json()
    assert check["status"] == "VERIFIED", check
    assert check["data"]["golden_vectors"] == "PASS" and check["data"]["fingerprint"] == "MATCH"
    assert check["data"]["passed"] == 1 and check["data"]["execution_errors"] == 0
    assert check["data"]["exact_digest_match"] and check["data"]["golden_metrics"]["max_absolute"] == 0
    drift = client.post(url + "/drift", json={"baseline_id":base["id"]}).json()
    assert drift["data"]["drift"]["status"] == "NO_DRIFT_DETECTED"
    history = client.get(url + "/behavior/history").json()
    assert {prediction["id"],vector_set["id"],base["id"],check["id"],drift["id"]} <= {r["id"] for r in history}
    assert next(vault.iterdir()).read_bytes() == content
    # A new engine/session cannot see identity-map-only or in-memory fake history.
    with session.TestingSessionLocal() as db:
        engine = create_engine(db.get_bind().url)
        try:
            with Session(engine) as fresh:
                for record in (vector_set, base, check, drift):
                    assert fresh.get(models.AuditEvent, record["id"]).details == record["data"]
                assert fresh.get(models.ModelArtifact, a["id"]).sha256 == a["sha256"]
        finally:
            engine.dispose()


@docker
def test_mismatch_versions_errors_and_baseline_history(client, vault):
    import torch
    a, content, spec = register(client, "PyTorch")
    url = ROOT + "/" + a["id"]
    _, base = make_baseline(client, url, spec)
    # Reapproval creates a new baseline; it does not overwrite the old one.
    _, second = make_baseline(client, url, spec)
    assert second["id"] != base["id"] and second["data"]["digest"] == base["data"]["digest"]
    assert len(client.get(url + "/fingerprints").json()) == 2
    buf = io.BytesIO()
    torch.save({"weight":torch.tensor([[3.]])},buf)
    new = client.post(ROOT, data={"name":"new-version", "version":"2"}, files={"file":("new.pt",buf.getvalue())}).json()
    request = {"baseline_id":base["id"],"reference_artifact_id":a["id"]}
    drift = client.post(ROOT + "/" + new["id"] + "/drift", json=request).json()
    assert drift["data"]["artifact_integrity"] == "PASS"
    assert drift["status"] == "FAILED" and drift["data"]["fingerprint"] == "MISMATCH"
    assert drift["data"]["drift"] == {"status":"DRIFT_DETECTED","affected_vector_ids":["probe-a"]}
    wrong = copy.deepcopy(spec)
    wrong["vectors"][0]["expected"]["values"] = [99., 99.]
    _, bad_base = make_baseline(client,url,wrong)
    result = client.post(url+"/behavior/verify",json={"baseline_id":bad_base["id"]}).json()
    assert result["data"]["golden_vectors"] == "FAIL" and result["data"]["fingerprint"] == "MATCH"
    bad_input = {"architecture":"linear-f32-v1","vectors":[{"id":"bad","inputs":{"input":{"dtype":"float32","shape":[1,2],"values":[1,2]}}}]}
    error = client.post(url+"/inference",json=bad_input).json()
    assert error["status"] == "ERROR" and error["data"]["vectors"][0]["status"] == "ERROR"
    buf = io.BytesIO()
    torch.save({"weight":torch.tensor([[2., 2.]])},buf)
    incompatible = client.post(ROOT, data={"name":"incompatible"}, files={"file":("wide.pt",buf.getvalue())}).json()
    invalid_check = client.post(ROOT+"/"+incompatible["id"]+"/behavior/verify",json=request).json()
    assert invalid_check["status"] == "ERROR" and invalid_check["data"]["execution_errors"] == 1
    assert invalid_check["data"]["passed"] == 0
    # A same-owner baseline is still unusable on another artifact without an
    # explicit compatible reference selection.
    assert client.post(ROOT+"/"+incompatible["id"]+"/drift",json={"baseline_id":base["id"]}).status_code == 404
    # Hash mismatch is never called drift and never executes uploaded bytes.
    with next(p for p in vault.iterdir() if p.read_bytes() == content).open("wb") as stream:
        stream.write(b"changed fixture only")
    result = client.post(url+"/behavior/verify",json={"baseline_id":base["id"]}).json()
    assert result["status"] == "FAILED" and result["data"]["artifact_integrity"] == "FAIL"
    assert result["data"]["drift"]["status"] == "NOT_CONFIGURED"


def test_tolerance_shape_types_and_nonfinite():
    a, b = tensor([1., 0.]), tensor([1.0000001, 0.])
    assert compare(a,b,POLICY)["match"]
    assert fingerprint({"a":a}) != fingerprint({"a":b})  # Exact digest is not tolerance equality.
    assert not compare(a,{**b,"shape":[1,2]},POLICY)["match"]
    assert not compare(a,{**b,"dtype":"float64"},POLICY)["match"]
    nan = tensor(["nan"])
    assert not compare(nan,nan,POLICY)["match"]
    assert compare(nan,nan,{**POLICY,"nonfinite":"equal"})["match"]
    ints = {"dtype":"int64","shape":[1],"values":[2]}
    assert not compare(ints,{**ints,"values":[3]},{**POLICY,"absolute":100})["match"]
    result = compare(a,b,POLICY)
    assert drift_status({"v":result}, [{"metric":"max_absolute","threshold":0,"direction":"gt"}])["status"] == "NO_DRIFT_DETECTED"
    assert drift_status({"v":result}, [])["status"] == "NOT_CONFIGURED"
    with pytest.raises(ValueError):
        validate_output({"dtype":"float64","shape":[1],"values":[float("nan")]})


@pytest.mark.parametrize("change", ["duplicate_id","bad_dtype","shape","approval","expected","tolerance","unknown_field"])
def test_request_validation(change):
    spec = set_request("PyTorch","input")
    if change == "duplicate_id": spec["vectors"] *= 2
    if change == "bad_dtype": spec["vectors"][0]["inputs"]["input"]["dtype"] = "object"
    if change == "shape": spec["vectors"][0]["inputs"]["input"]["shape"] = [True,2]
    if change == "approval": spec["approved"] = False
    if change == "expected": spec["vectors"][0]["expected"] = {"values":[1]}
    if change == "tolerance": spec["tolerance"] = {**POLICY,"relative":float("inf")}
    if change == "unknown_field": spec["python_code"] = "not allowed"
    with pytest.raises(ValidationError):
        GoldenSetRequest.model_validate(spec)


def test_owner_isolation_without_runtime(client, vault):
    from app.api.identity import get_current_user
    from app.main import app
    from app.db import models, session
    a = client.post(ROOT,data={"name":"owned"},files={"file":("a.pt",b"opaque")}).json()
    url = ROOT + "/" + a["id"]
    set_result = client.post(url+"/golden-sets",json=set_request("PyTorch","input")).json()
    with session.TestingSessionLocal() as db:
        other=models.User(email="behavior-other@example.test",display_name="Other",password_hash="irrelevant")
        db.add(other); db.commit(); db.refresh(other)
        previous=app.dependency_overrides[get_current_user]
        app.dependency_overrides[get_current_user]=lambda:other
        try:
            for suffix in ["/golden-sets","/fingerprints","/behavior/history"]:
                assert client.get(url+suffix).status_code == 404
            assert client.post(url+"/fingerprints",json={"vector_set_id":set_result["id"],"approved":True,"reason":"x"}).status_code == 404
            assert client.post(url+"/inference",json={"architecture":"linear-f32-v1","vectors":[{"id":"v","inputs":{"input":tensor([1])}}]}).status_code == 404
            assert client.post(url+"/golden-sets",json=set_request("PyTorch","input")).status_code == 404
            for route in ("/behavior/verify", "/drift"):
                assert client.post(url+route,json={"baseline_id":"unknown"}).status_code == 404
        finally:
            app.dependency_overrides[get_current_user]=previous


def test_missing_configuration_and_bad_requests(client, vault, monkeypatch):
    from app.services.docker_model_worker import DockerWorker
    a = client.post(ROOT,data={"name":"opaque"},files={"file":("a.pt",b"opaque")}).json()
    url = ROOT+"/"+a["id"]
    monkeypatch.delenv("MODEL_WORKER_IMAGE",raising=False)
    vectors = [{"id":"v","inputs":{"input":tensor([1])}}]
    r = client.post(url+"/inference",json={"architecture":"linear-f32-v1","vectors":vectors})
    assert r.json()["status"] == "PARTIAL" and r.json()["data"]["error"] == "WORKER_NOT_CONFIGURED"
    assert r.json()["data"]["inference"] == "NOT_CONFIGURED"
    assert client.post(url+"/inference",json={"vectors":vectors}).status_code == 422
    assert client.post(url+"/inference",json={"vectors":vectors,"diagnostic":"print(1)"}).status_code == 422
    for route in ("/behavior/verify","/drift"):
        assert client.post(url+route,json={"baseline_id":"missing"}).status_code == 404
    assert client.post(url+"/fingerprints",json={"vector_set_id":"missing","approved":True,"reason":"x"}).status_code == 404
    bad = set_request("PyTorch","input")
    bad["vectors"][0]["expected"]["dtype"] = []
    assert client.post(url+"/golden-sets",json=bad).status_code == 422


@docker
@pytest.mark.parametrize("suffix", ["onnx","pth","torchscript"])
def test_invalid_registered_artifact_rejected_in_worker(client, vault, suffix):
    a = client.post(ROOT,data={"name":"invalid"},files={"file":("bad."+suffix,b"not a model")}).json()
    r=client.post(ROOT+"/"+a["id"]+"/inference",json={
        "architecture":"linear-f32-v1","vectors":[{"id":"v","inputs":{"input":tensor([1])}}]}).json()
    assert r["status"]=="ERROR" and r["data"]["artifact_integrity"]=="PASS"
    assert r["data"]["inference"]=="ERROR" and not r["data"]["vectors"]
    assert "Traceback" not in json.dumps(r) and str(vault) not in json.dumps(r)


@docker
def test_pickle_reducer_never_executed(client, vault):
    import torch
    # If unrestricted pickle loading executed this, it would create a valid state
    # dict and inference would succeed. weights_only must reject the GLOBAL eval.
    class Unsafe:
        def __reduce__(self):
            return eval, ("{'weight':__import__('torch').tensor([[2.]])}",)
    buf=io.BytesIO()
    torch.save(Unsafe(),buf)
    a=client.post(ROOT,data={"name":"unsafe fixture"},files={"file":("unsafe.pt",buf.getvalue())}).json()
    r=client.post(ROOT+"/"+a["id"]+"/inference",json={
        "architecture":"linear-f32-v1","vectors":[{"id":"v","inputs":{"input":tensor([1])}}]}).json()
    assert r["status"]=="ERROR" and r["data"]["inference"]=="ERROR"


@docker
def test_final_transaction_failure_preserves_running_audit_and_artifact(client, vault, monkeypatch):
    from sqlalchemy.orm import Session
    from app.db import session,models
    from app.services.docker_model_worker import DockerWorker
    a,content,spec=register(client,"ONNX")
    original=Session.commit
    commits=0
    def fail_result(self):
        nonlocal commits
        commits+=1
        if commits==2:
            raise RuntimeError("controlled result commit failure")
        return original(self)
    monkeypatch.setattr(Session,"commit",fail_result)
    request={"vectors":[{"id":v["id"],"inputs":v["inputs"]} for v in spec["vectors"]]}
    with pytest.raises(RuntimeError,match="controlled result"):
        client.post(ROOT+"/"+a["id"]+"/inference",json=request)
    assert not DockerWorker()._ctl("ps","-aq","--filter","name=dlcv-infer-").strip()
    assert next(vault.iterdir()).read_bytes()==content
    with session.TestingSessionLocal() as db:
        event=db.query(models.AuditEvent).filter_by(event_type="model_inference").one()
        assert event.outcome=="RUNNING" and event.details["overall"]=="NOT_CHECKED"


def test_initial_transaction_failure_does_not_execute(client,vault,monkeypatch):
    from sqlalchemy.orm import Session
    from app.services.docker_model_worker import DockerWorker
    a=client.post(ROOT,data={"name":"safe"},files={"file":("a.pt",b"opaque")}).json()
    def no_execute(*args,**kwargs):
        pytest.fail("worker ran before audit transaction committed")
    def fail(self):
        raise RuntimeError("controlled initial commit")
    monkeypatch.setattr(DockerWorker,"predict",no_execute)
    monkeypatch.setattr(Session,"commit",fail)
    with pytest.raises(RuntimeError,match="controlled initial"):
        client.post(ROOT+"/"+a["id"]+"/inference",json={
            "architecture":"linear-f32-v1","vectors":[{"id":"v","inputs":{"input":tensor([1])}}]})
    assert next(vault.iterdir()).read_bytes()==b"opaque"


def test_invalid_worker_response_cannot_pass(monkeypatch):
    from app.services.docker_model_worker import DockerWorker,WorkerError
    worker=DockerWorker()
    for output in ({}, {"status":"PASS","artifact_sha256":hashlib.sha256(b"x").hexdigest(),"runtime":{},"vectors":[]}):
        monkeypatch.setattr(worker,"_execute",lambda payload:(json.dumps(output).encode(),{}))
        with pytest.raises(WorkerError,match="INVALID_WORKER_RESPONSE"):
            worker.predict(b"x",hashlib.sha256(b"x").hexdigest(),"ONNX",[])


def test_behavior_routes_require_session_and_csrf(auth_client,vault):
    assert auth_client.post(ROOT+"/unknown/inference",json={"vectors":[]}).status_code==401
    registered=auth_client.post("/api/v1/auth/register",json={
        "email":"behavior-auth@example.test","display_name":"QA","password":"strong-test-password-817"}).json()
    headers={"X-CSRF-Token":registered["csrf_token"]}
    a=auth_client.post(ROOT,headers=headers,data={"name":"owned"},files={"file":("a.pt",b"opaque")}).json()
    url=ROOT+"/"+a["id"]
    for route,payload in [
        ("/inference",{"architecture":"linear-f32-v1","vectors":[{"id":"v","inputs":{"input":tensor([1])}}]}),
        ("/golden-sets",set_request("PyTorch","input")),
        ("/fingerprints",{"vector_set_id":"x","approved":True,"reason":"x"}),
        ("/behavior/verify",{"baseline_id":"x"}),("/drift",{"baseline_id":"x"}),
    ]:
        assert auth_client.post(url+route,json=payload).status_code==403
    assert auth_client.post(url+"/golden-sets",headers=headers,json=set_request("PyTorch","input")).status_code==201


def test_drift_schema_discrete_distribution_and_warning():
    a={"dtype":"int64","shape":[3],"values":[0,1,1]}
    b={**a,"values":[1,0,1]}
    change=compare(a,b,POLICY)
    assert change["metrics"]["discrete_change_fraction"]==pytest.approx(2/3)
    assert change["metrics"]["distribution_distance"]==0  # Same distribution != same predictions.
    assert drift_status({"v":change},[{"metric":"discrete_change_fraction","threshold":0,"direction":"gt"}])["status"]=="DRIFT_DETECTED"
    assert drift_status({"v":change},[{"metric":"max_absolute","threshold":10,"direction":"gt"}])["status"]=="WARNING"
    shape=compare(a,{**a,"shape":[1,3]},POLICY)
    assert drift_status({"v":shape},[{"metric":"max_absolute","threshold":10,"direction":"gt"}])["status"]=="DRIFT_DETECTED"
