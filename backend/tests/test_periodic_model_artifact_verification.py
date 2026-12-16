import hashlib
from datetime import datetime

from app.db import models, session
from scripts import verify_model_artifacts as artifact_verification


def _add_artifact(db, owner_id, *, storage_name, expected_digest, metadata=None):
    artifact = models.ModelArtifact(
        owner_user_id=owner_id,
        name=f"fixture-{storage_name}",
        storage_filename=storage_name,
        original_filename=storage_name,
        sha256=expected_digest,
        size_bytes=1,
        metadata_json=metadata,
    )
    db.add(artifact)
    db.commit()
    db.refresh(artifact)
    return artifact


def test_artifact_verification_dry_run_and_persisted_success_are_repeatable(
    test_db, tmp_path, monkeypatch
):
    content = b"synthetic-model-artifact"
    artifact_path = tmp_path / "model.bin"
    artifact_path.write_bytes(content)
    db = session.TestingSessionLocal()
    try:
        owner = db.query(models.User).filter_by(
            email="test-owner@example.test"
        ).one()
        artifact = _add_artifact(
            db,
            owner.id,
            storage_name="model.bin",
            expected_digest=hashlib.sha256(content).hexdigest(),
            metadata={"existing_metadata": "preserved"},
        )
        monkeypatch.setattr(
            artifact_verification,
            "get_model_path",
            lambda storage_name: artifact_path,
        )

        dry_verified, dry_failed, dry_issues = (
            artifact_verification.verify_model_artifacts(db, dry_run=True)
        )
        db.refresh(artifact)
        assert (dry_verified, dry_failed, dry_issues) == (1, 0, [])
        assert artifact.metadata_json == {"existing_metadata": "preserved"}

        first = artifact_verification.verify_model_artifacts(db, dry_run=False)
        db.refresh(artifact)
        first_metadata = dict(artifact.metadata_json)
        assert first[:2] == (1, 0)
        assert first_metadata["verification_status"] == "verified"
        assert first_metadata["existing_metadata"] == "preserved"
        datetime.fromisoformat(first_metadata["last_verified_at"])

        second = artifact_verification.verify_model_artifacts(db, dry_run=False)
        db.refresh(artifact)
        assert second[:2] == (1, 0)
        assert artifact.metadata_json["verification_status"] == "verified"
        assert artifact.metadata_json["existing_metadata"] == "preserved"
        assert artifact_path.read_bytes() == content
    finally:
        db.close()


def test_periodic_verification_records_missing_corrupt_and_inaccessible_results(
    test_db, tmp_path, monkeypatch
):
    corrupt_path = tmp_path / "corrupt.bin"
    original_content = b"do-not-modify-artifact"
    corrupt_path.write_bytes(original_content)
    inaccessible_path = tmp_path / "inaccessible"
    inaccessible_path.mkdir()
    missing_path = tmp_path / "missing.bin"

    db = session.TestingSessionLocal()
    try:
        owner = db.query(models.User).filter_by(
            email="test-owner@example.test"
        ).one()
        corrupt = _add_artifact(
            db,
            owner.id,
            storage_name="corrupt.bin",
            expected_digest="0" * 64,
            metadata=["legacy-metadata-shape"],
        )
        missing = _add_artifact(
            db,
            owner.id,
            storage_name="missing.bin",
            expected_digest="1" * 64,
        )
        inaccessible = _add_artifact(
            db,
            owner.id,
            storage_name="inaccessible",
            expected_digest="2" * 64,
        )
        paths = {
            "corrupt.bin": corrupt_path,
            "missing.bin": missing_path,
            "inaccessible": inaccessible_path,
        }
        monkeypatch.setattr(
            artifact_verification,
            "get_model_path",
            lambda storage_name: paths[storage_name],
        )

        verified, failed, issues = artifact_verification.verify_model_artifacts(
            db,
            dry_run=False,
            fix=True,
        )

        assert verified == 0
        assert failed == 3
        assert {issue["issue"] for issue in issues} == {
            "hash_mismatch",
            "file_not_found",
            "error",
        }
        for artifact, expected_issue in (
            (corrupt, "hash_mismatch"),
            (missing, "file_not_found"),
            (inaccessible, "verification_error"),
        ):
            db.refresh(artifact)
            assert artifact.metadata_json["verification_status"] == "failed"
            assert artifact.metadata_json["verification_issue"] == expected_issue
            datetime.fromisoformat(artifact.metadata_json["last_verified_at"])
        assert corrupt.metadata_json["actual_sha256"] == hashlib.sha256(
            original_content
        ).hexdigest()
        assert corrupt_path.read_bytes() == original_content

        repeated = artifact_verification.verify_model_artifacts(
            db,
            dry_run=False,
            fix=True,
        )
        assert repeated[:2] == (0, 3)
        assert corrupt_path.read_bytes() == original_content
    finally:
        db.close()
