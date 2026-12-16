"""Owner-scoped, versioned behavioral records using the existing audit store.

No schema migration or changes to registered artifacts. A fresh record is created
for each approved vector set/baseline and each execution; completed runs are immutable.
"""
import hashlib
import time
import uuid
from datetime import datetime, timezone

from fastapi import HTTPException

from app.db import models
from app.services.docker_model_worker import DockerWorker, WorkerError, MAX_ARTIFACT
from app.services.model_comparison import (
    validate_output, fingerprint, compare, drift_status, NORMALIZATION_VERSION, FINGERPRINT_VERSION,
)
from app.utils.artifact_storage import get_model_path

KINDS = {"model_inference", "model_golden_set", "model_fingerprint", "model_behavior_check", "model_drift"}


def view(event):
    stamp = event.created_at
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return {"id": event.id, "artifact_id": event.operation_id, "kind": event.event_type,
            "created_at": stamp.isoformat(), "status": event.outcome, "data": event.details}


def save(db, artifact, user, kind, status, data):
    event = models.AuditEvent(id=str(uuid.uuid4()), user_id=user.id, operation_id=artifact.id,
                             event_type=kind, outcome=status, details=data, created_at=datetime.now(timezone.utc))
    try:
        db.add(event)
        db.commit()
        db.refresh(event)
    except Exception:
        db.rollback()
        raise
    return event


def history(db, artifact, user, kind=None, limit=50, offset=0):
    query = db.query(models.AuditEvent).filter(
        models.AuditEvent.user_id == user.id, models.AuditEvent.operation_id == artifact.id,
        models.AuditEvent.event_type.in_([kind] if kind else KINDS))
    return [view(e) for e in query.order_by(models.AuditEvent.created_at.desc(), models.AuditEvent.id.desc())
            .offset(offset).limit(limit)]


def get_record(db, artifact, user, identifier, kind):
    event = db.query(models.AuditEvent).filter_by(id=identifier, user_id=user.id,
        operation_id=artifact.id, event_type=kind).first()
    if not event:
        raise HTTPException(404, "Model record not found")
    return event


def golden_set(db, artifact, user, request):
    if artifact.format == "PyTorch" and request.architecture != "linear-f32-v1":
        raise HTTPException(422, "PyTorch requires supported architecture linear-f32-v1")
    data = request.model_dump()
    data.update({"schema_version": "golden-set-v1", "normalization": NORMALIZATION_VERSION,
                 "approved_by": user.id, "model_version": artifact.version, "format": artifact.format})
    return view(save(db, artifact, user, "model_golden_set", "APPROVED", data))


def infer(db, artifact, user, vectors, architecture):
    if artifact.format not in {"ONNX", "PyTorch", "TorchScript"}:
        raise HTTPException(422, "Registered format is unsupported")
    if artifact.format == "PyTorch" and architecture != "linear-f32-v1":
        raise HTTPException(422, "PyTorch requires supported architecture linear-f32-v1")
    result = {"schema_version": "inference-v1", "model_version": artifact.version, "format": artifact.format,
              "registered_sha256": artifact.sha256, "architecture": architecture, "inputs": vectors,
              "artifact_integrity": "NOT_CHECKED", "runtime_status": "UNAVAILABLE", "inference": "NOT_CONFIGURED",
              "overall": "NOT_CHECKED", "vectors": [], "runtime": None}
    event = save(db, artifact, user, "model_inference", "RUNNING", result)
    start = time.monotonic()
    try:
        # Single read -> hash -> immutable byte snapshot -> stdin. No later reopen,
        # no host paths or environment credentials sent to the container.
        with get_model_path(artifact.storage_filename).open("rb") as stream:
            data = stream.read(MAX_ARTIFACT + 1)
        digest = hashlib.sha256(data).hexdigest()
        result["actual_sha256"] = digest
        if len(data) > MAX_ARTIFACT or digest != artifact.sha256 or len(data) != artifact.size_bytes:
            result.update(artifact_integrity="FAIL", overall="FAILED")
            raise WorkerError("ARTIFACT_MISMATCH")
        result["artifact_integrity"] = "PASS"
        output = DockerWorker().predict(data, digest, artifact.format, vectors, architecture)
        for vector in output["vectors"]:
            if vector.get("status") == "PASS":
                validate_output(vector["output"])
            elif vector.get("status") != "ERROR":
                raise WorkerError("INVALID_WORKER_RESPONSE")
        result.update(vectors=output["vectors"], runtime=output["runtime"], execution=output["execution"],
                      runtime_status="AVAILABLE",
                      inference="PASS" if all(v["status"] == "PASS" for v in output["vectors"]) else "ERROR")
        result["overall"] = "PARTIAL" if result["inference"] == "PASS" else "ERROR"
    except WorkerError as exc:
        result["error"] = exc.code
        if result["overall"] != "FAILED":
            unavailable = exc.code in {"WORKER_NOT_CONFIGURED", "DOCKER_UNAVAILABLE", "ISOLATION_UNSUPPORTED",
                                       "UNTRUSTED_IMAGE", "ISOLATION_MISMATCH"}
            result.update(overall="PARTIAL" if unavailable and result["artifact_integrity"] == "PASS" else "ERROR",
                          inference="NOT_CONFIGURED" if unavailable else "ERROR",
                          runtime_status="UNAVAILABLE" if unavailable else "ERROR")
    except (OSError, ValueError):
        result.update(overall="ERROR", inference="ERROR", error="ARTIFACT_OR_OUTPUT_INVALID")
        if result["artifact_integrity"] == "NOT_CHECKED":
            result["artifact_integrity"] = "ERROR"
    finally:
        result["duration_ms"] = round((time.monotonic() - start) * 1000)
    event.details = result
    event.outcome = result["overall"]
    try:
        db.commit()
        db.refresh(event)
    except Exception:
        db.rollback()  # Container cleanup is completed before this transaction.
        raise
    return view(event)


def baseline(db, artifact, user, request):
    if not request.reason.strip():
        raise HTTPException(422, "An explicit baseline approval reason is required")
    record = get_record(db, artifact, user, request.vector_set_id, "model_golden_set")
    vector_set = record.details
    vectors = [{"id": v["id"], "inputs": v["inputs"]} for v in vector_set["vectors"]]
    run = infer(db, artifact, user, vectors, vector_set["architecture"])
    if run["data"]["inference"] != "PASS":
        return {"status": "ERROR", "inference_run": run, "error": "BASELINE_NOT_CREATED"}
    outputs = {v["id"]: v["output"] for v in run["data"]["vectors"]}
    details = {"schema_version": "fingerprint-baseline-v1", "model_version": artifact.version,
               "artifact_sha256": run["data"]["actual_sha256"], "format": artifact.format,
               "vector_set_id": record.id, "vector_set_version": vector_set["version"],
               "input_schema_version": "named-tensors-v1", "preprocessing": "none-v1",
               "normalization": NORMALIZATION_VERSION, "algorithm": FINGERPRINT_VERSION,
               "tolerance": vector_set["tolerance"], "outputs": outputs, "digest": fingerprint(outputs),
               "runtime": run["data"]["runtime"], "execution": run["data"]["execution"],
               "inference_run_id": run["id"], "approved_by": user.id, "approval_reason": request.reason}
    return view(save(db, artifact, user, "model_fingerprint", "APPROVED", details))


def verify(db, artifact, user, request, *, drift=False):
    reference = artifact
    if request.reference_artifact_id and request.reference_artifact_id != artifact.id:
        reference = db.query(models.ModelArtifact).filter_by(
            id=request.reference_artifact_id, owner_user_id=user.id).first()
        if not reference:
            raise HTTPException(404, "Reference model not found")
        if reference.format != artifact.format:
            raise HTTPException(422, "Reference model format is incompatible")
    baseline_record = get_record(db, reference, user, request.baseline_id, "model_fingerprint")
    base = baseline_record.details
    vector_record = get_record(db, reference, user, base["vector_set_id"], "model_golden_set")
    data = vector_record.details
    vectors = [{"id": v["id"], "inputs": v["inputs"]} for v in data["vectors"]]
    run = infer(db, artifact, user, vectors, data["architecture"])
    result = {"schema_version": "behavior-check-v1", "baseline_id": baseline_record.id,
              "reference_artifact_id": reference.id, "vector_set_id": vector_record.id,
              "vector_set_version": data["version"], "inference_run_id": run["id"],
              "artifact_integrity": run["data"]["artifact_integrity"], "runtime_status": run["data"]["runtime_status"],
              "runtime": run["data"]["runtime"], "inference": run["data"]["inference"],
              "fingerprint": "ERROR", "golden_vectors": "ERROR", "drift": {"status": "ERROR"},
              "overall": run["data"]["overall"], "tolerance": data["tolerance"],
              "drift_thresholds": data["drift_thresholds"], "vector_results": [],
              "total": len(vectors), "passed": 0, "failed": 0, "execution_errors": len(vectors)}
    comparisons, outputs = {}, {}
    actual = {v["id"]: v for v in run["data"]["vectors"]}
    errors = 0
    for vector in data["vectors"]:
        current = actual.get(vector["id"])
        if not current or current["status"] != "PASS":
            errors += 1
            result["vector_results"].append({"id": vector["id"], "status": "ERROR"})
            continue
        output = current["output"]
        outputs[vector["id"]] = output
        golden = compare(vector["expected"], output, data["tolerance"])
        behavioral = compare(base["outputs"][vector["id"]], output, data["tolerance"])
        comparisons[vector["id"]] = behavioral
        result["vector_results"].append({"id": vector["id"], "status": "PASS" if golden["match"] else "FAIL",
                                        "golden": golden, "behavioral": behavioral})
    result["passed"] = sum(v["status"] == "PASS" for v in result["vector_results"])
    result["failed"] = sum(v["status"] == "FAIL" for v in result["vector_results"])
    result["execution_errors"] = errors
    for category in ("golden", "behavioral"):
        entries = [v[category] for v in result["vector_results"] if category in v]
        metrics = {}
        for key in ("max_absolute", "mean_absolute", "max_relative", "mean_relative",
                    "distribution_distance", "discrete_change_fraction"):
            vals = [entry["metrics"][key] for entry in entries]
            usable = vals and all(v is not None for v in vals) and not any(e["schema_changes"] for e in entries)
            metrics[key] = (sum(vals)/len(vals) if key.startswith("mean_") or key == "discrete_change_fraction"
                            else max(vals)) if usable else None
        result[category + "_metrics"] = metrics
    if not errors:
        result["golden_vectors"] = "PASS" if result["failed"] == 0 else "FAIL"
        result["fingerprint"] = "MATCH" if all(c["match"] for c in comparisons.values()) else "MISMATCH"
        result["output_digest"] = fingerprint(outputs)
        result["exact_digest_match"] = result["output_digest"] == base["digest"]
        result["drift"] = drift_status(comparisons, data["drift_thresholds"])
        result["overall"] = "VERIFIED" if result["golden_vectors"] == "PASS" and result["fingerprint"] == "MATCH" else "FAILED"
    else:
        result["error"] = run["data"].get("error", "VECTOR_EXECUTION_ERROR")
        if run["data"]["inference"] == "NOT_CONFIGURED":
            result.update(golden_vectors="NOT_CHECKED", fingerprint="NOT_CHECKED",
                          drift={"status": "NOT_CONFIGURED"})
        # Preserve FAILED file integrity or PARTIAL unavailable runtime; never VERIFIED.
        if result["overall"] not in {"FAILED", "PARTIAL"}:
            result["overall"] = "ERROR"
    return view(save(db, artifact, user, "model_drift" if drift else "model_behavior_check", result["overall"], result))
