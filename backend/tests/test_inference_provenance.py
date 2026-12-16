import base64
import copy
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from app.core.config import settings
from app.db import models, session
from app.services.provenance_signing import canonical_bytes, sha256_json
from tests.test_model_integrity_api import ROOT as ARTIFACTS, upload, vault


PROVENANCE = "/api/v1/provenance"
REQUEST = {
    "dataset_id": None,
    "model_artifact_id": None,
    "vectors": [{"id": "v1", "inputs": {
        "X": {"dtype": "float32", "shape": [1, 2], "values": [1.0, 2.0]},
    }}],
    "preprocessing": {"name": "none"},
    "inference_config": {"mode": "cpu"},
}
OUTPUT = {"dtype": "float32", "shape": [1, 1], "values": [3.0]}


def configure_test_signer(monkeypatch, tmp_path):
    private = Ed25519PrivateKey.generate()
    path = tmp_path / "test-ed25519.pem"
    path.write_bytes(private.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ))
    monkeypatch.setattr(settings, "PROVENANCE_SIGNING_PROVIDER", "local_file")
    monkeypatch.setattr(settings, "PROVENANCE_SIGNING_KEY_ID", "test-key-v1")
    monkeypatch.setattr(settings, "PROVENANCE_SIGNING_KEY_PATH", str(path))
    monkeypatch.setattr(settings, "PROVENANCE_TRUSTED_PUBLIC_KEYS", "{}")


def make_dataset():
    with session.TestingSessionLocal() as db:
        owner = db.query(models.User).first()
        dataset = models.Dataset(
            name="provenance synthetic", type="tabular", format="CSV",
            sample_count=1, feature_count=2, status="ready", owner_user_id=owner.id,
        )
        db.add(dataset)
        db.commit()
        db.refresh(dataset)
        return dataset.id


def test_canonical_json_is_order_independent_and_rejects_nonfinite():
    assert canonical_bytes({"b": 2, "a": 1}) == canonical_bytes({"a": 1, "b": 2})
    assert sha256_json({"b": 2, "a": 1}) == sha256_json({"a": 1, "b": 2})
    with pytest.raises(ValueError):
        canonical_bytes({"x": float("nan")})


def test_nonce_signed_inference_persists_and_verifies(client, vault, monkeypatch, tmp_path):
    configure_test_signer(monkeypatch, tmp_path)
    dataset_id = make_dataset()
    artifact_response = upload(client, "fixture.pt", b"test model snapshot")
    assert artifact_response.status_code == 201
    artifact = artifact_response.json()
    body = {**REQUEST, "dataset_id": dataset_id, "model_artifact_id": artifact["id"],
            "architecture": "linear-f32-v1"}

    def fake_infer(db, registered_artifact, user, vectors, architecture):
        assert registered_artifact.id == artifact["id"]
        assert architecture == "linear-f32-v1"
        return {"id": "inference-run-test", "data": {
            "inference": "PASS", "artifact_integrity": "PASS",
            "actual_sha256": hashlib.sha256(b"test model snapshot").hexdigest(),
            "vectors": [{"id": "v1", "status": "PASS", "output": OUTPUT}],
        }}

    monkeypatch.setattr("app.services.provenance_service.model_behavior_service.infer", fake_infer)
    challenge = client.post(PROVENANCE + "/challenges", json=body)
    assert challenge.status_code == 201, challenge.text
    nonce = challenge.json()["nonce_challenge"]
    signed = client.post(PROVENANCE + "/infer", json={**body, "nonce_challenge": nonce})
    assert signed.status_code == 201, signed.text
    result = signed.json()
    evidence = result["evidence"]
    signed_payload = evidence["signed_payload"]
    assert result["prediction"] == [{"id": "v1", "output": OUTPUT}]
    assert signed_payload["input_sha256"] == sha256_json(body["vectors"])
    assert signed_payload["output_sha256"] == sha256_json([{"id": "v1", "output": OUTPUT}])
    assert signed_payload["artifact_sha256"] == artifact["sha256"]
    assert base64.b64decode(evidence["signature"])
    assert "private" not in json.dumps(evidence).lower()
    checked = client.post(f"{PROVENANCE}/{result['id']}/verify")
    assert checked.status_code == 200, checked.text
    assert {key: checked.json()[key] for key in (
        "record_id", "inference_execution", "artifact_integrity", "signature_validity",
        "replay_protection", "overall",
    )} == {
        "record_id": result["id"], "inference_execution": "INFERENCE_SUCCESS",
        "artifact_integrity": "PASS", "signature_validity": "PASS",
        "replay_protection": "PASS", "overall": "VERIFIED",
    }
    assert checked.json()["verification_event_id"]
    assert len(client.get(f"{PROVENANCE}/{result['id']}/checks").json()) == 1
    private_key = serialization.load_pem_private_key(
        (tmp_path / "test-ed25519.pem").read_bytes(), password=None,
    )
    old_public = base64.b64encode(private_key.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw,
    )).decode("ascii")
    monkeypatch.setattr(settings, "PROVENANCE_SIGNING_KEY_ID", "rotated-key-v2")
    monkeypatch.setattr(settings, "PROVENANCE_TRUSTED_PUBLIC_KEYS",
                        json.dumps({"test-key-v1": old_public}))
    assert client.post(f"{PROVENANCE}/{result['id']}/verify").json()["overall"] == "VERIFIED"
    monkeypatch.setattr(settings, "PROVENANCE_TRUSTED_PUBLIC_KEYS", "{}")
    unknown = client.post(f"{PROVENANCE}/{result['id']}/verify").json()
    assert unknown["signature_validity"] == "ERROR" and unknown["overall"] == "ERROR"
    replay = client.post(PROVENANCE + "/infer", json={**body, "nonce_challenge": nonce})
    assert replay.status_code == 409
    assert replay.json()["detail"]["code"] == "NONCE_REPLAY_REJECTED"
    history = client.get(PROVENANCE).json()
    assert any(record["id"] == result["id"] for record in history)


def test_concurrent_nonce_replay_accepts_at_most_one_inference(client, vault, monkeypatch, tmp_path):
    configure_test_signer(monkeypatch, tmp_path)
    dataset_id = make_dataset()
    artifact = upload(client, "fixture.pt", b"concurrent model snapshot").json()
    body = {
        **REQUEST,
        "dataset_id": dataset_id,
        "model_artifact_id": artifact["id"],
        "architecture": "linear-f32-v1",
    }
    monkeypatch.setattr(
        "app.services.provenance_service.model_behavior_service.infer",
        lambda *args: {
            "id": "concurrent-inference",
            "data": {
                "inference": "PASS",
                "artifact_integrity": "PASS",
                "actual_sha256": artifact["sha256"],
                "vectors": [{"id": "v1", "status": "PASS", "output": OUTPUT}],
            },
        },
    )
    challenge = client.post(PROVENANCE + "/challenges", json=body)
    assert challenge.status_code == 201, challenge.text
    request = {**body, "nonce_challenge": challenge.json()["nonce_challenge"]}

    with ThreadPoolExecutor(max_workers=2) as executor:
        responses = list(executor.map(
            lambda _: client.post(PROVENANCE + "/infer", json=request),
            range(2),
        ))

    statuses = [response.status_code for response in responses]
    assert statuses.count(201) == 1, statuses
    assert statuses.count(409) == 1, statuses
    with session.TestingSessionLocal() as db:
        assert db.query(models.ProvenanceRecord).count() == 1
        challenge_event = db.query(models.AuditEvent).filter_by(
            event_type="provenance_nonce_challenge",
        ).one()
        assert challenge_event.outcome == "CONSUMED"


@pytest.mark.parametrize("field", ["inputs", "outputs", "configuration", "artifact_sha256", "signature"])
def test_tampered_signed_payload_fails_verification(client, vault, monkeypatch, tmp_path, field):
    configure_test_signer(monkeypatch, tmp_path)
    dataset_id = make_dataset()
    artifact = upload(client, "fixture.pt", b"test model snapshot").json()
    body = {**REQUEST, "dataset_id": dataset_id, "model_artifact_id": artifact["id"],
            "architecture": "linear-f32-v1"}

    monkeypatch.setattr("app.services.provenance_service.model_behavior_service.infer",
        lambda *args: {"id": "run", "data": {"inference": "PASS", "artifact_integrity": "PASS",
            "actual_sha256": artifact["sha256"], "vectors": [{"id": "v1", "status": "PASS", "output": OUTPUT}]}})
    nonce = client.post(PROVENANCE + "/challenges", json=body).json()["nonce_challenge"]
    record = client.post(PROVENANCE + "/infer", json={**body, "nonce_challenge": nonce}).json()
    with session.TestingSessionLocal() as db:
        saved = db.get(models.ProvenanceRecord, record["id"])
        evidence = copy.deepcopy(saved.metadata_json)
        payload = evidence["signed_payload"]
        if field == "signature":
            evidence["signature"] = base64.b64encode(b"x" * 64).decode("ascii")
        elif field in {"inputs", "outputs", "configuration"}:
            changed = list(payload[field]) if isinstance(payload[field], list) else dict(payload[field])
            if field == "inputs":
                changed[0]["id"] = "mutated"
            elif field == "outputs":
                changed[0]["output"]["values"] = [99.0]
            else:
                changed["preprocessing"] = {"name": "changed"}
            payload[field] = changed
            evidence["signed_payload"] = payload
        else:
            payload[field] = "0" * 64
            evidence["signed_payload"] = payload
        saved.metadata_json = evidence
        db.commit()
    checked = client.post(f"{PROVENANCE}/{record['id']}/verify")
    assert checked.json()["signature_validity"] == "FAIL"
    assert checked.json()["overall"] == "TAMPERED"


def test_legacy_provenance_is_not_marked_verified(client):
    dataset_id = make_dataset()
    old = client.post(PROVENANCE, json={"dataset_id": dataset_id, "metadata": {"nonce": "user-value"}})
    assert old.status_code == 201
    checked = client.post(f"{PROVENANCE}/{old.json()['id']}/verify")
    assert checked.status_code == 200
    assert checked.json()["signature_validity"] == "LEGACY_METADATA_ONLY"
    assert checked.json()["overall"] == "NOT_VERIFIED"


def test_missing_signing_provider_fails_closed_without_creating_record(client, vault, monkeypatch):
    dataset_id = make_dataset()
    artifact = upload(client, "fixture.pt", b"test model snapshot").json()
    body = {**REQUEST, "dataset_id": dataset_id, "model_artifact_id": artifact["id"],
            "architecture": "linear-f32-v1"}
    monkeypatch.setattr("app.services.provenance_service.model_behavior_service.infer",
        lambda *args: {"id": "run", "data": {"inference": "PASS", "artifact_integrity": "PASS",
            "actual_sha256": artifact["sha256"], "vectors": [{"id": "v1", "status": "PASS", "output": OUTPUT}]}})
    challenge = client.post(PROVENANCE + "/challenges", json=body).json()["nonce_challenge"]
    response = client.post(PROVENANCE + "/infer", json={**body, "nonce_challenge": challenge})
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "PROVENANCE_SIGNING_UNAVAILABLE"
    assert client.get(PROVENANCE).json() == []


def test_nonce_expiry_and_request_binding_are_enforced(client, vault, monkeypatch):
    dataset_id = make_dataset()
    artifact = upload(client, "fixture.pt", b"test model snapshot").json()
    body = {**REQUEST, "dataset_id": dataset_id, "model_artifact_id": artifact["id"],
            "architecture": "linear-f32-v1"}
    changed = copy.deepcopy(body)
    changed["preprocessing"] = {"name": "changed"}
    challenge = client.post(PROVENANCE + "/challenges", json=body)
    assert challenge.status_code == 201
    nonce = challenge.json()["nonce_challenge"]
    mismatch = client.post(PROVENANCE + "/infer", json={**changed, "nonce_challenge": nonce})
    assert mismatch.status_code == 409
    assert mismatch.json()["detail"]["code"] == "NONCE_CHALLENGE_REQUEST_MISMATCH"
    with session.TestingSessionLocal() as db:
        event = db.query(models.AuditEvent).filter_by(event_type="provenance_nonce_challenge").one()
        details = dict(event.details)
        details["expires_at"] = "2000-01-01T00:00:00+00:00"
        event.details = details
        db.commit()
    expired = client.post(PROVENANCE + "/infer", json={**body, "nonce_challenge": nonce})
    assert expired.status_code == 409
    assert expired.json()["detail"]["code"] == "NONCE_CHALLENGE_EXPIRED"


def test_provenance_challenge_rejects_other_owner_dataset_and_artifact(client, vault):
    from app.api.identity import get_current_user
    from app.main import app

    dataset_id = make_dataset()
    artifact = upload(client, "fixture.pt", b"test model snapshot").json()
    with session.TestingSessionLocal() as db:
        other = models.User(email="provenance-other@example.test", display_name="Other", password_hash="test")
        db.add(other)
        db.commit()
        db.refresh(other)
    previous = app.dependency_overrides[get_current_user]
    app.dependency_overrides[get_current_user] = lambda: other
    body = {**REQUEST, "dataset_id": dataset_id, "model_artifact_id": artifact["id"]}
    try:
        assert client.post(PROVENANCE + "/challenges", json=body).status_code == 404
        assert client.post(PROVENANCE + "/infer", json={**body, "nonce_challenge": "x" * 40}).status_code == 404
    finally:
        app.dependency_overrides[get_current_user] = previous


@pytest.mark.skipif(not os.environ.get("MODEL_WORKER_IMAGE"), reason="Pinned Docker worker image not configured")
@pytest.mark.parametrize("fmt,suffix", [("ONNX", "onnx"), ("PyTorch", "pth"), ("TorchScript", "torchscript")])
def test_real_model_worker_provenance(client, vault, monkeypatch, tmp_path, fmt, suffix):
    from tests.test_model_worker import example, tensor
    configure_test_signer(monkeypatch, tmp_path)
    dataset_id = make_dataset()
    content, input_name = example(fmt)
    artifact = client.post(ARTIFACTS, data={"name": "provenance-onnx"},
                           files={"file": (f"provenance.{suffix}", content)}).json()
    body = {
        "dataset_id": dataset_id, "model_artifact_id": artifact["id"],
        "vectors": [{"id": "real", "inputs": {input_name: tensor([2.0, -1.0])}}],
    }
    if fmt == "PyTorch":
        body["architecture"] = "linear-f32-v1"
    challenge = client.post(PROVENANCE + "/challenges", json=body)
    assert challenge.status_code == 201, challenge.text
    result = client.post(PROVENANCE + "/infer",
                         json={**body, "nonce_challenge": challenge.json()["nonce_challenge"]})
    assert result.status_code == 201, result.text
    assert result.json()["evidence"]["signed_payload"]["inference_run_id"]
    assert client.post(f"{PROVENANCE}/{result.json()['id']}/verify").json()["overall"] == "VERIFIED"
