"""Security audit tests for A11-004, A11-005, A11-006.

A11-004: Preview token expiration - tokens must expire after TTL
A11-005: Download metadata verification - artifact downloads must verify SHA-256 integrity
A11-006: Preview token and plan-state validation - tokens must bind to plan state
"""

import hashlib
import io
import time
from datetime import datetime, timezone

import pandas as pd
import pytest

import app.db.session
from app.core.config import settings
from app.db import leakage_models, models
from app.services.preprocessing_service import _build_imputation_plan
from app.services.remediation_service import _build_plan, _sha256_json
from app.utils.file_storage import ORIGINAL_DIR
from app.utils.row_hashing import hash_row


def upload_csv(client, name: str, content: str) -> dict:
    response = client.post(
        "/api/v1/datasets",
        data={
            "name": name,
            "type": "tabular",
            "format": "CSV",
            "description": "security audit test dataset",
        },
        files={"file": (f"{name}.csv", content.encode("utf-8"), "text/csv")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def add_duplicate_finding(
    dataset_id: str,
    finding_id: str,
    source_csv: str,
    row_indices: list[int],
    hash_excluded_columns: list[str],
    *,
    status: str = "open",
) -> None:
    """Add a duplicate finding with correctly computed hash from source data."""
    source_path = ORIGINAL_DIR / dataset_id  # This won't work, need to get the actual filename
    # We'll compute hash from the source_csv directly
    frame = pd.read_csv(io.StringIO(source_csv), dtype=str)
    hash_frame = frame.drop(columns=[c for c in hash_excluded_columns if c in frame.columns])
    duplicate_hash = hash_row(hash_frame.iloc[row_indices[0]])
    duplicate_count = len(row_indices)

    db = app.db.session.TestingSessionLocal()
    try:
        db.add(
            leakage_models.LeakageFinding(
                id=finding_id,
                dataset_id=dataset_id,
                finding_type="exact_duplicate",
                severity="high",
                status=status,
                description="Persisted exact_duplicate test evidence",
                evidence={
                    "hash": duplicate_hash,
                    "duplicate_count": duplicate_count,
                    "row_indices": row_indices,
                    "hash_excluded_columns": hash_excluded_columns,
                },
            )
        )
        db.commit()
    finally:
        db.close()


def add_finding(
    dataset_id: str,
    finding_id: str,
    finding_type: str,
    evidence: dict,
    *,
    status: str = "open",
) -> None:
    db = app.db.session.TestingSessionLocal()
    try:
        db.add(
            leakage_models.LeakageFinding(
                id=finding_id,
                dataset_id=dataset_id,
                finding_type=finding_type,
                severity="high",
                status=status,
                description=f"Persisted {finding_type} test evidence",
                evidence=evidence,
            )
        )
        db.commit()
    finally:
        db.close()


def configure_analysis_columns(
    dataset_id: str,
    *,
    target_column: str | None = None,
    entity_column: str | None = None,
    entity_columns: list[str] | None = None,
    contamination_key_columns: list[str] | None = None,
    time_column: str | None = None,
    split_column: str | None = None,
    split_strategy: dict | None = None,
    configuration_confirmed: bool = True,
) -> None:
    db = app.db.session.TestingSessionLocal()
    try:
        dataset = db.query(models.Dataset).filter(models.Dataset.id == dataset_id).first()
        assert dataset is not None
        profile = dict(dataset.profile or {})
        analysis_columns = {}
        if target_column:
            analysis_columns["target_column"] = target_column
        if entity_column:
            analysis_columns["entity_column"] = entity_column
        if entity_columns:
            analysis_columns["entity_columns"] = entity_columns
        if contamination_key_columns:
            analysis_columns["contamination_key_columns"] = contamination_key_columns
        if time_column:
            analysis_columns["time_column"] = time_column
        if split_column:
            analysis_columns["split_column"] = split_column
        analysis_columns["configuration_confirmed"] = configuration_confirmed
        profile["analysis_columns"] = analysis_columns
        if split_strategy:
            profile["split_strategy"] = split_strategy
        dataset.profile = profile
        db.add(dataset)
        db.commit()
    finally:
        db.close()


def preview_remediation(client, dataset_id: str, actions: list[dict]) -> dict:
    response = client.post(
        f"/api/v1/datasets/{dataset_id}/remediation-plans/preview",
        json={"actions": actions},
    )
    assert response.status_code == 201, response.text
    return response.json()


def execute_remediation(client, dataset_id: str, plan_id: str, preview_token: str, confirmed: bool = True):
    return client.post(
        f"/api/v1/datasets/{dataset_id}/remediation-plans/{plan_id}/execute",
        json={"preview_token": preview_token, "confirmed": confirmed},
    )


def preview_imputation(client, dataset_id: str, *, columns=None, split_column="partition label", training_partition="train"):
    response = client.post(
        f"/api/v1/datasets/{dataset_id}/preprocessing/imputation/preview",
        json={
            "split_column": split_column,
            "training_partition": training_partition,
            "columns": columns
            or [
                {"column": "numeric feature", "method": "mean"},
                {"column": "category feature", "method": "mode"},
            ],
        },
    )
    return response


def execute_imputation(client, dataset_id: str, request: dict):
    return client.post(
        f"/api/v1/datasets/{dataset_id}/preprocessing/imputation/execute",
        json=request,
    )


def download_artifact(client, operation_id: str, artifact: str):
    return client.get(f"/api/v1/operations/{operation_id}/remediation-artifacts/{artifact}")


class TestA11004PreviewTokenExpiration:
    """A11-004: Preview tokens must expire after TTL."""

    def test_remediation_preview_token_expires(self, client):
        """Expired remediation preview tokens must be rejected with 409."""
        source_csv = "id,value\n1,a\n2,b\n3,a\n"
        dataset = upload_csv(client, "token expiry test", source_csv)
        add_duplicate_finding(
            dataset["id"],
            "expiry-finding",
            source_csv,
            row_indices=[0, 2],
            hash_excluded_columns=["id"],
        )

        # Create a preview
        result = preview_remediation(
            client,
            dataset["id"],
            [{"action": "exact_duplicate_keep_first", "finding_ids": ["expiry-finding"]}],
        )
        plan = result["plan"]
        preview_token = plan["preview_token"]

        # Parse the token to get hash and timestamp
        token_hash, token_timestamp_str = preview_token.split("|", 1)
        token_timestamp = datetime.fromisoformat(token_timestamp_str)

        # Manually create an expired token by using an old timestamp
        # TTL is 3600 seconds (1 hour), so use a timestamp from 2 hours ago
        expired_timestamp = datetime.now(timezone.utc).replace(
            year=token_timestamp.year,
            month=token_timestamp.month,
            day=token_timestamp.day,
            hour=token_timestamp.hour - 2,
        )
        expired_token = f"{token_hash}|{expired_timestamp.isoformat()}"

        # Attempt to execute with expired token
        response = execute_remediation(client, dataset["id"], result["id"], expired_token)
        assert response.status_code == 409, f"Expected 409, got {response.status_code}: {response.text}"
        assert "expired" in response.json()["detail"].lower()

    def test_imputation_preview_token_expires(self, client):
        """Expired imputation preview tokens must be rejected with 409."""
        source_csv = (
            "record,outcome,entity key,observed at,partition label,numeric feature,category feature\n"
            "r1,yes,e1,2025-01-01,train,2,red\n"
            "r2,no,e2,2025-01-02,train,4,red\n"
            "r3,yes,e3,2025-01-03,train,,blue\n"
            "r4,no,e4,2025-01-04,test,10000,blue\n"
        )
        dataset = upload_csv(client, "imputation expiry test", source_csv)
        configure_analysis_columns(
            dataset["id"],
            target_column="outcome",
            entity_column="entity key",
            time_column="observed at",
            split_column="partition label",
        )

        # Create a preview
        preview = preview_imputation(client, dataset["id"])
        assert preview.status_code == 200, preview.text
        preview_data = preview.json()
        preview_token = preview_data["preview_token"]

        # Parse the token to get hash and timestamp
        token_hash, token_timestamp_str = preview_token.split("|", 1)
        token_timestamp = datetime.fromisoformat(token_timestamp_str)

        # Create an expired token (2 hours ago, TTL is 1 hour)
        expired_timestamp = datetime.now(timezone.utc).replace(
            year=token_timestamp.year,
            month=token_timestamp.month,
            day=token_timestamp.day,
            hour=token_timestamp.hour - 2,
        )
        expired_token = f"{token_hash}|{expired_timestamp.isoformat()}"

        # Attempt to execute with expired token
        request = {
            "split_column": "partition label",
            "training_partition": "train",
            "columns": [
                {"column": "numeric feature", "method": "mean"},
                {"column": "category feature", "method": "mode"},
            ],
            "preview_token": expired_token,
            "confirmed": True,
        }
        response = execute_imputation(client, dataset["id"], request)
        assert response.status_code == 409, f"Expected 409, got {response.status_code}: {response.text}"
        assert "expired" in response.json()["detail"].lower()

    def test_valid_preview_token_within_ttl_works(self, client):
        """Valid preview tokens within TTL must work."""
        source_csv = "id,value\n1,a\n2,b\n3,a\n"
        dataset = upload_csv(client, "valid token test", source_csv)
        add_duplicate_finding(
            dataset["id"],
            "valid-finding",
            source_csv,
            row_indices=[0, 2],
            hash_excluded_columns=["id"],
        )

        result = preview_remediation(
            client,
            dataset["id"],
            [{"action": "exact_duplicate_keep_first", "finding_ids": ["valid-finding"]}],
        )
        plan = result["plan"]
        preview_token = plan["preview_token"]

        # Execute immediately with valid token
        response = execute_remediation(client, dataset["id"], result["id"], preview_token)
        assert response.status_code == 201, response.text
        assert response.json()["status"] == "completed"


class TestA11005DownloadMetadataVerification:
    """A11-005: Download metadata verification - artifact downloads must verify SHA-256 integrity."""

    def test_download_artifact_verifies_sha256(self, client):
        """Downloaded artifacts must match their recorded SHA-256."""
        source_csv = "id,value\n1,a\n2,b\n3,a\n"
        dataset = upload_csv(client, "download sha256 test", source_csv)
        add_duplicate_finding(
            dataset["id"],
            "sha256-finding",
            source_csv,
            row_indices=[0, 2],
            hash_excluded_columns=["id"],
        )

        result = preview_remediation(
            client,
            dataset["id"],
            [{"action": "exact_duplicate_keep_first", "finding_ids": ["sha256-finding"]}],
        )

        execute_resp = execute_remediation(client, dataset["id"], result["id"], result["plan"]["preview_token"])
        assert execute_resp.status_code == 201, execute_resp.text
        operation = execute_resp.json()

        # Download dataset artifact and verify SHA-256 matches
        download_resp = download_artifact(client, result["id"], "dataset")
        assert download_resp.status_code == 200
        content = download_resp.content
        computed_hash = hashlib.sha256(content).hexdigest()
        assert computed_hash == operation["output_file_sha256"]
        assert computed_hash == operation["artifact_hashes"]["dataset"]

    def test_download_report_verifies_sha256(self, client):
        """Downloaded report must match recorded SHA-256."""
        source_csv = "id,value\n1,a\n2,b\n3,a\n"
        dataset = upload_csv(client, "report sha256 test", source_csv)
        add_duplicate_finding(
            dataset["id"],
            "report-finding",
            source_csv,
            row_indices=[0, 2],
            hash_excluded_columns=["id"],
        )

        result = preview_remediation(
            client,
            dataset["id"],
            [{"action": "exact_duplicate_keep_first", "finding_ids": ["report-finding"]}],
        )

        execute_resp = execute_remediation(client, dataset["id"], result["id"], result["plan"]["preview_token"])
        assert execute_resp.status_code == 201, execute_resp.text
        operation = execute_resp.json()

        download_resp = download_artifact(client, result["id"], "report")
        assert download_resp.status_code == 200
        content = download_resp.content
        computed_hash = hashlib.sha256(content).hexdigest()
        assert computed_hash == operation["artifact_hashes"]["repair_report"]

    def test_download_manifest_verifies_sha256(self, client):
        """Downloaded manifest must match recorded SHA-256."""
        source_csv = "id,value\n1,a\n2,b\n3,a\n"
        dataset = upload_csv(client, "manifest sha256 test", source_csv)
        add_duplicate_finding(
            dataset["id"],
            "manifest-finding",
            source_csv,
            row_indices=[0, 2],
            hash_excluded_columns=["id"],
        )

        result = preview_remediation(
            client,
            dataset["id"],
            [{"action": "exact_duplicate_keep_first", "finding_ids": ["manifest-finding"]}],
        )

        execute_resp = execute_remediation(client, dataset["id"], result["id"], result["plan"]["preview_token"])
        assert execute_resp.status_code == 201, execute_resp.text
        operation = execute_resp.json()

        download_resp = download_artifact(client, result["id"], "manifest")
        assert download_resp.status_code == 200
        content = download_resp.content
        computed_hash = hashlib.sha256(content).hexdigest()
        assert computed_hash == operation["artifact_hashes"]["manifest"]

    def test_download_quarantine_verifies_sha256(self, client):
        """Downloaded quarantine artifact must match recorded SHA-256."""
        source_csv = "id,value\n1,a\n2,b\n3,a\n"
        dataset = upload_csv(client, "quarantine sha256 test", source_csv)
        add_duplicate_finding(
            dataset["id"],
            "quarantine-finding",
            source_csv,
            row_indices=[0, 2],
            hash_excluded_columns=["id"],
        )

        result = preview_remediation(
            client,
            dataset["id"],
            [{"action": "quarantine_evidenced_rows", "finding_ids": ["quarantine-finding"]}],
        )

        execute_resp = execute_remediation(client, dataset["id"], result["id"], result["plan"]["preview_token"])
        assert execute_resp.status_code == 201, execute_resp.text
        operation = execute_resp.json()

        download_resp = download_artifact(client, result["id"], "quarantine")
        assert download_resp.status_code == 200
        content = download_resp.content
        computed_hash = hashlib.sha256(content).hexdigest()
        assert computed_hash == operation["plan"]["quarantine_output_sha256"]

    def test_download_rejects_tampered_artifact(self, client):
        """Downloads must fail if artifact file doesn't match recorded SHA-256."""
        source_csv = "id,value\n1,a\n2,b\n3,a\n"
        dataset = upload_csv(client, "tampered artifact test", source_csv)
        add_duplicate_finding(
            dataset["id"],
            "tamper-finding",
            source_csv,
            row_indices=[0, 2],
            hash_excluded_columns=["id"],
        )

        result = preview_remediation(
            client,
            dataset["id"],
            [{"action": "exact_duplicate_keep_first", "finding_ids": ["tamper-finding"]}],
        )

        execute_resp = execute_remediation(client, dataset["id"], result["id"], result["plan"]["preview_token"])
        assert execute_resp.status_code == 201, execute_resp.text

        # Tamper with the output file directly
        from app.utils.file_storage import PROCESSED_DIR
        output_filename = execute_resp.json()["output_filename"]
        output_path = PROCESSED_DIR / output_filename
        original_content = output_path.read_bytes()
        # Corrupt the file
        output_path.write_bytes(b"corrupted content")

        # Attempt to download - should fail with 500 (integrity verification failed)
        download_resp = download_artifact(client, result["id"], "dataset")
        assert download_resp.status_code == 500
        assert "integrity verification" in download_resp.json()["detail"].lower()

        # Restore original content for cleanup
        output_path.write_bytes(original_content)

    def test_download_nonexistent_artifact_returns_404(self, client):
        """Downloading non-existent artifact type must return 404."""
        source_csv = "id,value\n1,a\n2,b\n3,a\n"
        dataset = upload_csv(client, "nonexistent artifact test", source_csv)
        add_duplicate_finding(
            dataset["id"],
            "nonexist-finding",
            source_csv,
            row_indices=[0, 2],
            hash_excluded_columns=["id"],
        )

        result = preview_remediation(
            client,
            dataset["id"],
            [{"action": "exact_duplicate_keep_first", "finding_ids": ["nonexist-finding"]}],
        )

        execute_resp = execute_remediation(client, dataset["id"], result["id"], result["plan"]["preview_token"])
        assert execute_resp.status_code == 201, execute_resp.text

        # Request unknown artifact type
        download_resp = download_artifact(client, result["id"], "unknown")
        assert download_resp.status_code == 404


class TestA11006PreviewTokenPlanStateValidation:
    """A11-006: Preview token and plan-state validation - tokens must bind to plan state."""

    def test_remediation_token_binds_to_plan_content(self, client):
        """Preview token must be invalid if plan content changes."""
        # Use source data with two distinct duplicate groups
        source_csv = "id,value\n1,a\n2,b\n3,a\n4,c\n5,b\n"
        dataset = upload_csv(client, "plan binding test", source_csv)
        add_duplicate_finding(
            dataset["id"],
            "binding-finding-1",
            source_csv,
            row_indices=[0, 2],  # Rows with value 'a'
            hash_excluded_columns=["id"],
        )
        add_duplicate_finding(
            dataset["id"],
            "binding-finding-2",
            source_csv,
            row_indices=[1, 4],  # Rows with value 'b'
            hash_excluded_columns=["id"],
        )

        # Create preview with first finding
        result = preview_remediation(
            client,
            dataset["id"],
            [{"action": "exact_duplicate_keep_first", "finding_ids": ["binding-finding-1"]}],
        )
        plan = result["plan"]
        preview_token = plan["preview_token"]

        # Now try to execute with the same plan - should succeed
        execute_resp = execute_remediation(
            client,
            dataset["id"],
            result["id"],
            preview_token,
        )
        assert execute_resp.status_code == 201, execute_resp.text

        # Create a SECOND preview with different finding
        result2 = preview_remediation(
            client,
            dataset["id"],
            [{"action": "exact_duplicate_keep_first", "finding_ids": ["binding-finding-2"]}],
        )
        preview_token2 = result2["plan"]["preview_token"]

        # Try to execute the FIRST plan with the SECOND plan's token
        # This should fail because the hashes won't match
        execute_resp2 = execute_remediation(
            client,
            dataset["id"],
            result["id"],  # First plan ID
            preview_token2,  # Second plan's token
        )
        assert execute_resp2.status_code == 409, f"Expected 409, got {execute_resp2.status_code}: {execute_resp2.text}"
        assert "invalid" in execute_resp2.json()["detail"].lower()

    def test_imputation_token_binds_to_plan_content(self, client):
        """Imputation preview token must be invalid if plan content changes."""
        source_csv = (
            "record,outcome,entity key,observed at,partition label,numeric feature,category feature\n"
            "r1,yes,e1,2025-01-01,train,2,red\n"
            "r2,no,e2,2025-01-02,train,4,red\n"
            "r3,yes,e3,2025-01-03,train,,blue\n"
            "r4,no,e4,2025-01-04,test,10000,blue\n"
        )
        dataset = upload_csv(client, "imputation plan binding test", source_csv)
        configure_analysis_columns(
            dataset["id"],
            target_column="outcome",
            entity_column="entity key",
            time_column="observed at",
            split_column="partition label",
        )

        # Create first preview
        preview1 = preview_imputation(client, dataset["id"])
        assert preview1.status_code == 200
        preview_token1 = preview1.json()["preview_token"]

        # Create second preview with different columns
        preview2 = preview_imputation(
            client,
            dataset["id"],
            columns=[{"column": "numeric feature", "method": "median"}],
        )
        assert preview2.status_code == 200
        preview_token2 = preview2.json()["preview_token"]

        # Try to execute first plan with second plan's token
        request = {
            "split_column": "partition label",
            "training_partition": "train",
            "columns": [
                {"column": "numeric feature", "method": "mean"},
                {"column": "category feature", "method": "mode"},
            ],
            "preview_token": preview_token2,  # Wrong token for this plan
            "confirmed": True,
        }
        response = execute_imputation(client, dataset["id"], request)
        assert response.status_code == 409, f"Expected 409, got {response.status_code}: {response.text}"
        assert "stale" in response.json()["detail"].lower()

    def test_remediation_rejects_token_for_stale_source(self, client):
        """Remediation must reject token if source dataset changed after preview."""
        source_csv = "id,value\n1,a\n2,b\n3,a\n"
        dataset = upload_csv(client, "stale source test", source_csv)
        add_duplicate_finding(
            dataset["id"],
            "stale-finding",
            source_csv,
            row_indices=[0, 2],
            hash_excluded_columns=["id"],
        )

        result = preview_remediation(
            client,
            dataset["id"],
            [{"action": "exact_duplicate_keep_first", "finding_ids": ["stale-finding"]}],
        )
        preview_token = result["plan"]["preview_token"]

        # Modify the source file
        source_path = ORIGINAL_DIR / dataset["storage_filename"]
        source_path.write_text("id,value\n1,a\n2,b\n3,c\n", encoding="utf-8")

        # Attempt to execute - should fail because source changed
        response = execute_remediation(client, dataset["id"], result["id"], preview_token)
        assert response.status_code == 409, f"Expected 409, got {response.status_code}: {response.text}"
        # Accept either error message (implementation detail)
        detail = response.json()["detail"].lower()
        assert "changed after preview" in detail or "stale" in detail or "sha-256" in detail or "sha256" in detail

    def test_imputation_rejects_token_for_stale_source(self, client):
        """Imputation must reject token if source dataset changed after preview."""
        source_csv = (
            "record,outcome,entity key,observed at,partition label,numeric feature,category feature\n"
            "r1,yes,e1,2025-01-01,train,2,red\n"
            "r2,no,e2,2025-01-02,train,4,red\n"
            "r3,yes,e3,2025-01-03,train,,blue\n"
            "r4,no,e4,2025-01-04,test,10000,blue\n"
        )
        dataset = upload_csv(client, "imputation stale source test", source_csv)
        configure_analysis_columns(
            dataset["id"],
            target_column="outcome",
            entity_column="entity key",
            time_column="observed at",
            split_column="partition label",
        )

        preview = preview_imputation(client, dataset["id"])
        assert preview.status_code == 200
        preview_token = preview.json()["preview_token"]

        # Modify the source file
        source_path = ORIGINAL_DIR / dataset["storage_filename"]
        source_path.write_text(
            "record,outcome,entity key,observed at,partition label,numeric feature,category feature\n"
            "r1,yes,e1,2025-01-01,train,2,red\n"
            "r2,no,e2,2025-01-02,train,4,red\n"
            "r3,yes,e3,2025-01-03,train,999,blue\n"
            "r4,no,e4,2025-01-04,test,10000,blue\n",
            encoding="utf-8",
        )

        request = {
            "split_column": "partition label",
            "training_partition": "train",
            "columns": [
                {"column": "numeric feature", "method": "mean"},
                {"column": "category feature", "method": "mode"},
            ],
            "preview_token": preview_token,
            "confirmed": True,
        }
        response = execute_imputation(client, dataset["id"], request)
        assert response.status_code == 409, f"Expected 409, got {response.status_code}: {response.text}"
        assert "stale" in response.json()["detail"].lower()

    def test_remediation_token_cannot_be_reused_across_datasets(self, client):
        """Preview token from one dataset must not work for another dataset."""
        source_csv1 = "id,value\n1,a\n2,b\n3,a\n"
        dataset1 = upload_csv(client, "dataset 1", source_csv1)
        add_duplicate_finding(
            dataset1["id"],
            "finding-1",
            source_csv1,
            row_indices=[0, 2],
            hash_excluded_columns=["id"],
        )

        source_csv2 = "id,value\n1,x\n2,y\n3,x\n"
        dataset2 = upload_csv(client, "dataset 2", source_csv2)
        add_duplicate_finding(
            dataset2["id"],
            "finding-2",
            source_csv2,
            row_indices=[0, 2],
            hash_excluded_columns=["id"],
        )

        # Create preview on dataset 1
        result1 = preview_remediation(
            client,
            dataset1["id"],
            [{"action": "exact_duplicate_keep_first", "finding_ids": ["finding-1"]}],
        )
        preview_token1 = result1["plan"]["preview_token"]

        # Try to execute on dataset 2 with dataset 1's token
        # This should fail because the plan_id doesn't belong to dataset 2
        result2 = preview_remediation(
            client,
            dataset2["id"],
            [{"action": "exact_duplicate_keep_first", "finding_ids": ["finding-2"]}],
        )

        execute_resp = execute_remediation(
            client,
            dataset2["id"],
            result2["id"],  # Plan from dataset 2
            preview_token1,  # Token from dataset 1
        )
        assert execute_resp.status_code == 409, f"Expected 409, got {execute_resp.status_code}: {execute_resp.text}"

    def test_malformed_preview_token_rejected(self, client):
        """Malformed preview tokens must be rejected."""
        source_csv = "id,value\n1,a\n2,b\n3,a\n"
        dataset = upload_csv(client, "malformed token test", source_csv)
        add_duplicate_finding(
            dataset["id"],
            "malformed-finding",
            source_csv,
            row_indices=[0, 2],
            hash_excluded_columns=["id"],
        )

        result = preview_remediation(
            client,
            dataset["id"],
            [{"action": "exact_duplicate_keep_first", "finding_ids": ["malformed-finding"]}],
        )

        # Test various malformed tokens (must be at least 64 chars to pass schema validation)
        # Use 64-char strings that are malformed
        malformed_tokens = [
            "a" * 64,  # No separator
            "a" * 32 + "|" + "b" * 32,  # hash|timestamp but not valid format
            "|" + "b" * 63,  # Empty hash
            "a" * 63 + "|",  # Empty timestamp
            "a" * 20 + "|" + "b" * 20 + "|" + "c" * 20,  # Too many separators
            "a" * 64 + "|" + "b" * 64 + "|" + "c" * 64,  # Way too long
        ]

        for bad_token in malformed_tokens:
            response = execute_remediation(client, dataset["id"], result["id"], bad_token)
            # Should be rejected (409 from service or 422 from schema validation)
            assert response.status_code in (409, 422), f"Token '{bad_token[:20]}...' should be rejected, got {response.status_code}"
            if response.status_code == 409:
                assert "invalid" in response.json()["detail"].lower() or "format" in response.json()["detail"].lower()

    def test_invalid_timestamp_in_token_rejected(self, client):
        """Preview tokens with invalid timestamps must be rejected."""
        source_csv = "id,value\n1,a\n2,b\n3,a\n"
        dataset = upload_csv(client, "invalid timestamp test", source_csv)
        add_duplicate_finding(
            dataset["id"],
            "timestamp-finding",
            source_csv,
            row_indices=[0, 2],
            hash_excluded_columns=["id"],
        )

        result = preview_remediation(
            client,
            dataset["id"],
            [{"action": "exact_duplicate_keep_first", "finding_ids": ["timestamp-finding"]}],
        )
        plan = result["plan"]
        token_hash = plan["preview_token"].split("|")[0]

        # Invalid timestamp formats that should fail parsing
        invalid_timestamps = [
            "not-a-timestamp",
            "2025-13-45T00:00:00",  # Invalid date
            "",  # Empty
        ]

        for bad_ts in invalid_timestamps:
            bad_token = f"{token_hash}|{bad_ts}"
            response = execute_remediation(client, dataset["id"], result["id"], bad_token)
            assert response.status_code == 409, f"Timestamp '{bad_ts}' should be rejected"
            assert "invalid" in response.json()["detail"].lower() or "timestamp" in response.json()["detail"].lower()

        # Valid date format without time - parses but fails expiration (very old date)
        bad_token = f"{token_hash}|2025-01-01"
        response = execute_remediation(client, dataset["id"], result["id"], bad_token)
        assert response.status_code == 409, "Timestamp '2025-01-01' should be rejected as expired"
        assert "expired" in response.json()["detail"].lower()


class TestPreviewTokenServiceFunctions:
    """Direct service function tests for preview token validation."""

    def test_build_imputation_plan_generates_valid_token(self, client):
        """_build_imputation_plan must generate a valid preview token."""
        dataset = upload_csv(
            client,
            "service token test",
            "partition label,feature\ntrain,1\ntest,\n",
        )
        configure_analysis_columns(
            dataset["id"],
            split_column="partition label",
        )

        db = app.db.session.TestingSessionLocal()
        try:
            dataset_obj = db.query(models.Dataset).filter(models.Dataset.id == dataset["id"]).first()
            request = type("Request", (), {
                "split_column": "partition label",
                "training_partition": "train",
                "columns": [type("Col", (), {"column": "feature", "method": "mean", "constant_value": None})()],
                "split_operation_id": None,
            })()

            output, plan = _build_imputation_plan(dataset=dataset_obj, request=request, db=db)

            assert "preview_token" in plan
            token = plan["preview_token"]
            assert "|" in token
            token_hash, token_ts = token.split("|", 1)
            assert len(token_hash) == 64  # SHA-256 hex
            # Verify timestamp is parseable
            datetime.fromisoformat(token_ts)

            # Verify hash matches plan without preview_token
            plan_for_hash = {k: v for k, v in plan.items() if k != "preview_token"}
            computed_hash = _sha256_json(plan_for_hash)
            assert token_hash == computed_hash
        finally:
            db.close()

    def test_build_plan_generates_valid_token(self, client):
        """_build_plan must generate a valid preview token."""
        source_csv = "id,value\n1,a\n2,b\n3,a\n"
        dataset = upload_csv(client, "service plan test", source_csv)
        add_duplicate_finding(
            dataset["id"],
            "service-finding",
            source_csv,
            row_indices=[0, 2],
            hash_excluded_columns=["id"],
        )

        db = app.db.session.TestingSessionLocal()
        try:
            dataset_obj = db.query(models.Dataset).filter(models.Dataset.id == dataset["id"]).first()
            from app.schemas.remediation import RemediationActionRequest
            actions = [RemediationActionRequest(
                action="exact_duplicate_keep_first",
                finding_ids=["service-finding"],
            )]

            plan = _build_plan(
                db=db,
                dataset=dataset_obj,
                source_hash=hashlib.sha256(source_csv.encode()).hexdigest(),
                frame=pd.read_csv(io.StringIO(source_csv), dtype=str),
                actions=actions,
            )

            assert "preview_token" in plan
            token = plan["preview_token"]
            assert "|" in token
            token_hash, token_ts = token.split("|", 1)
            assert len(token_hash) == 64  # SHA-256 hex
            datetime.fromisoformat(token_ts)

            # Verify preview_digest matches
            assert plan["preview_digest"] == token_hash
        finally:
            db.close()