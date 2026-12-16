from app.api.v1 import datasets as datasets_api
from app.db import models, session


def _upload_dataset(client) -> dict:
    response = client.post(
        "/api/v1/datasets",
        data={
            "name": "failure transaction fixture",
            "type": "tabular",
            "format": "CSV",
            "description": "Disposable transaction test data",
        },
        files={"file": ("failure.csv", b"value\n1\n2\n", "text/csv")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_analysis_failure_commits_status_and_audit_atomically(client, test_db):
    dataset_data = _upload_dataset(client)
    db = session.TestingSessionLocal()
    try:
        dataset = db.query(models.Dataset).filter_by(id=dataset_data["id"]).one()
        owner = db.query(models.User).filter_by(
            email="test-owner@example.test"
        ).one()

        datasets_api._mark_analysis_failed(db, dataset.id, owner.id)

        db.refresh(dataset)
        assert dataset.status == "Analysis failed"
        assert db.query(models.AuditEvent).filter_by(
            dataset_id=dataset.id,
            user_id=owner.id,
            outcome="failed",
        ).count() == 1
        assert db.query(models.Notification).filter_by(
            dataset_id=dataset.id,
            user_id=owner.id,
            event_type="analysis",
        ).count() == 1
    finally:
        db.close()


def test_analysis_failure_rolls_back_pending_changes_and_falls_back_to_status(
    client, test_db, monkeypatch
):
    dataset_data = _upload_dataset(client)
    db = session.TestingSessionLocal()
    observed = {}
    try:
        dataset = db.query(models.Dataset).filter_by(id=dataset_data["id"]).one()
        owner = db.query(models.User).filter_by(
            email="test-owner@example.test"
        ).one()
        original_name = dataset.name
        dataset.name = "uncommitted analysis mutation"

        def fail_event_before_commit(event_db, **kwargs):
            observer = session.TestingSessionLocal()
            try:
                persisted = observer.query(models.Dataset).filter_by(
                    id=dataset.id
                ).one()
                observed["status_before_event_commit"] = persisted.status
                observed["name_before_event_commit"] = persisted.name
            finally:
                observer.close()
            raise RuntimeError("injected audit persistence failure")

        monkeypatch.setattr(datasets_api, "record_user_event", fail_event_before_commit)

        datasets_api._mark_analysis_failed(db, dataset.id, owner.id)

        db.refresh(dataset)
        assert observed["status_before_event_commit"] != "Analysis failed"
        assert observed["name_before_event_commit"] == original_name
        assert dataset.name == original_name
        assert dataset.status == "Analysis failed"
        assert db.query(models.AuditEvent).filter_by(
            dataset_id=dataset.id,
            user_id=owner.id,
            outcome="failed",
        ).count() == 0
        assert db.query(models.Notification).filter_by(
            dataset_id=dataset.id,
            user_id=owner.id,
            event_type="analysis",
        ).count() == 0
    finally:
        db.close()
