import hashlib

import pytest
from fastapi.testclient import TestClient

from app.api.identity import get_current_user
from app.core.config import settings
from app.db import models, session
from app.main import app
from app.utils import artifact_storage


ROOT = "/api/v1/model-artifacts"


@pytest.fixture
def vault(monkeypatch, tmp_path):
    path = tmp_path / "model-vault"
    monkeypatch.setattr(artifact_storage, "MODEL_DIR", path)
    return path


def upload(client, filename="fixture.pt", data=b"opaque test bytes", **fields):
    return client.post(ROOT, data={"name": "fixture", **fields},
                       files={"file": (filename, data, "application/octet-stream")})


@pytest.mark.parametrize("filename,content,fields,status", [
    ("a.zip", b"data", {}, 415), ("a.pt", b"", {}, 422),
    ("a.onnx", b"d", {"metadata": "9"}, 422), ("a.pt", b"d", {"metadata": "{"}, 400),
    ("a.pth", b"d", {"expected_sha256": "1"*64}, 422),
    ("a.pth", b"d", {"name": "  "}, 422), ("a.onnx", b"d"*(1024**2+1), {}, 413),
], ids=["unsupported", "empty", "metadata-type", "metadata-json", "digest", "name", "size"])
def test_invalid_registration_stores_nothing(client, vault, monkeypatch, filename, content, fields, status):
    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_MB", 1)
    assert upload(client, filename, content, **fields).status_code == status
    assert client.get(ROOT).json() == []
    assert not vault.exists()


def test_hash_history_and_ownership(client, vault):
    response = upload(client)
    assert response.status_code == 201
    a = response.json()
    assert a["created_at"] and a["artifact_integrity"] == "NOT_CHECKED"
    digest = hashlib.sha256(b"opaque test bytes").hexdigest()
    assert digest == a["sha256"]
    path, = vault.iterdir()
    assert path.name != "fixture.pt"
    url = f"{ROOT}/{a['id']}"
    assert client.get(url + "/download").content == path.read_bytes()
    assert client.get(url + "/verify").json()["overall"] == "PARTIAL"
    assert client.get(url + "/checks").json() == []
    passed = client.post(url + "/verify").json()
    assert passed["verified"] and passed["overall"] == "PARTIAL" and passed["inference"] == "NOT_CONFIGURED"
    assert client.get(ROOT).json()[0]["last_checked_at"] == passed["checked_at"]
    path.write_bytes(b"changed test bytes")
    mismatch = client.post(url + "/verify").json()
    assert mismatch["artifact_integrity"] == "FAIL" and mismatch["drift"] == "NOT_CONFIGURED"
    path.rename(vault / "moved-fixture")
    missing = client.post(url + "/verify").json()
    assert missing["artifact_integrity"] == "ERROR" and missing["reason"] == "file_not_found"
    assert client.get(url).json()["last_checked_at"] == missing["checked_at"]
    assert [r["id"] for r in client.get(url + "/checks").json()] == [missing["id"], mismatch["id"], passed["id"]]
    with session.TestingSessionLocal() as db:
        from sqlalchemy import create_engine
        from sqlalchemy.orm import Session
        reopened = create_engine(db.get_bind().url)
        try:
            with Session(reopened) as fresh:
                assert fresh.get(models.ModelArtifact, a["id"]).sha256 == digest
                assert fresh.get(models.AuditEvent, passed["id"]).details["sha256"] == digest
        finally:
            reopened.dispose()
        assert db.query(models.AuditEvent).filter_by(event_type="model_artifact_check").count() == 3
        owner = db.query(models.User).first()
        other = models.User(email="someone-else@example.test", display_name="Other", password_hash=owner.password_hash)
        db.add(other)
        db.commit()
        db.refresh(other)
        previous = app.dependency_overrides[get_current_user]
        try:
            app.dependency_overrides[get_current_user] = lambda: other
            assert client.get(ROOT).json() == []
            for sub in ["", "/download", "/verify", "/checks"]:
                assert client.get(url + sub).status_code == 404
            assert client.post(url + "/verify").status_code == 404
        finally:
            app.dependency_overrides[get_current_user] = previous


def test_anonymous_checks_rejected():
    with TestClient(app) as client:
        assert client.post(ROOT + "/unknown/verify").status_code == 401


def test_failed_registration_commit_removes_only_its_new_file(client, vault, monkeypatch):
    from sqlalchemy.orm import Session

    real_commit = Session.commit
    attempts = 0

    def fail_once(self):
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise RuntimeError("controlled database failure")
        return real_commit(self)

    monkeypatch.setattr(Session, "commit", fail_once)
    with pytest.raises(RuntimeError, match="controlled"):
        upload(client)
    assert attempts == 1
    assert list(vault.iterdir()) == []
    with session.TestingSessionLocal() as db:
        assert db.query(models.ModelArtifact).count() == 0


def test_registration_refresh_failure_preserves_committed_file(client, vault, monkeypatch):
    from sqlalchemy.orm import Session
    original = Session.refresh

    def fail_artifact(self, instance, *args, **kwargs):
        if isinstance(instance, models.ModelArtifact):
            raise RuntimeError("controlled refresh failure")
        return original(self, instance, *args, **kwargs)

    monkeypatch.setattr(Session, "refresh", fail_artifact)
    with pytest.raises(RuntimeError, match="controlled refresh"):
        upload(client)
    path, = vault.iterdir()
    assert path.read_bytes() == b"opaque test bytes"
    with session.TestingSessionLocal() as db:
        artifact = db.query(models.ModelArtifact).one()
        assert artifact.storage_filename == path.name
