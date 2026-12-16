from datetime import datetime, timezone

import pytest

from app.db import leakage_models, session
from app.services.leakage_detection_service import (
    detect_entity_overlap,
    detect_target_leakage,
    detect_temporal_leakage,
)


def _upload(client, filename: str, csv_content: str) -> dict:
    response = client.post(
        "/api/v1/datasets",
        data={
            "name": "finding timestamp fixture",
            "type": "tabular",
            "format": "CSV",
            "description": "Disposable detector re-detection fixture",
        },
        files={"file": (filename, csv_content.encode("utf-8"), "text/csv")},
    )
    assert response.status_code == 201, response.text
    return response.json()


@pytest.mark.parametrize(
    ("finding_type", "filename", "csv_content", "detect"),
    [
        (
            "entity_overlap",
            "entity.csv",
            (
                "group_ref,fold_marker,value\n"
                "g1,train,a\n"
                "g1,test,b\n"
                "g2,train,c\n"
            ),
            lambda dataset_id, db: detect_entity_overlap(
                dataset_id, db, "group_ref", "fold_marker"
            ),
        ),
        (
            "target_leakage",
            "target.csv",
            (
                "outcome,encoded_outcome,record_ref\n"
                "no,no,record\n"
                "yes,yes,record\n"
                "no,no,record\n"
            ),
            lambda dataset_id, db: detect_target_leakage(
                dataset_id, db, "outcome"
            ),
        ),
        (
            "temporal_leakage",
            "temporal.csv",
            (
                "observed_at,fold_marker,value\n"
                "2025-01-01,train,a\n"
                "2025-01-03,train,b\n"
                "2025-01-02,test,c\n"
            ),
            lambda dataset_id, db: detect_temporal_leakage(
                dataset_id, db, "observed_at", "fold_marker"
            ),
        ),
    ],
)
def test_detector_redetection_preserves_original_finding_created_at(
    client, test_db, finding_type, filename, csv_content, detect
):
    dataset = _upload(client, filename, csv_content)
    db = session.TestingSessionLocal()
    try:
        first = detect(dataset["id"], db)
        matches = [
            item for item in first
            if item["finding_type"] == finding_type
        ]
        assert len(matches) == 1
        finding_id = matches[0]["id"]

        finding = db.query(leakage_models.LeakageFinding).filter_by(
            id=finding_id
        ).one()
        finding.created_at = datetime(2020, 1, 2, 3, 4, 5, tzinfo=timezone.utc)
        db.commit()
        original_created_at = (
            db.query(leakage_models.LeakageFinding)
            .filter_by(id=finding_id)
            .one()
            .created_at
        )

        repeated = detect(dataset["id"], db)
        repeated_matches = [
            item for item in repeated
            if item["finding_type"] == finding_type
        ]
        persisted = db.query(leakage_models.LeakageFinding).filter_by(
            dataset_id=dataset["id"],
            finding_type=finding_type,
        ).all()

        assert len(repeated_matches) == 1
        assert repeated_matches[0]["id"] == finding_id
        assert len(persisted) == 1
        assert persisted[0].created_at == original_created_at
    finally:
        db.close()
