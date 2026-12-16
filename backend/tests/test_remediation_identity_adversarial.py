import hashlib
import json
from types import SimpleNamespace

import pytest

from app.services import remediation_service
from app.utils.file_storage import compute_file_sha256


class _Query:
    def __init__(self, parent):
        self.parent = parent

    def filter_by(self, **_filters):
        return self

    def first(self):
        return self.parent


class _Database:
    def __init__(self, parent):
        self.parent = parent

    def query(self, _model):
        return _Query(self.parent)


def _identity_case(tmp_path, monkeypatch, *, retained_ordinals=(0, 2)):
    processed_dir = tmp_path / "processed"
    processed_dir.mkdir()
    monkeypatch.setattr(remediation_service, "PROCESSED_DIR", processed_dir)
    original_hash = "a" * 64
    output_hash = "b" * 64
    dataset = SimpleNamespace(id="dataset-synthetic", file_sha256=original_hash)
    metadata = {"artifact_lineage": {"parent_operation_id": None}}
    parent = SimpleNamespace(
        id="operation-synthetic",
        dataset_id=dataset.id,
        status="completed",
        input_file_sha256=original_hash,
        output_file_sha256=output_hash,
        operation_metadata=metadata,
    )
    payload = {
        "schema_version": remediation_service._IDENTITY_EVIDENCE_VERSION,
        "dataset_id": dataset.id,
        "operation_id": parent.id,
        "parent_operation_id": None,
        "original_sha256": original_hash,
        "parent_sha256": original_hash,
        "output_sha256": output_hash,
        "original_record_count": 3,
        "source_row_count": 3,
        "row_count": len(retained_ordinals),
        "retained_records": [
            {
                "identity": remediation_service._source_row_identity(original_hash, ordinal),
                "original_ordinal": ordinal,
            }
            for ordinal in retained_ordinals
        ],
    }
    digest = remediation_service._identity_evidence_digest(payload)
    envelope = {**payload, "evidence_sha256": digest}
    filename = "synthetic-identities.json"
    path = processed_dir / filename
    path.write_text(json.dumps(envelope, sort_keys=True, separators=(",", ":")), encoding="utf-8")
    reference = {
        "status": "verified",
        "filename": filename,
        "artifact_sha256": compute_file_sha256(path),
        "evidence_sha256": digest,
        "original_record_count": 3,
    }
    parent.operation_metadata["record_identity_evidence"] = reference
    return _Database(parent), dataset, parent, payload, envelope, reference, path, output_hash


def _refresh_sidecar(envelope, reference, path):
    digest_payload = {key: value for key, value in envelope.items() if key != "evidence_sha256"}
    digest = remediation_service._identity_evidence_digest(digest_payload)
    envelope["evidence_sha256"] = digest
    path.write_text(json.dumps(envelope, sort_keys=True, separators=(",", ":")), encoding="utf-8")
    reference["evidence_sha256"] = digest
    reference["artifact_sha256"] = compute_file_sha256(path)


def test_parent_identity_sidecar_validates_and_returns_only_aggregate_mapping(tmp_path, monkeypatch):
    db, dataset, _parent, _payload, _envelope, _reference, _path, output_hash = _identity_case(
        tmp_path, monkeypatch
    )
    rows, reason, original_hash, original_count = remediation_service._load_parent_identity_rows(
        db=db,
        dataset=dataset,
        source_operation_id="operation-synthetic",
        source_hash=output_hash,
        row_count=2,
    )

    assert reason is None
    assert original_hash == dataset.file_sha256
    assert original_count == 3
    assert [row["original_ordinal"] for row in rows] == [0, 2]


@pytest.mark.parametrize(
    ("mutation", "expected_reason"),
    [
        ("invalid_ordinal", "parent_identity_mapping_cardinality_or_uniqueness_invalid"),
        ("duplicate_mapping", "parent_identity_mapping_cardinality_or_uniqueness_invalid"),
        ("wrong_parent_hash", "parent_identity_evidence_binding_or_digest_mismatch"),
        ("traversal_reference", "parent_identity_evidence_reference_invalid"),
        ("corrupted_sidecar", "parent_identity_evidence_hash_mismatch"),
    ],
)
def test_parent_identity_sidecar_rejects_corruption_and_ambiguous_mappings(
    tmp_path, monkeypatch, mutation, expected_reason
):
    db, dataset, _parent, payload, envelope, reference, path, output_hash = _identity_case(
        tmp_path, monkeypatch
    )
    if mutation == "invalid_ordinal":
        ordinal = 3
        envelope["retained_records"][1] = {
            "identity": remediation_service._source_row_identity(
                dataset.file_sha256, ordinal
            ),
            "original_ordinal": ordinal,
        }
        _refresh_sidecar(envelope, reference, path)
    elif mutation == "duplicate_mapping":
        envelope["retained_records"][1] = dict(envelope["retained_records"][0])
        _refresh_sidecar(envelope, reference, path)
    elif mutation == "wrong_parent_hash":
        envelope["parent_sha256"] = "f" * 64
        _refresh_sidecar(envelope, reference, path)
    elif mutation == "traversal_reference":
        reference["filename"] = "../outside-identities.json"
    elif mutation == "corrupted_sidecar":
        path.write_text("{corrupted", encoding="utf-8")

    _rows, reason, _original_hash, _original_count = (
        remediation_service._load_parent_identity_rows(
            db=db,
            dataset=dataset,
            source_operation_id="operation-synthetic",
            source_hash=output_hash,
            row_count=2,
        )
    )
    assert reason == expected_reason
