from app.schemas.evidence import EvidenceResponse
from app.schemas.evidence_schemas import get_evidence_schema, validate_evidence


def create_evidence_response(finding, dataset) -> EvidenceResponse:
    evidence = getattr(finding, 'evidence', None)
    finding_type = finding.finding_type

    # Validate evidence structure without mutating persisted evidence. Legacy
    # detector payloads remain readable under their minimal compatible schema.
    if get_evidence_schema(finding_type) is None:
        validation = {
            "status": "not_applicable",
            "schema_version": 1,
            "errors": [],
        }
    else:
        is_valid, validation_errors = validate_evidence(
            finding_type,
            evidence if isinstance(evidence, dict) else {},
        )
        validation = {
            "status": "valid" if is_valid else "invalid",
            "schema_version": 1,
            "errors": validation_errors,
        }

    return EvidenceResponse(
        finding_id=finding.id,
        dataset_id=finding.dataset_id,
        finding_type=finding_type,
        severity=finding.severity,
        status=finding.status,
        source_file=getattr(dataset, 'storage_filename', None),
        source_file_sha256=getattr(dataset, 'file_sha256', None),
        detector_evidence=evidence,
        evidence_validation=validation,
    )
