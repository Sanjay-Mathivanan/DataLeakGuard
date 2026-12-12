import json
import hashlib
import hmac
import os
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import quote
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, Query, Request
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.orm import Session

from app.api.identity import get_current_user
from app.core.config import settings
from app.utils.file_storage import compute_file_sha256
from app.core.dataset_service import get_dataset_file_path
from app.core.dataset_service import verify_dataset_integrity
from app.db import models
from app.db.session import get_db
from app.schemas.workflows import (
    DistributionCreate, ImpactCreate, ImpactVerificationCreate, ModelArtifactRead, ModelEvaluationComparisonRead,
    ExternalEvaluationConfirm, ExternalEvaluationImport, ModelEvaluationComparisonCreate, ModelEvaluationCreate, ModelEvaluationRead, ModelTrainingCreate, PartitionDistributionCreate,
    PartitionDistributionRead, ProvenanceCreate, ProvenanceRead, ProvenanceInferenceCreate, ReportCreate,
)
from app.services.evaluation_service import (
    validate_evaluation_prerequisites,
    create_evaluation_config,
    execute_evaluation,
    compare_evaluations,
    get_evaluation,
    list_evaluations,
)
from app.services.docker_model_worker import DockerWorker, WorkerError, MAX_ARTIFACT
from app.services.evaluation_execution import train_controlled_linear
from app.services.external_evaluation_service import (
    MAX_IMPORT_BYTES, persist_external_import, validate_external_import,
)
from app.services.partition_distribution_service import (
    compare_dataset_partitions,
    partition_configuration_sha256,
)
from app.services.workflow_service import (
    distribution_comparison_evidence,
    impact_analysis,
    impact_metrics,
    _model_evaluation_evidence,
    report_csv,
    report_html,
    report_payload,
    report_pdf,
    privacy_safe_report_copy,
)
from app.services.impact_verification_service import verify_selected_artifact
from app.services.activity_service import record_user_event
from app.utils.artifact_storage import get_model_path, save_model_artifact
from app.services import provenance_service

router = APIRouter()
MAX_ASSURANCE_REPORT_BYTES = 16 * 1024 * 1024


async def _read_external_import(request: Request) -> ExternalEvaluationImport:
    body = await request.body()
    if len(body) > MAX_IMPORT_BYTES:
        raise HTTPException(status_code=413, detail="External evaluation import exceeds the 1 MiB limit.")
    try:
        return ExternalEvaluationImport.model_validate_json(body)
    except Exception as exc:
        # Pydantic validation text is field-oriented and contains no secrets or paths.
        from pydantic import ValidationError
        if isinstance(exc, ValidationError):
            raise HTTPException(status_code=422, detail=exc.errors(include_url=False)) from None
        raise HTTPException(status_code=400, detail="Invalid JSON import payload.") from None


def _owned_dataset(db: Session, dataset_id: str, user: models.User) -> models.Dataset:
    dataset = db.query(models.Dataset).filter_by(id=dataset_id, owner_user_id=user.id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return dataset


def _distribution_comparison_response(record: models.DistributionComparison) -> dict:
    stored = record.metrics_json if isinstance(record.metrics_json, dict) else {}
    if (
        stored.get("format") == "dataleakguard.distribution-comparison"
        and stored.get("format_version") == 1
        and isinstance(stored.get("features"), dict)
    ):
        features = stored["features"]
        provenance = stored.get("provenance")
        if not isinstance(provenance, dict):
            provenance = {"status": "incomplete"}
    else:
        # Historical rows used a flat feature->metric map and have no source
        # hashes. Preserve them as immutable historical evidence; do not infer
        # provenance that was never captured.
        features = stored
        provenance = {"status": "historical_provenance_unavailable"}
    return {
        "id": record.id,
        "reference_dataset_id": record.reference_dataset_id,
        "comparison_dataset_id": record.comparison_dataset_id,
        "metrics": features,
        "provenance": provenance,
        "created_at": record.created_at,
    }


def _detect_model_format(filename: str) -> str | None:
    """Detect model format from file extension."""
    suffix = Path(filename).suffix.lower()
    if suffix == ".onnx":
        return "ONNX"
    if suffix in {".pt", ".pth"}:
        return "PyTorch"
    if suffix == ".torchscript":
        return "TorchScript"
    return None


@router.get("/model-artifacts/{artifact_id}/capabilities")
def get_model_capabilities(
    artifact_id: str,
    architecture: str | None = Query(None, max_length=64),
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    """Return hash-bound runtime signature metadata from the isolated worker."""
    artifact = db.query(models.ModelArtifact).filter_by(
        id=artifact_id, owner_user_id=user.id
    ).first()
    if artifact is None:
        raise HTTPException(status_code=404, detail="Model artifact not found")
    if artifact.format not in {"ONNX", "PyTorch", "TorchScript"}:
        return {
            "status": "UNSUPPORTED", "format": artifact.format,
            "artifact_sha256": artifact.sha256,
            "capabilities": {"inference": False, "batched_inference": False,
                             "signature_discovery": False, "dataset_evaluation": False,
                             "training": False, "retraining": False},
            "signature": None, "reason": "Registered model format is not supported.",
        }
    if artifact.format == "PyTorch" and architecture != "linear-f32-v1":
        raise HTTPException(422, "Select the supported linear-f32-v1 architecture.")
    from app.services.evaluation_execution import model_snapshot
    data = model_snapshot(artifact)
    worker = DockerWorker()
    cache_key = f"signature-v2:{artifact.id}:{artifact.sha256}:{worker.image}:{architecture}"
    event = db.query(models.AuditEvent).filter_by(user_id=user.id, operation_id=artifact.id,
        event_type="model_signature", deduplication_key=cache_key).first()
    try:
        signature = event.details if event else worker.discover(data, artifact.sha256, artifact.format, architecture)["signature"]
    except WorkerError as exc:
        return {"status": "UNAVAILABLE", "reason_code": exc.code, "artifact_sha256": artifact.sha256,
                "signature": None, "capabilities": {"training": False, "retraining": False}}
    if not event:
        record_user_event(db, user_id=user.id, operation_id=artifact.id, event_type="model_signature",
            outcome="recorded", title="Model signature inspected", message="Isolated CPU runtime metadata",
            details=signature, deduplication_key=cache_key)
    partial = artifact.format == "TorchScript"
    inputs = signature["inputs"]
    tabular = len(inputs) == 1 and isinstance(inputs[0], dict) and bool(inputs[0].get("name")) and (
        partial or (isinstance(inputs[0].get("shape"), list) and len(inputs[0]["shape"]) == 2
        and inputs[0].get("type") in ("float32", "float64", "tensor(float)", "tensor(double)")))
    return {"status": "PARTIAL" if partial else "AVAILABLE", "format": artifact.format,
            "artifact_sha256": artifact.sha256, "signature": signature,
            "capabilities": {"inference": True, "batched_inference": "requires compatible batch dimension",
            "signature_discovery": True, "dataset_evaluation": "conditional" if tabular else False,
            "training": False, "retraining": False}}


@router.post("/model-artifacts", response_model=ModelArtifactRead, status_code=201)
async def upload_model_artifact(
    name: str = Form(...), version: str | None = Form(None),
    expected_sha256: str | None = Form(None),
    metadata: str | None = Form(None), file: UploadFile = File(...),
    db: Session = Depends(get_db), user: models.User = Depends(get_current_user),
):
    filename = file.filename or ""
    if not filename or any(ord(c) < 32 or c in '/\\' for c in filename):
        raise HTTPException(422, "Invalid artifact filename")
    detected_format = _detect_model_format(filename)
    if not detected_format:
        raise HTTPException(415, "Use .onnx, .pt, .pth or .torchscript")
    if not name.strip():
        raise HTTPException(422, "Model name is required")
    try:
        metadata_json = json.loads(metadata) if metadata else None
        json.dumps(metadata_json, allow_nan=False)
    except (ValueError, RecursionError):
        raise HTTPException(status_code=400, detail="metadata must be valid JSON")
    if metadata is not None and not isinstance(metadata_json, dict):
        raise HTTPException(422, "metadata must be a JSON object")
    limit = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    content = await file.read(limit + 1)
    if len(content) > limit:
        raise HTTPException(413, "Model exceeds upload size limit")
    if not content:
        raise HTTPException(422, "Model artifact is empty")
    if expected_sha256 is not None and (
        not expected_sha256.isascii() or
        not hmac.compare_digest(expected_sha256.lower(), hashlib.sha256(content).hexdigest())
    ):
        raise HTTPException(422, "SHA-256 verification failed")
    storage, sha256, size = save_model_artifact(content, filename)
    artifact = models.ModelArtifact(
        id=str(uuid4()), owner_user_id=user.id, name=name.strip(), version=version,
        original_filename=file.filename or "artifact", storage_filename=storage,
        format=detected_format,
        sha256=sha256, size_bytes=size, metadata_json=metadata_json,
    )
    db.add(artifact)
    db.add(models.AuditEvent(user_id=user.id, operation_id=artifact.id, event_type="model_registered",
                             outcome="registered", details={"sha256": sha256, "format": detected_format}))
    try:
        db.commit()
        db.refresh(artifact)
    except Exception:
        db.rollback()
        # Commit may have succeeded before a refresh/transport error. Never
        # remove a registered artifact; preserve it if persistence is uncertain.
        try:
            referenced = db.query(models.ModelArtifact.id).filter_by(storage_filename=storage).first()
            if referenced is None:
                get_model_path(storage).unlink(missing_ok=True)
        except Exception:
            pass
        raise
    return artifact


def _owned_artifact(db, artifact_id, user):
    artifact = db.query(models.ModelArtifact).filter_by(id=artifact_id, owner_user_id=user.id).first()
    if not artifact:
        raise HTTPException(status_code=404, detail="Model artifact not found")
    return artifact


def _check_bytes(artifact):
    result = {"artifact_id": artifact.id, "registered_sha256": artifact.sha256,
              "verified": False, "artifact_integrity": "ERROR", "overall": "ERROR",
              "runtime": "UNAVAILABLE", "inference": "NOT_CONFIGURED", "golden_vectors": "NOT_CONFIGURED",
              "behavioral_fingerprint": "NOT_CONFIGURED", "drift": "NOT_CONFIGURED"}
    try:
        digest = compute_file_sha256(get_model_path(artifact.storage_filename))
    except FileNotFoundError:
        return {**result, "reason": "file_not_found"}
    except (ValueError, OSError):
        return {**result, "reason": "artifact_inaccessible"}
    matches = digest == artifact.sha256
    return {**result, "sha256": digest, "verified": matches, "artifact_integrity": "PASS" if matches else "FAIL",
            "overall": "PARTIAL" if matches else "FAILED"}


@router.get("/model-artifacts/{artifact_id}/verify")
def verify_model_artifact(artifact_id: str, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    """Legacy side-effect-free byte check. `verified` refers only to SHA-256."""
    return _check_bytes(_owned_artifact(db, artifact_id, user))


@router.post("/model-artifacts/{artifact_id}/verify")
def record_artifact_check(artifact_id: str, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    from time import monotonic
    started = monotonic()
    result = _check_bytes(_owned_artifact(db, artifact_id, user))
    result["duration_ms"] = round((monotonic() - started) * 1000, 2)
    event = models.AuditEvent(user_id=user.id, operation_id=artifact_id, event_type="model_artifact_check",
                              created_at=datetime.now(timezone.utc),
                              outcome=result["artifact_integrity"], details=result)
    db.add(event)
    db.commit()
    db.refresh(event)
    return {**result, "id": event.id, "checked_at": event.created_at}


@router.get("/model-artifacts/{artifact_id}/checks")
def list_artifact_checks(artifact_id: str, limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
                         db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    _owned_artifact(db, artifact_id, user)
    events = db.query(models.AuditEvent).filter_by(user_id=user.id, operation_id=artifact_id,
        event_type="model_artifact_check").order_by(models.AuditEvent.created_at.desc(),
        models.AuditEvent.id.desc()).offset(offset).limit(limit)
    return [{**e.details, "id": e.id, "checked_at": e.created_at} for e in events]


@router.get("/model-artifacts/{artifact_id}", response_model=ModelArtifactRead)
def get_model_artifact(artifact_id: str, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    artifact = _owned_artifact(db, artifact_id, user)
    event = models.AuditEvent
    latest = db.query(event).filter_by(user_id=user.id, operation_id=artifact_id, event_type="model_artifact_check"
        ).order_by(event.created_at.desc(), event.id.desc()).first()
    return _artifact_read(artifact, latest)


def _artifact_read(artifact, event):
    return ModelArtifactRead.model_validate(artifact).model_copy(update={
        "last_checked_at": event.created_at if event else None,
        "artifact_integrity": event.outcome if event else "NOT_CHECKED",
        "overall": event.details["overall"] if event else "NOT_CONFIGURED",
    })


@router.get("/model-artifacts", response_model=list[ModelArtifactRead])
def list_model_artifacts(
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    artifact, event = models.ModelArtifact, models.AuditEvent
    latest = (db.query(event.id).filter(event.user_id == user.id, event.operation_id == artifact.id,
              event.event_type == "model_artifact_check").order_by(event.created_at.desc(), event.id.desc())
              .limit(1).correlate(artifact).scalar_subquery())
    rows = db.query(artifact, event).outerjoin(event, event.id == latest).filter(
        artifact.owner_user_id == user.id).order_by(artifact.created_at.desc()).all()
    return [_artifact_read(a, e) for a, e in rows]


@router.get("/model-artifacts/{artifact_id}/download")
def download_model_artifact(artifact_id: str, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    artifact = db.query(models.ModelArtifact).filter_by(id=artifact_id, owner_user_id=user.id).first()
    if not artifact:
        raise HTTPException(status_code=404, detail="Model artifact not found")
    path = get_model_path(artifact.storage_filename)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Artifact file not found")
    return StreamingResponse(path.open("rb"), media_type="application/octet-stream",
                             headers={"Content-Disposition": "attachment; filename*=UTF-8''" + quote(artifact.original_filename, safe=""),
                                      "X-Artifact-SHA256": artifact.sha256})


@router.post("/provenance", status_code=201)
def create_provenance(data: ProvenanceCreate, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    _owned_dataset(db, data.dataset_id, user)
    record = models.ProvenanceRecord(owner_user_id=user.id, dataset_id=data.dataset_id,
                                     metadata_json=data.metadata, prediction_status="no_prediction")
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"id": record.id, "dataset_id": record.dataset_id, "metadata": record.metadata_json,
            "prediction_status": record.prediction_status}


@router.post("/provenance/infer", status_code=201)
def create_signed_inference_provenance(
    data: ProvenanceInferenceCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    dataset = _owned_dataset(db, data.dataset_id, user)
    artifact = _owned_artifact(db, data.model_artifact_id, user)
    return provenance_service.run(db, dataset, artifact, user, data)


@router.post("/provenance/challenges", status_code=201)
def issue_provenance_nonce_challenge(
    data: ProvenanceInferenceCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    dataset = _owned_dataset(db, data.dataset_id, user)
    artifact = _owned_artifact(db, data.model_artifact_id, user)
    return provenance_service.issue_challenge(db, dataset, artifact, user, data)


@router.get("/provenance")
def list_provenance(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    records = db.query(models.ProvenanceRecord).filter(
        models.ProvenanceRecord.owner_user_id == user.id
    ).order_by(models.ProvenanceRecord.created_at.desc()).limit(limit).all()
    return [
        {
            "id": item.id,
            "dataset_id": item.dataset_id,
            "metadata": item.metadata_json,
            "prediction_status": item.prediction_status,
            "created_at": item.created_at,
        }
        for item in records
    ]


@router.get("/provenance/{record_id}", response_model=ProvenanceRead)
def get_provenance_record(
    record_id: str,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    record = db.query(models.ProvenanceRecord).filter(
        models.ProvenanceRecord.id == record_id,
        models.ProvenanceRecord.owner_user_id == user.id,
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail="Provenance record not found")
    return record


@router.post("/provenance/{record_id}/verify")
def verify_provenance_record(
    record_id: str,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    record = db.query(models.ProvenanceRecord).filter_by(
        id=record_id, owner_user_id=user.id
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail="Provenance record not found")
    result = provenance_service.verify(db, record, user)
    event = models.AuditEvent(
        user_id=user.id, dataset_id=record.dataset_id, operation_id=record.id,
        event_type="provenance_verification", outcome=result["overall"], details=result,
    )
    try:
        db.add(event)
        db.commit()
        db.refresh(event)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=503, detail="Could not persist verification history") from None
    return {**result, "verification_event_id": event.id, "verified_at": event.created_at}


@router.get("/provenance/{record_id}/checks")
def list_provenance_checks(
    record_id: str,
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    record = db.query(models.ProvenanceRecord).filter_by(
        id=record_id, owner_user_id=user.id
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail="Provenance record not found")
    events = db.query(models.AuditEvent).filter_by(
        user_id=user.id, operation_id=record.id, event_type="provenance_verification",
    ).order_by(models.AuditEvent.created_at.desc(), models.AuditEvent.id.desc()).limit(limit)
    return [{"id": event.id, "created_at": event.created_at, "outcome": event.outcome,
             "result": event.details} for event in events]


@router.post("/distribution-comparisons", status_code=201)
def compare_distributions(data: DistributionCreate, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    reference = _owned_dataset(db, data.reference_dataset_id, user)
    comparison = _owned_dataset(db, data.comparison_dataset_id, user)
    if reference.id == comparison.id:
        raise HTTPException(status_code=422, detail="Select two different datasets for a distribution comparison.")
    for dataset in (reference, comparison):
        if dataset.type != "tabular" or (dataset.format or "").upper() not in {"CSV", "XLSX"}:
            raise HTTPException(
                status_code=422,
                detail="Distribution comparison supports tabular CSV/XLSX datasets only.",
            )
        if not verify_dataset_integrity(dataset):
            raise HTTPException(
                status_code=409,
                detail="A selected dataset source is missing or no longer matches its registered SHA-256.",
            )
    try:
        evidence = distribution_comparison_evidence(reference, comparison)
    except (FileNotFoundError, OSError):
        raise HTTPException(
            status_code=409,
            detail="A selected dataset source became unavailable during analysis.",
        ) from None
    except ValueError:
        raise HTTPException(
            status_code=422,
            detail="The selected tabular schemas could not be aligned safely.",
        ) from None
    # Detect replacement or mutation between the initial integrity check and
    # completion of the reads. Never persist a comparison against unqualified
    # bytes.
    if not verify_dataset_integrity(reference) or not verify_dataset_integrity(comparison):
        raise HTTPException(
            status_code=409,
            detail="A selected dataset source changed during analysis; no comparison was saved.",
        )
    record = models.DistributionComparison(owner_user_id=user.id, reference_dataset_id=reference.id,
                                           comparison_dataset_id=comparison.id, metrics_json={
                                               "format": "dataleakguard.distribution-comparison",
                                               "format_version": 1,
                                               "features": evidence["features"],
                                               "provenance": {
                                                   "status": "verified_when_measured",
                                                   "reference_dataset_id": reference.id,
                                                   "comparison_dataset_id": comparison.id,
                                                   "reference_source_sha256": reference.file_sha256,
                                                   "comparison_source_sha256": comparison.file_sha256,
                                                   "reference_population_size": evidence["reference_population_size"],
                                                   "comparison_population_size": evidence["comparison_population_size"],
                                                   "reference_schema": evidence["reference_schema"],
                                                   "comparison_schema": evidence["comparison_schema"],
                                               },
                                           })
    db.add(record)
    db.commit()
    db.refresh(record)
    return _distribution_comparison_response(record)


@router.get("/distribution-comparisons")
def list_distribution_comparisons(
    limit: int = Query(default=100, ge=1, le=500),
    skip: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    records = db.query(models.DistributionComparison).filter(
        models.DistributionComparison.owner_user_id == user.id
    ).order_by(
        models.DistributionComparison.created_at.desc(),
        models.DistributionComparison.id.desc(),
    ).offset(skip).limit(limit).all()
    return [_distribution_comparison_response(item) for item in records]


@router.post(
    "/datasets/{dataset_id}/distribution-analysis",
    response_model=PartitionDistributionRead,
    status_code=201,
    tags=["distribution"],
)
def analyze_dataset_partitions(
    dataset_id: str,
    data: PartitionDistributionCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    """Compare two user-selected labels in an owned dataset's configured split."""
    dataset = _owned_dataset(db, dataset_id, user)
    if dataset.type != "tabular" or (dataset.format or "").upper() not in {"CSV", "XLSX"}:
        raise HTTPException(
            status_code=422,
            detail="Within-dataset partition analysis supports tabular CSV/XLSX datasets only",
        )
    if not verify_dataset_integrity(dataset):
        raise HTTPException(
            status_code=409,
            detail="The stored source file is missing or no longer matches its registered SHA-256.",
        )
    try:
        result = compare_dataset_partitions(
            dataset,
            reference_partition=data.reference_partition,
            comparison_partition=data.comparison_partition,
        )
    except (FileNotFoundError, OSError, ValueError) as exc:
        if isinstance(exc, (FileNotFoundError, OSError)):
            raise HTTPException(
                status_code=409,
                detail="The selected dataset source became unavailable during analysis.",
            ) from None
        raise HTTPException(status_code=422, detail=str(exc)) from None
    if (
        not verify_dataset_integrity(dataset)
        or result.get("partition_configuration_sha256")
        != partition_configuration_sha256(dataset.profile)
    ):
        raise HTTPException(
            status_code=409,
            detail="The dataset source or partition configuration changed during analysis; no result was saved.",
        )

    event = record_user_event(
        db,
        user_id=user.id,
        dataset_id=dataset.id,
        event_type="partition_distribution_analysis",
        outcome="completed",
        title="Partition distribution analysis completed",
        message="Completed within-dataset partition distribution analysis.",
        details={
            "analysis_type": "within_dataset_partition_distribution",
            "source_file_sha256": dataset.file_sha256,
            "result": result,
        },
    )
    return PartitionDistributionRead(
        id=event.id,
        dataset_id=dataset.id,
        created_at=event.created_at.isoformat() if event.created_at else "",
        result=result,
    )


@router.get(
    "/datasets/{dataset_id}/distribution-analysis",
    response_model=PartitionDistributionRead,
    tags=["distribution"],
)
def get_latest_partition_distribution_analysis(
    dataset_id: str,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    """Return the latest persisted within-dataset partition comparison."""
    dataset = _owned_dataset(db, dataset_id, user)
    if not verify_dataset_integrity(dataset):
        raise HTTPException(
            status_code=409,
            detail="The stored source file is missing or no longer matches its registered SHA-256.",
        )
    event = db.query(models.AuditEvent).filter(
        models.AuditEvent.user_id == user.id,
        models.AuditEvent.dataset_id == dataset.id,
        models.AuditEvent.event_type == "partition_distribution_analysis",
        models.AuditEvent.outcome == "completed",
    ).order_by(models.AuditEvent.created_at.desc(), models.AuditEvent.id.asc()).first()
    if event is None or not isinstance(event.details, dict):
        raise HTTPException(status_code=404, detail="No partition distribution analysis is available.")
    result = event.details.get("result")
    if not isinstance(result, dict):
        raise HTTPException(status_code=409, detail="Persisted distribution analysis is incomplete.")
    if result.get("source_file_sha256") != dataset.file_sha256:
        raise HTTPException(
            status_code=409,
            detail="The persisted analysis is stale because the registered dataset hash changed.",
        )
    if (
        result.get("partition_configuration_sha256")
        != partition_configuration_sha256(dataset.profile)
    ):
        raise HTTPException(
            status_code=409,
            detail="The persisted analysis is stale because its partition or feature configuration changed.",
        )
    return PartitionDistributionRead(
        id=event.id,
        dataset_id=dataset.id,
        created_at=event.created_at.isoformat() if event.created_at else "",
        result=result,
    )


@router.post("/impact-metrics", status_code=201)
def create_impact(data: ImpactCreate, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    _owned_dataset(db, data.dataset_id, user)
    metrics = impact_metrics(db, data.dataset_id)
    record = models.ImpactMetric(owner_user_id=user.id, dataset_id=data.dataset_id, metrics_json=metrics)
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"id": record.id, "dataset_id": data.dataset_id, "metrics": metrics,
            "analysis": impact_analysis(
                db, data.dataset_id, record.id,
                record.created_at.isoformat() if record.created_at else None,
                 data.repair_operation_id,
            ),
            "model_evaluation_references": _model_evaluation_evidence(db, user.id, data.dataset_id)}


@router.get("/impact-metrics/{dataset_id}")
def get_impact(
    dataset_id: str,
    repair_operation_id: str | None = Query(None, min_length=1, max_length=128),
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    _owned_dataset(db, dataset_id, user)
    record = db.query(models.ImpactMetric).filter(
        models.ImpactMetric.dataset_id == dataset_id,
        models.ImpactMetric.owner_user_id == user.id,
    ).order_by(models.ImpactMetric.created_at.desc()).first()
    if record is None:
        metrics = impact_metrics(db, dataset_id)
        record = models.ImpactMetric(
            owner_user_id=user.id, dataset_id=dataset_id, metrics_json=metrics
        )
        db.add(record)
        db.commit()
        db.refresh(record)
    legacy_metrics = (
        {key: value for key, value in record.metrics_json.items() if key != "analysis_verification"}
        if isinstance(record.metrics_json, dict)
        else record.metrics_json
    )
    return {"id": record.id, "dataset_id": dataset_id, "metrics": legacy_metrics,
            "analysis": impact_analysis(
                db, dataset_id, record.id,
                record.created_at.isoformat() if record.created_at else None,
                 repair_operation_id,
            ),
            "model_evaluation_references": _model_evaluation_evidence(db, user.id, dataset_id)}


@router.post("/impact-metrics/{dataset_id}/verify")
def verify_impact_artifact(
    dataset_id: str,
    data: ImpactVerificationCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    dataset = _owned_dataset(db, dataset_id, user)
    operation = db.query(models.RepairRecord).filter_by(
        id=data.repair_operation_id,
        dataset_id=dataset.id,
        status="completed",
    ).first()
    if operation is None:
        raise HTTPException(status_code=404, detail="Selected repair operation was not found.")
    return {
        "dataset_id": dataset.id,
        "analysis": verify_selected_artifact(db, dataset, operation),
    }


@router.post("/reports", status_code=201)
def create_report(data: ReportCreate, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    if data.dataset_id:
        _owned_dataset(db, data.dataset_id, user)
    if data.repair_operation_id and not data.dataset_id:
        raise HTTPException(status_code=422, detail="A dataset scope is required when selecting a repair artifact.")
    has_baseline = data.baseline_evaluation_id is not None
    has_corrected = data.corrected_evaluation_id is not None
    if has_baseline != has_corrected:
        raise HTTPException(status_code=422, detail="Select both baseline and corrected evaluations.")
    if data.comparison_mode is not None and not has_baseline:
        raise HTTPException(status_code=422, detail="A comparison purpose requires selected baseline and corrected evaluations.")
    if (has_baseline or data.comparison_mode) and not data.dataset_id:
        raise HTTPException(status_code=422, detail="A dataset scope is required for evaluation comparison evidence.")
    comparison = None
    if has_baseline and has_corrected:
        if data.baseline_evaluation_id == data.corrected_evaluation_id:
            raise HTTPException(status_code=422, detail="Baseline and corrected evaluations must be different records.")
        baseline = db.query(models.ModelEvaluation).filter_by(
            id=data.baseline_evaluation_id, owner_user_id=user.id,
            dataset_id=data.dataset_id, status="completed",
        ).first()
        corrected = db.query(models.ModelEvaluation).filter_by(
            id=data.corrected_evaluation_id, owner_user_id=user.id,
            dataset_id=data.dataset_id, status="completed",
        ).first()
        if baseline is None or corrected is None:
            raise HTTPException(status_code=404, detail="Selected completed evaluations were not found in this dataset scope.")
        if data.repair_operation_id:
            scoped_analysis = impact_analysis(
                db, data.dataset_id, repair_operation_id=data.repair_operation_id
            )
            if scoped_analysis.get("selected_repaired_artifact", {}).get("status") != "verified":
                raise HTTPException(status_code=409, detail="Selected repair artifact scope is not verified.")
            lineage_ids = scoped_analysis.get("repair_lineage", {}).get("operation_ids", [])
            lineage_ids = lineage_ids if isinstance(lineage_ids, list) else []
            lineage_operations = db.query(models.RepairRecord).filter(
                models.RepairRecord.dataset_id == data.dataset_id,
                models.RepairRecord.id.in_(lineage_ids or [""]),
            ).all()
            allowed_source_hashes = {
                scoped_analysis.get("original_artifact", {}).get("sha256"),
                scoped_analysis.get("selected_repaired_artifact", {}).get("sha256"),
                *(operation.output_file_sha256 for operation in lineage_operations),
            }
            allowed_source_hashes.discard(None)
            for evaluation in (baseline, corrected):
                metrics = evaluation.metrics_json if isinstance(evaluation.metrics_json, dict) else {}
                evidence = metrics.get("evaluation_evidence")
                source = evidence.get("source") if isinstance(evidence, dict) else None
                if not isinstance(source, dict):
                    continue
                source_operation_id = source.get("operation_id")
                source_hash = source.get("sha256") or source.get("source_sha256")
                if source_operation_id and source_operation_id not in lineage_ids:
                    raise HTTPException(status_code=409, detail="Selected evaluation references a different repair branch.")
                if source_hash and source_hash not in allowed_source_hashes:
                    raise HTTPException(status_code=409, detail="Selected evaluation artifact is outside the selected repair lineage.")
        comparison = compare_evaluations(
            db, baseline.id, corrected.id, user.id,
            data.comparison_mode or "strict_identical_population",
        )
    record = models.ReportMetadata(
        owner_user_id=user.id, dataset_id=data.dataset_id, title=data.title,
        format="json", content_json={},
    )
    db.add(record)
    db.flush()
    payload = privacy_safe_report_copy(report_payload(
        db, user.id, data.dataset_id,
        report_id=record.id,
        repair_operation_id=data.repair_operation_id,
        comparison=comparison,
    ))
    try:
        serialized_payload = json.dumps(
            payload, ensure_ascii=False, allow_nan=False, default=str
        ).encode("utf-8")
    except (TypeError, ValueError):
        db.rollback()
        raise HTTPException(status_code=409, detail="Selected evidence cannot be serialized as a finite report snapshot.") from None
    if len(serialized_payload) > MAX_ASSURANCE_REPORT_BYTES:
        db.rollback()
        raise HTTPException(status_code=413, detail="Assurance report exceeds the 16 MiB snapshot limit.")
    record.content_json = payload
    db.commit()
    db.refresh(record)
    return {
        "id": record.id,
        "title": record.title,
        "format": record.format,
        "created_at": record.created_at,
        "dataset_id": record.dataset_id,
        "content": payload,
    }


@router.get("/reports")
def list_reports(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    records = db.query(models.ReportMetadata).filter(
        models.ReportMetadata.owner_user_id == user.id
    ).order_by(models.ReportMetadata.created_at.desc()).limit(limit).all()
    return [
        {
            "id": item.id,
            "title": item.title,
            "format": item.format,
            "created_at": item.created_at,
            "dataset_id": item.dataset_id,
            "content": privacy_safe_report_copy(item.content_json),
        }
        for item in records
    ]


@router.get("/reports/{report_id}")
def get_report(
    report_id: str,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    record = db.query(models.ReportMetadata).filter(
        models.ReportMetadata.id == report_id,
        models.ReportMetadata.owner_user_id == user.id,
    ).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return {
        "id": record.id,
        "title": record.title,
        "format": record.format,
        "created_at": record.created_at,
        "dataset_id": record.dataset_id,
        "content": privacy_safe_report_copy(record.content_json),
    }


@router.delete("/reports/{report_id}", status_code=204)
def delete_report(
    report_id: str,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    record = db.query(models.ReportMetadata).filter(
        models.ReportMetadata.id == report_id,
        models.ReportMetadata.owner_user_id == user.id,
    ).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Report not found")
    db.delete(record)
    db.commit()


@router.get("/reports/{report_id}/download")
def download_report(report_id: str, format: str = "json", db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    report = db.query(models.ReportMetadata).filter_by(id=report_id, owner_user_id=user.id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    safe_content = privacy_safe_report_copy(report.content_json)
    try:
        persisted_json = json.dumps(
            safe_content, ensure_ascii=False, allow_nan=False, default=str
        ).encode("utf-8")
    except (TypeError, ValueError):
        raise HTTPException(status_code=409, detail="Persisted report evidence is malformed.") from None
    if len(persisted_json) > MAX_ASSURANCE_REPORT_BYTES:
        raise HTTPException(status_code=413, detail="Persisted report exceeds the bounded export limit.")

    def bounded(body: bytes) -> bytes:
        if len(body) > 32 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Rendered report exceeds the 32 MiB export limit.")
        return body

    selected_format = format.lower()
    if selected_format == "html":
        body = bounded(report_html(report.title, safe_content).encode("utf-8"))
        return Response(body, media_type="text/html", headers={"Content-Disposition": f'attachment; filename="{report.id}.html"'})
    if selected_format == "pdf":
        body = bounded(report_pdf(report.title, safe_content))
        return Response(body, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{report.id}.pdf"'})
    if selected_format == "csv":
        body = bounded(report_csv(safe_content))
        return Response(body, media_type="text/csv; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="{report.id}.csv"'})
    if selected_format != "json":
        raise HTTPException(status_code=400, detail="format must be json, html, pdf, or csv")
    body = bounded(json.dumps(safe_content, indent=2, ensure_ascii=False, allow_nan=False, default=str).encode("utf-8"))
    return Response(body, media_type="application/json", headers={"Content-Disposition": f'attachment; filename="{report.id}.json"'})


@router.post("/model-evaluations", response_model=ModelEvaluationRead, status_code=201)
async def create_model_evaluation(
    data: ModelEvaluationCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    _owned_dataset(db, data.dataset_id, user)
    model_artifact = db.query(models.ModelArtifact).filter_by(id=data.model_artifact_id, owner_user_id=user.id).first()
    if not model_artifact:
        raise HTTPException(status_code=404, detail="Model artifact not found")

    validation = validate_evaluation_prerequisites(db, data.model_artifact_id, data.dataset_id, data.target_column, user.id)
    if not validation["valid"]:
        raise HTTPException(status_code=422, detail=f"Prerequisites not met: {', '.join(validation['errors'])}")

    evaluation = create_evaluation_config(
        db, user.id, data.model_artifact_id, data.dataset_id,
        data.evaluation_type, data.split_strategy, data.split_config, data.target_column
    )
    return evaluation


@router.get("/model-evaluations/capabilities")
def get_evaluation_capabilities(user: models.User = Depends(get_current_user)):
    """Expose only explicitly enabled execution capabilities."""
    return {
        "fixed_model_evaluation": True,
        "controlled_training": os.environ.get("MODEL_WORKER_TRAINING_ENABLED", "").lower() == "true",
        "supported_training_estimators": ["logistic_regression", "linear_regression"],
        "training_worker": "isolated Docker worker; requires a reviewed image containing controlled_fit",
        "unsupported": ["arbitrary training scripts", "retraining uploaded ONNX/TorchScript models",
                        "categorical feature encoding", "generated evaluation splits"],
    }


@router.post("/model-evaluations/train", status_code=201)
def train_and_evaluate_model(
    data: ModelTrainingCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    """Run the fixed allowlist controlled fit in the isolated worker, then evaluate held-out rows."""
    trained = train_controlled_linear(db, user.id, data)
    task = data.task_type
    interpretation = "regression_scalar" if task == "regression" else "multiclass_logits"
    split_config = {
        "feature_columns": data.feature_columns,
        "input_name": "input",
        "input_dtype": "float32",
        "task_type": task,
        "output_interpretation": interpretation,
        "class_labels": data.class_labels or [],
        "architecture": "linear-f32-v1",
        "batch_size": 64,
        "split_column": data.partition_column,
        "train_label": data.train_label,
        "test_label": data.test_label,
        "source_operation_id": data.source_operation_id,
        "experiment_type": "controlled_retraining",
    }
    evaluation = create_evaluation_config(
        db, user.id, trained.id, data.dataset_id,
        "post_remediation" if data.source_operation_id else "baseline",
        "existing", split_config, data.target_column,
    )
    evaluation = execute_evaluation(db, evaluation.id, user.id)
    return {
        "model": ModelArtifactRead.model_validate(trained),
        "evaluation": ModelEvaluationRead.model_validate(evaluation),
        "training_experiment": trained.metadata_json.get("dlcv_training"),
    }


@router.get("/model-evaluations/import/template")
def external_evaluation_import_template(user: models.User = Depends(get_current_user)):
    return {
        "schema_version": "1.0",
        "description": "Example only. Replace all example identities, hashes, row IDs and values before validation.",
        "required": [
            "external_experiment_id", "evaluation_name", "model_artifact_id", "model_sha256",
            "dataset_id", "dataset_sha256", "evaluation_partition", "partition_column",
            "task_type", "target_column", "evaluated_samples",
        ],
        "optional": [
            "source_operation_id", "class_labels", "feature_columns", "output_interpretation",
            "metric_definitions", "metrics", "predictions", "external_framework",
            "external_framework_version", "evaluated_at", "preprocessing", "training", "notes",
        ],
        "prediction_record": {"row_id": "0", "target": "example-label", "prediction": "example-label",
                              "scores": [0.7, 0.3]},
        "payload_template": {
            "schema_version": "1.0",
            "external_experiment_id": "REPLACE_WITH_UNIQUE_EXPERIMENT_ID",
            "evaluation_name": "EXAMPLE_ONLY",
            "model_artifact_id": "REPLACE_WITH_OWNED_MODEL_ID",
            "model_sha256": "0" * 64,
            "dataset_id": "REPLACE_WITH_OWNED_DATASET_ID",
            "dataset_sha256": "0" * 64,
            "evaluation_partition": "test",
            "partition_column": "REPLACE_WITH_PARTITION_COLUMN",
            "task_type": "regression",
            "target_column": "REPLACE_WITH_TARGET_COLUMN",
            "evaluated_samples": 1,
            "metrics": {"mae": 0.0},
            "external_framework": "EXAMPLE_ONLY",
        },
        "evidence_modes": {
            "predictions": "Supplied predictions and targets are aligned to the selected dataset partition; metrics are recalculated locally. Prediction origin remains external.",
            "metrics_only": "Externally reported metrics are preserved but are not independently recalculated.",
        },
        "example_only": True,
    }


@router.post("/model-evaluations/import/validate")
async def validate_external_evaluation_import(
    request: Request,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    payload = await _read_external_import(request)
    return validate_external_import(db, user.id, payload)


@router.post("/model-evaluations/import", response_model=ModelEvaluationRead, status_code=201)
async def import_external_evaluation(
    request: Request,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    body = await request.body()
    if len(body) > MAX_IMPORT_BYTES:
        raise HTTPException(status_code=413, detail="External evaluation import exceeds the 1 MiB limit.")
    try:
        data = ExternalEvaluationConfirm.model_validate_json(body)
    except Exception as exc:
        from pydantic import ValidationError
        if isinstance(exc, ValidationError):
            raise HTTPException(status_code=422, detail=exc.errors(include_url=False)) from None
        raise HTTPException(status_code=400, detail="Invalid import confirmation payload.") from None
    current = validate_external_import(db, user.id, data.payload)
    if not hmac.compare_digest(current["validation_digest"], data.validation_digest.lower()):
        raise HTTPException(status_code=409, detail="Import changed after validation; validate the current payload again.")
    return persist_external_import(db, user.id, data.payload, current)


@router.post("/model-evaluations/{evaluation_id}/execute", response_model=ModelEvaluationRead)
def execute_model_evaluation(
    evaluation_id: str,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    evaluation = execute_evaluation(db, evaluation_id, user.id)
    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    return evaluation


@router.get("/model-evaluations/{evaluation_id}", response_model=ModelEvaluationRead)
def get_model_evaluation(
    evaluation_id: str,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    evaluation = get_evaluation(db, evaluation_id, user.id)
    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    return evaluation


@router.get("/model-evaluations", response_model=list[ModelEvaluationRead])
def list_model_evaluations(
    model_artifact_id: str | None = Query(None),
    dataset_id: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(25, ge=1, le=100),
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    return list_evaluations(db, user.id, model_artifact_id, dataset_id, skip, limit)


@router.post("/model-evaluations/compare", response_model=ModelEvaluationComparisonRead, status_code=201)
def compare_model_evaluations(
    data: ModelEvaluationComparisonCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    comparison = compare_evaluations(
        db,
        data.baseline_evaluation_id,
        data.corrected_evaluation_id,
        user.id,
        data.comparison_mode,
    )
    if not comparison:
        raise HTTPException(status_code=422, detail="Cannot compare: both evaluations must be completed with actual metrics")
    return comparison


@router.get("/model-evaluations/compare/{comparison_id}", response_model=ModelEvaluationComparisonRead)
def get_model_evaluation_comparison(
    comparison_id: str,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    comparison = db.query(models.ModelEvaluationComparison).filter_by(id=comparison_id, owner_user_id=user.id).first()
    if not comparison:
        raise HTTPException(status_code=404, detail="Comparison not found")
    return comparison
