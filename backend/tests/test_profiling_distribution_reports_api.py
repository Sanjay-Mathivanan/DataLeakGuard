import csv
import hashlib
import io
import json
from datetime import datetime, timezone

import numpy as np

from app.db import models, session
from app.utils.file_storage import ORIGINAL_DIR


def test_distribution_comparison_history_is_empty_paginated_and_owner_scoped(client):
    dataset = _upload_partitioned_dataset(client)
    empty = client.get("/api/v1/distribution-comparisons")
    assert empty.status_code == 200
    assert empty.json() == []

    db = session.TestingSessionLocal()
    try:
        owner = db.query(models.User).filter_by(email="test-owner@example.test").one()
        foreign_owner = models.User(
            email="comparison-history-private@example.test",
            display_name="Private comparison owner",
            password_hash="test-only",
        )
        db.add(foreign_owner)
        db.flush()
        rows = [
            models.DistributionComparison(
                id=f"comparison-{index}",
                owner_user_id=owner.id,
                reference_dataset_id=dataset["id"],
                comparison_dataset_id=dataset["id"],
                metrics_json={
                    "measurement": {
                        "kind": "numeric",
                        "psi": float(index) / 10,
                        "missing_delta": 0.0,
                    }
                },
                created_at=datetime(2026, 1, index + 1, tzinfo=timezone.utc),
            )
            for index in range(3)
        ]
        rows.append(
            models.DistributionComparison(
                id="comparison-private",
                owner_user_id=foreign_owner.id,
                reference_dataset_id=dataset["id"],
                comparison_dataset_id=dataset["id"],
                metrics_json={
                    "legacy_category": {
                        "kind": "categorical",
                        "distribution_delta": 0.25,
                        "missing_delta": None,
                    }
                },
                created_at=datetime(2026, 1, 4, tzinfo=timezone.utc),
            )
        )
        db.add_all(rows)
        db.commit()
    finally:
        db.close()

    first_page = client.get("/api/v1/distribution-comparisons?limit=2&skip=0")
    assert first_page.status_code == 200, first_page.text
    assert [row["id"] for row in first_page.json()] == [
        "comparison-2",
        "comparison-1",
    ]
    assert first_page.json()[0]["metrics"]["measurement"]["psi"] == 0.2
    second_page = client.get("/api/v1/distribution-comparisons?limit=2&skip=2")
    assert second_page.status_code == 200, second_page.text
    assert [row["id"] for row in second_page.json()] == ["comparison-0"]
    assert all(row["id"] != "comparison-private" for row in first_page.json() + second_page.json())
    assert client.get("/api/v1/distribution-comparisons?limit=0").status_code == 422
    assert client.get("/api/v1/distribution-comparisons?skip=-1").status_code == 422


def _upload_partitioned_dataset(client):
    response = client.post(
        "/api/v1/datasets",
        data={
            "name": "Partitioned API fixture",
            "type": "tabular",
            "format": "CSV",
            "description": "Disposable profiling, distribution, and report fixture",
        },
        files={
            "file": (
                "partitioned.csv",
                (
                    b"measurement,category,target_label,fold_marker\n"
                    b"1.0,north,ready,development\n"
                    b"2.0,north,ready,development\n"
                    b"3.0,south,review,holdout\n"
                    b"4.0,south,review,holdout\n"
                ),
                "text/csv",
            )
        },
    )
    assert response.status_code == 201, response.text
    dataset = response.json()
    db = session.TestingSessionLocal()
    try:
        persisted = db.query(models.Dataset).filter_by(id=dataset["id"]).one()
        profile = dict(persisted.profile or {})
        profile["analysis_columns"] = {
            "target_column": "target_label",
            "split_column": "fold_marker",
        }
        profile["split_strategy"] = {"strategy": "existing"}
        persisted.profile = profile
        db.add(persisted)
        db.commit()
    finally:
        db.close()
    return dataset


def test_cross_dataset_distribution_api_persists_source_provenance_and_rejects_unqualified_scopes(
    client,
):
    def upload(name, filename, content):
        response = client.post(
            "/api/v1/datasets",
            data={
                "name": name,
                "type": "tabular",
                "format": "CSV",
                "description": "Disposable distribution comparison fixture",
            },
            files={"file": (filename, content, "text/csv")},
        )
        assert response.status_code == 201, response.text
        return response.json()

    reference = upload(
        "Reference fixture",
        "reference.csv",
        b"measurement,segment,reference_only\n0,north,a\n1,north,b\n2,south,a\n3,south,b\n",
    )
    comparison = upload(
        "Comparison fixture",
        "comparison.csv",
        b"measurement,segment,comparison_only\n0,north,x\n1,north,x\n2,north,x\n3,south,x\n",
    )

    created = client.post(
        "/api/v1/distribution-comparisons",
        json={
            "reference_dataset_id": reference["id"],
            "comparison_dataset_id": comparison["id"],
        },
    )
    assert created.status_code == 201, created.text
    payload = created.json()
    assert payload["metrics"]["measurement"]["psi"] == 0.0
    assert payload["metrics"]["segment"]["distribution_delta"] == 0.25
    assert payload["metrics"]["reference_only"]["status"] == "not_comparable"
    assert payload["metrics"]["comparison_only"]["psi"] is None
    assert payload["provenance"]["status"] == "verified_when_measured"
    assert payload["provenance"]["reference_source_sha256"] == reference["file_sha256"]
    assert payload["provenance"]["comparison_source_sha256"] == comparison["file_sha256"]
    assert payload["provenance"]["reference_population_size"] == 4
    assert payload["provenance"]["comparison_population_size"] == 4

    history = client.get("/api/v1/distribution-comparisons?limit=10")
    assert history.status_code == 200
    persisted = next(item for item in history.json() if item["id"] == payload["id"])
    assert persisted["metrics"] == payload["metrics"]
    assert persisted["provenance"] == payload["provenance"]

    shifted_reference_csv = "measurement,segment\n" + "".join(
        f"{value},{'A' if value <= 50 else 'B'}\n"
        for value in range(1, 101)
    )
    shifted_comparison_csv = "measurement,segment\n" + "".join(
        f"{value},{'A' if index < 80 else 'B'}\n"
        for index, value in enumerate(range(101, 201))
    )
    shifted_reference = upload(
        "Shifted reference fixture", "shifted-reference.csv",
        shifted_reference_csv.encode("utf-8"),
    )
    shifted_comparison = upload(
        "Shifted comparison fixture", "shifted-comparison.csv",
        shifted_comparison_csv.encode("utf-8"),
    )
    shifted_response = client.post(
        "/api/v1/distribution-comparisons",
        json={
            "reference_dataset_id": shifted_reference["id"],
            "comparison_dataset_id": shifted_comparison["id"],
        },
    )
    assert shifted_response.status_code == 201, shifted_response.text
    shifted_payload = shifted_response.json()
    assert np.isclose(
        shifted_payload["metrics"]["measurement"]["psi"],
        20.638652528476545,
        rtol=0,
        atol=1e-12,
    )
    assert np.isclose(
        shifted_payload["metrics"]["segment"]["distribution_delta"],
        0.3,
        rtol=0,
        atol=1e-15,
    )
    shifted_history = client.get("/api/v1/distribution-comparisons?limit=10")
    persisted_shift = next(
        item for item in shifted_history.json() if item["id"] == shifted_payload["id"]
    )
    assert persisted_shift["metrics"] == shifted_payload["metrics"]
    assert persisted_shift["provenance"] == shifted_payload["provenance"]

    same_dataset = client.post(
        "/api/v1/distribution-comparisons",
        json={
            "reference_dataset_id": reference["id"],
            "comparison_dataset_id": reference["id"],
        },
    )
    assert same_dataset.status_code == 422

    missing_selection = client.post(
        "/api/v1/distribution-comparisons",
        json={"reference_dataset_id": reference["id"]},
    )
    assert missing_selection.status_code == 422
    nonexistent_selection = client.post(
        "/api/v1/distribution-comparisons",
        json={
            "reference_dataset_id": "nonexistent-reference-fixture",
            "comparison_dataset_id": comparison["id"],
        },
    )
    assert nonexistent_selection.status_code == 404
    assert "traceback" not in nonexistent_selection.text.lower()

    db = session.TestingSessionLocal()
    try:
        foreign_owner = models.User(
            email="distribution-cross-owner@example.test",
            display_name="Foreign comparison owner",
            password_hash="test-only",
        )
        db.add(foreign_owner)
        db.flush()
        db.add(models.Dataset(
            id="private-distribution-dataset",
            name="Private fixture",
            type="tabular",
            format="CSV",
            owner_user_id=foreign_owner.id,
        ))
        db.commit()
    finally:
        db.close()
    unauthorized = client.post(
        "/api/v1/distribution-comparisons",
        json={
            "reference_dataset_id": "private-distribution-dataset",
            "comparison_dataset_id": comparison["id"],
        },
    )
    assert unauthorized.status_code == 404

    source_path = ORIGINAL_DIR / reference["storage_filename"]
    source_path.write_bytes(source_path.read_bytes() + b"\n")
    stale_source = client.post(
        "/api/v1/distribution-comparisons",
        json={
            "reference_dataset_id": reference["id"],
            "comparison_dataset_id": comparison["id"],
        },
    )
    assert stale_source.status_code == 409


def test_partition_distribution_api_persists_and_retrieves_actual_comparison(client):
    dataset = _upload_partitioned_dataset(client)
    response = client.post(
        f"/api/v1/datasets/{dataset['id']}/distribution-analysis",
        json={
            "reference_partition": "development",
            "comparison_partition": "holdout",
        },
    )
    assert response.status_code == 201, response.text
    created = response.json()
    assert created["dataset_id"] == dataset["id"]
    assert created["result"]["split_column"] == "fold_marker"
    assert created["result"]["partition_row_counts"] == {
        "development": 2,
        "holdout": 2,
    }
    population = created["result"]["population_summary"]
    assert population["total_dataset_rows"] == 4
    assert population["selected_rows"] == 4
    assert {
        item["label"]: item["percentage"]
        for item in population["partition_populations"]
    } == {"development": 50.0, "holdout": 50.0}
    assert {
        item["label"]: item["percentage"]
        for item in population["selected_partition_populations"]
    } == {"development": 50.0, "holdout": 50.0}
    assert created["result"]["target"]["column"] == "target_label"
    assert "target_label" not in created["result"]["features"]

    retrieved = client.get(
        f"/api/v1/datasets/{dataset['id']}/distribution-analysis"
    )
    assert retrieved.status_code == 200
    assert retrieved.json()["id"] == created["id"]
    assert retrieved.json()["result"] == created["result"]


def test_partition_distribution_api_validates_configuration_labels_and_ownership(
    client, test_db
):
    dataset = _upload_partitioned_dataset(client)
    invalid_labels = client.post(
        f"/api/v1/datasets/{dataset['id']}/distribution-analysis",
        json={
            "reference_partition": "development",
            "comparison_partition": "missing",
        },
    )
    assert invalid_labels.status_code == 422

    db = session.TestingSessionLocal()
    try:
        owner = db.query(models.User).filter_by(
            email="test-owner@example.test"
        ).one()
        foreign_owner = models.User(
            email="distribution-private@example.test",
            display_name="Private distribution owner",
            password_hash="test-only",
        )
        db.add(foreign_owner)
        db.commit()
        db.refresh(foreign_owner)
        private_dataset = models.Dataset(
            id="private-partition-dataset",
            name="Private",
            type="tabular",
            format="CSV",
            owner_user_id=foreign_owner.id,
        )
        db.add(private_dataset)
        db.commit()
        assert owner.id != foreign_owner.id
    finally:
        db.close()

    assert client.get(
        "/api/v1/datasets/private-partition-dataset/distribution-analysis"
    ).status_code == 404
    assert client.post(
        "/api/v1/datasets/private-partition-dataset/distribution-analysis",
        json={
            "reference_partition": "development",
            "comparison_partition": "holdout",
        },
    ).status_code == 404


def test_partition_distribution_retrieval_rejects_a_changed_source_file(client):
    dataset = _upload_partitioned_dataset(client)
    created = client.post(
        f"/api/v1/datasets/{dataset['id']}/distribution-analysis",
        json={
            "reference_partition": "development",
            "comparison_partition": "holdout",
        },
    )
    assert created.status_code == 201, created.text

    source_path = ORIGINAL_DIR / dataset["storage_filename"]
    source_path.write_bytes(source_path.read_bytes() + b"\n")
    stale = client.get(
        f"/api/v1/datasets/{dataset['id']}/distribution-analysis"
    )
    assert stale.status_code == 409
    assert "SHA-256" in stale.json()["detail"]


def test_partition_distribution_rejects_changed_configuration_and_report_marks_it_stale(client):
    dataset = _upload_partitioned_dataset(client)
    created = client.post(
        f"/api/v1/datasets/{dataset['id']}/distribution-analysis",
        json={
            "reference_partition": "development",
            "comparison_partition": "holdout",
        },
    )
    assert created.status_code == 201, created.text
    assert created.json()["result"]["partition_configuration_sha256"]

    db = session.TestingSessionLocal()
    try:
        persisted = db.query(models.Dataset).filter_by(id=dataset["id"]).one()
        profile = dict(persisted.profile or {})
        configuration = dict(profile["analysis_columns"])
        configuration["split_column"] = "changed_partition_column"
        profile["analysis_columns"] = configuration
        persisted.profile = profile
        db.add(persisted)
        db.commit()
    finally:
        db.close()

    stale = client.get(f"/api/v1/datasets/{dataset['id']}/distribution-analysis")
    assert stale.status_code == 409
    assert "configuration changed" in stale.json()["detail"]
    report = client.post(
        "/api/v1/reports",
        json={"dataset_id": dataset["id"], "title": "Stale configuration fixture"},
    )
    assert report.status_code == 201, report.text
    assert report.json()["content"]["dataset_reports"][0]["distribution_analysis"]["status"] == "stale"


def test_partition_report_snapshot_stays_historical_after_target_configuration_change(client):
    dataset = _upload_partitioned_dataset(client)
    compared = client.post(
        f"/api/v1/datasets/{dataset['id']}/distribution-analysis",
        json={
            "reference_partition": "development",
            "comparison_partition": "holdout",
        },
    )
    assert compared.status_code == 201, compared.text
    historical = client.post(
        "/api/v1/reports",
        json={"dataset_id": dataset["id"], "title": "Before target configuration change"},
    )
    assert historical.status_code == 201, historical.text
    original_content = historical.json()["content"]
    assert original_content["dataset_reports"][0]["distribution_analysis"]["status"] == "available"

    db = session.TestingSessionLocal()
    try:
        persisted = db.query(models.Dataset).filter_by(id=dataset["id"]).one()
        profile = dict(persisted.profile or {})
        configuration = dict(profile["analysis_columns"])
        configuration["target_column"] = None
        profile["analysis_columns"] = configuration
        persisted.profile = profile
        db.add(persisted)
        db.commit()
    finally:
        db.close()

    stale = client.get(f"/api/v1/datasets/{dataset['id']}/distribution-analysis")
    assert stale.status_code == 409
    retrieved_historical = client.get(f"/api/v1/reports/{historical.json()['id']}")
    assert retrieved_historical.status_code == 200
    assert retrieved_historical.json()["content"] == original_content
    historical_distribution = retrieved_historical.json()["content"]["dataset_reports"][0][
        "distribution_analysis"
    ]
    assert historical_distribution["reference_partition"] == "development"
    assert historical_distribution["partition_row_counts"] == {
        "development": 2,
        "holdout": 2,
    }

    current_report = client.post(
        "/api/v1/reports",
        json={"dataset_id": dataset["id"], "title": "After target configuration change"},
    )
    assert current_report.status_code == 201, current_report.text
    assert current_report.json()["content"]["dataset_reports"][0][
        "distribution_analysis"
    ]["status"] == "stale"


def test_report_snapshot_download_formats_and_dataset_ownership(client):
    dataset = _upload_partitioned_dataset(client)
    distribution = client.post(
        f"/api/v1/datasets/{dataset['id']}/distribution-analysis",
        json={
            "reference_partition": "development",
            "comparison_partition": "holdout",
        },
    )
    assert distribution.status_code == 201, distribution.text

    generated = client.post(
        "/api/v1/reports",
        json={"dataset_id": dataset["id"], "title": "Fixture report"},
    )
    assert generated.status_code == 201, generated.text
    record = generated.json()
    assert record["dataset_id"] == dataset["id"]
    dataset_report = record["content"]["dataset_reports"][0]
    assert dataset_report["dataset"]["id"] == dataset["id"]
    assert dataset_report["profiling"]["status"] == "available"
    assert dataset_report["profiling"]["row_count"] == 4
    assert dataset_report["analysis"]["status"] == "not_performed"
    assert dataset_report["distribution_analysis"]["status"] == "available"
    assert dataset_report["distribution_analysis"]["features"]["measurement"]["kind"] == "numeric"
    assert dataset_report["remaining_unresolved_findings"]["count"] == 0
    assert dataset_report["phase7_evidence"]["leakage_verification"]["status"] == "not_performed"
    assert "explicit artifact-aware verification" in dataset_report["phase7_evidence"]["leakage_verification"]["reason"]
    assert record["content"]["assurance_conclusion"]["status"] == "not_assessed"

    listed = client.get("/api/v1/reports")
    assert listed.status_code == 200
    assert any(report["id"] == record["id"] for report in listed.json())
    detail = client.get(f"/api/v1/reports/{record['id']}")
    assert detail.status_code == 200
    assert detail.json()["content"] == record["content"]

    json_download = client.get(
        f"/api/v1/reports/{record['id']}/download?format=json"
    )
    assert json_download.status_code == 200
    assert json.loads(json_download.content)["dataset_reports"][0]["dataset"]["id"] == dataset["id"]

    csv_download = client.get(
        f"/api/v1/reports/{record['id']}/download?format=csv"
    )
    assert csv_download.status_code == 200
    csv_rows = list(csv.reader(io.StringIO(csv_download.text)))
    assert csv_rows[0] == ["section", "field", "value"]
    assert any("row_count" in row[1] and "4" in row[2] for row in csv_rows[1:])

    pdf_download = client.get(
        f"/api/v1/reports/{record['id']}/download?format=pdf"
    )
    assert pdf_download.status_code == 200
    assert pdf_download.headers["content-type"] == "application/pdf"
    assert pdf_download.content.startswith(b"%PDF-1.4")
    assert b"%%EOF" in pdf_download.content

    html_download = client.get(
        f"/api/v1/reports/{record['id']}/download?format=html"
    )
    assert html_download.status_code == 200
    assert b"<html" in html_download.content

    bad_format = client.get(
        f"/api/v1/reports/{record['id']}/download?format=exe"
    )
    assert bad_format.status_code == 400
    assert client.get("/api/v1/reports/nonexistent-report").status_code == 404

    db = session.TestingSessionLocal()
    try:
        foreign_owner = models.User(
            email="report-private@example.test",
            display_name="Private report owner",
            password_hash="test-only",
        )
        db.add(foreign_owner)
        db.commit()
        db.refresh(foreign_owner)
        private_report = models.ReportMetadata(
            owner_user_id=foreign_owner.id,
            dataset_id=dataset["id"],
            title="Private report",
            format="json",
            content_json={},
        )
        db.add(private_report)
        db.commit()
        db.refresh(private_report)
        private_id = private_report.id
    finally:
        db.close()
    assert client.get(f"/api/v1/reports/{private_id}").status_code == 404
    assert client.get(
        f"/api/v1/reports/{private_id}/download?format=json"
    ).status_code == 404


def test_report_snapshots_server_comparison_scope_and_descriptive_warnings(client):
    dataset = _upload_partitioned_dataset(client)
    db = session.TestingSessionLocal()
    try:
        owner = db.query(models.User).filter_by(email="test-owner@example.test").one()
        for artifact_id, digest in (("report-model-before", "a" * 64), ("report-model-after", "b" * 64)):
            db.add(models.ModelArtifact(
                id=artifact_id,
                owner_user_id=owner.id,
                name=artifact_id,
                storage_filename=f"{artifact_id}.onnx",
                original_filename=f"{artifact_id}.onnx",
                format="ONNX",
                sha256=digest,
                size_bytes=1,
                metadata_json={"display_name": artifact_id, "version": "fixture"},
            ))
        db.flush()
        for evaluation_id, artifact_id, accuracy, evaluation_type in (
            ("report-eval-before", "report-model-before", 0.75, "baseline"),
            ("report-eval-after", "report-model-after", 0.80, "post_remediation"),
        ):
            db.add(models.ModelEvaluation(
                id=evaluation_id,
                owner_user_id=owner.id,
                model_artifact_id=artifact_id,
                dataset_id=dataset["id"],
                evaluation_type=evaluation_type,
                split_strategy="existing",
                split_config={"partition_column": "fold_marker", "test_label": "holdout"},
                target_column="target_label",
                metrics_json={
                    "task_type": "binary_classification",
                    "accuracy": accuracy,
                    "evaluated_samples": 2,
                    "evidence_origin": "locally_executed",
                },
                status="completed",
            ))
        db.commit()
    finally:
        db.close()

    generated = client.post(
        "/api/v1/reports",
        json={
            "dataset_id": dataset["id"],
            "title": "Descriptive evidence snapshot",
            "baseline_evaluation_id": "report-eval-before",
            "corrected_evaluation_id": "report-eval-after",
            "comparison_mode": "descriptive",
        },
    )
    assert generated.status_code == 201, generated.text
    content = generated.json()["content"]
    assert content["schema_version"] == "2.0"
    assert content["report_id"] == generated.json()["id"]
    assert content["scope"]["dataset_id"] == dataset["id"]
    assert content["scope"]["comparison_mode"] == "descriptive"
    assert [item["evaluation_id"] for item in content["selected_evaluations"]] == [
        "report-eval-before",
        "report-eval-after",
    ]
    comparison = content["evaluation_comparison"]
    assert comparison["comparison_id"] == content["scope"]["comparison_id"]
    assert comparison["compatibility"]["status"] == "DESCRIPTIVE_ONLY"
    assert set(comparison["comparison"]["metric_deltas"].values()) == {None}
    assert comparison["comparison"]["compatibility"]["causal_claim_supported"] is False
    assert content["assurance_conclusion"]["status"] == "not_assessed"
    assert "phase7_evidence" in content["dataset_reports"][0]

    retrieved = client.get(f"/api/v1/reports/{generated.json()['id']}")
    assert retrieved.status_code == 200
    assert retrieved.json()["content"] == content


def test_report_scope_rejects_partial_evaluation_pair_and_csv_formula_cells(client):
    from app.services.workflow_service import report_csv

    assert client.post(
        "/api/v1/reports",
        json={"baseline_evaluation_id": "baseline-only"},
    ).status_code == 422
    assert client.post(
        "/api/v1/reports",
        json={"comparison_mode": "descriptive"},
    ).status_code == 422
    assert report_csv({"=section": {"@field": "=SUM(1)"}}).decode("utf-8").splitlines()[1].startswith("'=section,")
    assert report_csv({"section": {"-field": "safe"}}).decode("utf-8").splitlines()[1].startswith("section,'-field,")
    rows = list(csv.reader(io.StringIO(report_csv({
        "metrics": {"signed_delta": -0.25},
        "untrusted": {"formula": "=HYPERLINK(\"https://invalid.test\")"},
    }).decode("utf-8"))))
    assert ["metrics", "signed_delta", "-0.25"] in rows
    assert ["untrusted", "formula", "'=HYPERLINK(\"https://invalid.test\")"] in rows


def test_historical_report_privacy_projection_is_copy_only_across_exports(client, test_db):
    canaries = [
        "ENTITY_CANARY_7E",
        "RECORD_CANARY_7E",
        "TARGET_CANARY_7E",
        "PREDICTION_CANARY_7E",
        "PRIVATE_PATH_CANARY_7E",
        "CUSTOMER_CANARY_7E",
        "PATIENT_CANARY_7E",
        "RAW_FEATURE_CANARY_7E",
        "SECRET_CANARY_7E",
    ]
    historical_snapshot = {
        "schema_version": "1.0",
        "scope": {"dataset_id": "fixture-dataset"},
        "dataset_reports": [{
            "leakage": {
                "findings": [{
                    "id": "finding-public-reference",
                    "description": canaries[0],
                    "record_id": canaries[1],
                    "customer_id": canaries[5],
                    "patient_identifier": canaries[6],
                    "evidence": {
                        "entity_values": [canaries[0]],
                        "target_value": canaries[2],
                    },
                }],
            },
            "evaluation": {
                "predictions": [{
                    "target": canaries[2],
                    "prediction": canaries[3],
                    "actual_value": canaries[2],
                }],
                "private_path": canaries[4],
                "record_snapshot": {
                    "target": canaries[2],
                    "prediction": canaries[3],
                    "raw_feature_values": [canaries[7]],
                    "api_key": canaries[8],
                },
            },
        }],
        "metrics": {"signed_delta": -0.25},
        "evaluation_comparison": {
            "conclusion": "improved",
            "compatibility": {
                "status": "DESCRIPTIVE_ONLY",
                "reasons": ["Evaluated populations differ."],
            },
            "comparison": {
                "comparison_mode": "strict_identical_population",
                "compatibility": {
                    "status": "DESCRIPTIVE_ONLY",
                    "reasons": ["Evaluated populations differ."],
                },
                "metric_deltas": {"accuracy": 0.01},
                "percentage_point_differences": {"accuracy": 1.0},
                "per_class_differences": {"class-a": {"f1": 0.1}},
                "confusion_matrix_comparison": {"delta": [[1, -1]]},
                "metric_directions": {"accuracy": "higher_is_better"},
                "performance_assessment": "observed_improvement",
                "baseline_metrics": {"accuracy": 0.95},
                "corrected_metrics": {"accuracy": 0.96},
            },
        },
        "untrusted": {"formula": "=HYPERLINK(\"https://invalid.test\")"},
    }
    db = session.TestingSessionLocal()
    try:
        owner = db.query(models.User).filter_by(email="test-owner@example.test").one()
        report = models.ReportMetadata(
            owner_user_id=owner.id,
            dataset_id=None,
            title="Historical <script>canary</script> report",
            format="json",
            content_json=historical_snapshot,
        )
        db.add(report)
        db.commit()
        db.refresh(report)
        report_id = report.id
    finally:
        db.close()

    detail = client.get(f"/api/v1/reports/{report_id}")
    listed = client.get("/api/v1/reports")
    assert detail.status_code == 200
    assert listed.status_code == 200
    detail_content = json.dumps(detail.json()["content"])
    listed_content = json.dumps(next(item for item in listed.json() if item["id"] == report_id)["content"])
    for canary in canaries:
        assert canary not in detail_content
        assert canary not in listed_content
    safe_comparison = detail.json()["content"]["evaluation_comparison"]
    assert safe_comparison["conclusion"] == "inconclusive"
    projected_comparison = safe_comparison["comparison"]
    assert projected_comparison["metric_deltas"] == {"accuracy": None}
    assert projected_comparison["percentage_point_differences"] == {"accuracy": None}
    assert projected_comparison["per_class_differences"] == {"class-a": None}
    assert projected_comparison["confusion_matrix_comparison"] is None
    assert projected_comparison["metric_directions"] == {}
    assert projected_comparison["performance_assessment"] is None
    assert projected_comparison["baseline_metrics"] == {"accuracy": 0.95}

    exports = {}
    for file_format in ("json", "html", "csv", "pdf"):
        response = client.get(f"/api/v1/reports/{report_id}/download?format={file_format}")
        assert response.status_code == 200, (file_format, response.text[:300])
        exports[file_format] = response.content
        for canary in canaries:
            assert canary.encode() not in response.content
    assert b"<script>" not in exports["html"]
    assert b"&lt;script&gt;" in exports["html"]
    exported_json = json.loads(exports["json"])
    assert exported_json["evaluation_comparison"]["comparison"]["metric_deltas"] == {"accuracy": None}
    assert b"0.01" not in exports["pdf"]
    csv_rows = list(csv.reader(io.StringIO(exports["csv"].decode("utf-8"))))
    assert ["metrics", "signed_delta", "-0.25"] in csv_rows
    assert ["untrusted", "formula", "'=HYPERLINK(\"https://invalid.test\")"] in csv_rows
    assert ["evaluation_comparison", "comparison.metric_deltas.accuracy", "null"] in csv_rows

    db = session.TestingSessionLocal()
    try:
        stored = db.query(models.ReportMetadata).filter_by(id=report_id).one()
        assert stored.content_json == historical_snapshot
    finally:
        db.close()


def test_report_profiling_omits_numeric_target_value_statistics():
    from types import SimpleNamespace
    from app.services.workflow_service import _profile_summary

    private_target_stat = 987654321.125
    dataset = SimpleNamespace(
        profile={
            "column_profiles": [{
                "name": "outcome_measure",
                "dtype": "float64",
                "kind": "numeric",
                "non_null_count": 2,
                "missing_count": 0,
                "missing_percentage": 0,
                "unique_count": 2,
                "duplicate_value_count": 0,
                "statistics": {
                    "minimum": private_target_stat,
                    "maximum": private_target_stat,
                    "mean": private_target_stat,
                    "median": private_target_stat,
                },
            }],
            "analysis_columns": {"target_column": "outcome_measure"},
        },
        format="CSV",
    )
    summary = _profile_summary(dataset)
    serialized = json.dumps(summary)
    assert summary["columns"][0]["target_value_statistics_omitted"] is True
    assert summary["columns"][0]["statistics"] == {}
    assert str(private_target_stat) not in serialized


def test_report_generation_enforces_snapshot_resource_limit(client, monkeypatch):
    from app.api.v1 import workflows

    monkeypatch.setattr(workflows, "MAX_ASSURANCE_REPORT_BYTES", 128)
    monkeypatch.setattr(
        workflows,
        "report_payload",
        lambda *args, **kwargs: {"bounded_fixture": "x" * 256},
    )
    response = client.post("/api/v1/reports", json={"title": "Oversized fixture"})
    assert response.status_code == 413


def test_report_evaluation_reference_keeps_provenance_without_private_paths():
    from types import SimpleNamespace
    from app.services.workflow_service import _report_evaluation_reference

    evaluation = SimpleNamespace(
        id="eval-safe",
        dataset_id="dataset-safe",
        model_artifact_id="model-safe",
        evaluation_type="baseline",
        created_at=None,
        target_column="target_generic",
        split_config={"partition_column": "fold_generic", "test_label": "holdout"},
        metrics_json={
            "task_type": "regression",
            "evaluated_samples": 12,
            "mae": 0.0,
            "feature_columns": ["measurement_q"],
            "evaluation_evidence": {
                "evidence_origin": "locally_executed_evaluation",
                "source": {
                    "kind": "repair_artifact",
                    "operation_id": "repair-safe",
                    "sha256": "c" * 64,
                    "private_path": "must-not-be-exported",
                },
                "prediction_evidence": {"status": "verified"},
                "partition_column": "fold_generic",
                "evaluation_label": "holdout",
            },
        },
    )
    artifact = SimpleNamespace(
        sha256="d" * 64,
        format="ONNX",
        metadata_json={"display_name": "Registered model", "version": "v2"},
    )
    reference = _report_evaluation_reference(evaluation, artifact)
    assert reference["metrics"]["mae"] == 0.0
    assert reference["prediction_level_evidence_status"] == "verified"
    assert reference["source_scope"] == {
        "kind": "repair_artifact",
        "operation_id": "repair-safe",
        "sha256": "c" * 64,
    }
    assert reference["split_protocol"]["evaluation_label"] == "holdout"
    assert "must-not-be-exported" not in json.dumps(reference)
    assert "raw_predictions_path" not in json.dumps(reference)


def test_profile_refresh_uses_registered_source_hash_and_does_not_change_source(client):
    dataset = _upload_partitioned_dataset(client)
    source_path = ORIGINAL_DIR / dataset["storage_filename"]
    before = hashlib.sha256(source_path.read_bytes()).hexdigest()
    response = client.post(f"/api/v1/datasets/{dataset['id']}/profiling")
    after = hashlib.sha256(source_path.read_bytes()).hexdigest()
    assert response.status_code == 201, response.text
    assert before == after == dataset["file_sha256"]
    assert response.json()["source_file_sha256"] == before


def test_report_marks_profile_findings_and_distribution_stale_if_source_changes(client):
    dataset = _upload_partitioned_dataset(client)
    source_path = ORIGINAL_DIR / dataset["storage_filename"]
    source_path.write_bytes(source_path.read_bytes() + b"\n")

    generated = client.post(
        "/api/v1/reports",
        json={"dataset_id": dataset["id"], "title": "Stale source report"},
    )
    assert generated.status_code == 201, generated.text
    snapshot = generated.json()["content"]["dataset_reports"][0]
    assert snapshot["source_integrity"]["status"] == "failed"
    assert snapshot["profiling"]["status"] == "stale"
    assert snapshot["analysis"]["status"] == "not_performed"
    assert snapshot["leakage"]["status"] == "stale"
    assert snapshot["distribution_analysis"]["status"] == "stale"
