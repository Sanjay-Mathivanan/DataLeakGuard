"""Actual inference provenance built on Model Integrity's isolated worker."""
import base64
import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from sqlalchemy import update

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.db import models
from app.services import model_behavior_service
from app.services.provenance_signing import (
    CANONICALIZATION_VERSION, SigningUnavailable, canonical_bytes, provider,
    sha256_json, trusted_public_key, verify_signature,
)
from app.utils.artifact_storage import get_model_path


def _now():
    return datetime.now(timezone.utc)


def _request_binding(dataset, artifact, user, request):
    return sha256_json({
        "owner_id": user.id, "dataset_id": dataset.id, "model_artifact_id": artifact.id,
        "architecture": request.architecture,
        "vectors": [v.model_dump(mode="json") for v in request.vectors],
        "preprocessing": request.preprocessing, "inference_config": request.inference_config,
    })


def issue_challenge(db, dataset, artifact, user, request):
    nonce = secrets.token_urlsafe(32)
    created = _now()
    expires = created + timedelta(minutes=5)
    digest = hashlib.sha256(nonce.encode("ascii")).hexdigest()
    event = models.AuditEvent(
        id=str(uuid.uuid4()), user_id=user.id, dataset_id=dataset.id, operation_id=artifact.id,
        event_type="provenance_nonce_challenge", outcome="ISSUED",
        deduplication_key=f"provenance-nonce:{digest}",
        details={"request_sha256": _request_binding(dataset, artifact, user, request),
                 "expires_at": expires.isoformat()},
        created_at=created,
    )
    try:
        db.add(event)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(503, detail={"code": "NONCE_GENERATION_COLLISION"}) from None
    return {"nonce_challenge": nonce, "expires_at": expires.isoformat(), "algorithm": "secrets.token_urlsafe"}


def _consume_challenge(db, dataset, artifact, user, request):
    nonce = request.nonce_challenge
    if not nonce:
        raise HTTPException(422, detail={"code": "NONCE_CHALLENGE_REQUIRED"})
    digest = hashlib.sha256(nonce.encode("ascii")).hexdigest()
    event = db.query(models.AuditEvent).filter_by(
        user_id=user.id, event_type="provenance_nonce_challenge",
        operation_id=artifact.id, dataset_id=dataset.id,
        deduplication_key=f"provenance-nonce:{digest}",
    ).first()
    if not event:
        raise HTTPException(409, detail={"code": "NONCE_CHALLENGE_INVALID"})
    try:
        expires = datetime.fromisoformat(event.details["expires_at"])
        if expires <= _now():
            raise HTTPException(409, detail={"code": "NONCE_CHALLENGE_EXPIRED"})
        if event.details.get("request_sha256") != _request_binding(dataset, artifact, user, request):
            raise HTTPException(409, detail={"code": "NONCE_CHALLENGE_REQUEST_MISMATCH"})
        changed = db.execute(
            update(models.AuditEvent)
            .where(models.AuditEvent.id == event.id, models.AuditEvent.outcome == "ISSUED")
            .values(outcome="CONSUMED")
        ).rowcount
        if changed != 1:
            db.rollback()
            raise HTTPException(409, detail={"code": "NONCE_REPLAY_REJECTED"})
        db.commit()
        db.refresh(event)
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise HTTPException(503, detail={"code": "NONCE_CONSUMPTION_FAILED"}) from None
    return nonce, event


def run(db, dataset, artifact, user, request):
    nonce, nonce_event = _consume_challenge(db, dataset, artifact, user, request)
    vectors = [v.model_dump(mode="json") for v in request.vectors]
    execution = model_behavior_service.infer(db, artifact, user, vectors, request.architecture)
    run_data = execution["data"]
    if run_data["inference"] != "PASS" or run_data["artifact_integrity"] != "PASS":
        raise HTTPException(503, detail={"code": "INFERENCE_FAILED", "inference_run_id": execution["id"],
                                         "status": run_data["inference"], "worker_error": run_data.get("error")})
    outputs = [{"id": item["id"], "output": item["output"]} for item in run_data["vectors"]]
    input_hash = sha256_json(vectors)
    output_hash = sha256_json(outputs)
    configuration = {
        "schema_version": "provenance-config-v1",
        "preprocessing": request.preprocessing,
        "inference": request.inference_config,
        "dataset_context": {"id": dataset.id, "used_as_model_input": False},
    }
    config_hash = sha256_json(configuration)
    created_at = _now()
    try:
        signer = provider()
    except Exception:
        raise HTTPException(503, detail={"code": "PROVENANCE_SIGNING_UNAVAILABLE",
                                         "inference_run_id": execution["id"]}) from None
    payload = {
        "schema_version": "provenance-evidence-v1",
        "canonicalization": CANONICALIZATION_VERSION,
        "record_id": str(uuid.uuid4()),
        "owner_id": user.id,
        "dataset_id": dataset.id,
        "model_artifact_id": artifact.id,
        "model_version": artifact.version,
        "model_format": artifact.format,
        "artifact_sha256": run_data["actual_sha256"],
        "inference_run_id": execution["id"],
        "input_schema": "named-tensors-v1",
        "inputs": vectors,
        "outputs": outputs,
        "input_sha256": input_hash,
        "output_sha256": output_hash,
        "configuration": configuration,
        "configuration_sha256": config_hash,
        "nonce": nonce,
        "nonce_expires_at": nonce_event.details["expires_at"],
        "created_at": created_at.isoformat(),
        "signature_algorithm": "Ed25519",
        "signing_key_id": signer.key_id,
    }
    payload_bytes = canonical_bytes(payload)
    try:
        signature = base64.b64encode(signer.sign(payload_bytes)).decode("ascii")
    except Exception:
        raise HTTPException(503, detail={"code": "PROVENANCE_SIGNING_UNAVAILABLE",
                                         "inference_run_id": execution["id"]}) from None
    evidence = {
        "schema_version": "provenance-record-v1",
        "signed_payload": payload,
        "payload_sha256": hashlib.sha256(payload_bytes).hexdigest(),
        "signature": signature,
        "signature_algorithm": "Ed25519",
        "signing_key_id": signer.key_id,
        "nonce_status": "CONSUMED",
        "artifact_integrity": "PASS",
        "inference_execution": "INFERENCE_SUCCESS",
        "signature_validity": "SIGNED",
    }
    record = models.ProvenanceRecord(
        id=payload["record_id"], owner_user_id=user.id, dataset_id=dataset.id,
        metadata_json=evidence, prediction_status="signed_inference",
        created_at=created_at,
    )
    try:
        nonce_event.details = {**nonce_event.details, "record_id": record.id}
        db.add(record)
        db.commit()
        db.refresh(record)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, detail={"code": "NONCE_REPLAY_REJECTED"}) from None
    except Exception:
        db.rollback()
        raise HTTPException(503, detail={"code": "PROVENANCE_PERSISTENCE_FAILED"}) from None
    return {
        "id": record.id, "dataset_id": dataset.id, "model_artifact_id": artifact.id,
        "prediction_status": "signed_inference", "created_at": created_at.isoformat(),
        "prediction": outputs, "evidence": evidence,
    }


def verify(db, record, user):
    evidence = record.metadata_json or {}
    if evidence.get("schema_version") != "provenance-record-v1":
        return {"record_id": record.id, "inference_execution": "NOT_VERIFIED",
                "artifact_integrity": "NOT_CHECKED", "signature_validity": "LEGACY_METADATA_ONLY",
                "replay_protection": "NOT_CHECKED", "overall": "NOT_VERIFIED"}
    payload = evidence.get("signed_payload")
    key_trusted = False
    supported_payload = False
    key_id = evidence.get("signing_key_id", "")
    try:
        trusted_public_key(key_id)
        key_trusted = True
    except SigningUnavailable:
        pass
    if not isinstance(payload, dict):
        signature_valid = False
    else:
        try:
            payload_bytes = canonical_bytes(payload)
            supported_algorithm = (evidence.get("signature_algorithm") == "Ed25519"
                                   and payload.get("signature_algorithm") == "Ed25519"
                                   and evidence.get("signing_key_id") == payload.get("signing_key_id"))
            supported_schema = (payload.get("schema_version") == "provenance-evidence-v1"
                                and payload.get("canonicalization") == CANONICALIZATION_VERSION)
            supported_payload = supported_schema and supported_algorithm
            signature_valid = (
                supported_schema
                and hashlib.sha256(payload_bytes).hexdigest() == evidence.get("payload_sha256")
                and sha256_json(payload.get("inputs")) == payload.get("input_sha256")
                and sha256_json(payload.get("outputs")) == payload.get("output_sha256")
                and sha256_json(payload.get("configuration")) == payload.get("configuration_sha256")
                and payload.get("owner_id") == user.id
                and payload.get("record_id") == record.id
                and payload.get("dataset_id") == record.dataset_id
                and supported_algorithm
                and key_trusted
                and verify_signature(key_id, payload_bytes, evidence.get("signature", ""))
            )
        except (ValueError, TypeError):
            signature_valid = False

    artifact_status = "ERROR"
    execution_status = "INFERENCE_SUCCESS"
    replay_status = "ERROR"
    try:
        artifact = db.query(models.ModelArtifact).filter_by(
            id=payload.get("model_artifact_id"), owner_user_id=user.id
        ).first()
        if artifact:
            from app.utils.file_storage import compute_file_sha256
            digest = compute_file_sha256(get_model_path(artifact.storage_filename))
            artifact_status = "PASS" if digest == payload.get("artifact_sha256") == artifact.sha256 else "FAIL"
        else:
            artifact_status = "FAIL"
        nonce_digest = hashlib.sha256(payload["nonce"].encode("ascii")).hexdigest()
        nonce_record = db.query(models.AuditEvent).filter_by(
            user_id=user.id, event_type="provenance_nonce_challenge", outcome="CONSUMED",
            deduplication_key=f"provenance-nonce:{nonce_digest}",
        ).first()
        valid_binding = (nonce_record is not None and nonce_record.details.get("record_id") == record.id
                         and nonce_record.operation_id == payload.get("model_artifact_id")
                         and nonce_record.dataset_id == payload.get("dataset_id"))
        expiry = datetime.fromisoformat(payload["nonce_expires_at"])
        consumed_at = nonce_record.created_at if nonce_record else None
        if consumed_at and consumed_at.tzinfo is None:
            consumed_at = consumed_at.replace(tzinfo=timezone.utc)
        replay_status = "PASS" if valid_binding and consumed_at and consumed_at <= expiry else "FAIL"
    except Exception:
        artifact_status = artifact_status if artifact_status != "ERROR" else "ERROR"
        replay_status = "ERROR"
    signature_status = "PASS" if signature_valid else (
        "ERROR" if not key_trusted or not supported_payload else "FAIL"
    )
    if signature_valid and artifact_status == "PASS" and replay_status == "PASS":
        overall = "VERIFIED"
    elif "ERROR" in {signature_status, artifact_status, replay_status}:
        overall = "ERROR"
    else:
        overall = "TAMPERED"
    return {"record_id": record.id, "inference_execution": execution_status,
            "artifact_integrity": artifact_status, "signature_validity": signature_status,
            "replay_protection": replay_status, "overall": overall}
