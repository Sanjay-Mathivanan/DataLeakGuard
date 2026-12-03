from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.identity import get_current_user
from app.api.v1.workflows import _owned_artifact
from app.db.session import get_db
from app.schemas.model_behavior import InferenceRequest, GoldenSetRequest, BaselineRequest, BehaviorCheckRequest
from app.services import model_behavior_service as service

router = APIRouter(prefix="/model-artifacts", tags=["Model behavior"])


@router.post("/{artifact_id}/inference")
def infer(artifact_id: str, request: InferenceRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    artifact = _owned_artifact(db, artifact_id, user)
    return service.infer(db, artifact, user, [v.model_dump() for v in request.vectors], request.architecture)


@router.post("/{artifact_id}/golden-sets", status_code=201)
def register_vectors(artifact_id: str, request: GoldenSetRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return service.golden_set(db, _owned_artifact(db, artifact_id, user), user, request)


@router.get("/{artifact_id}/golden-sets")
def golden_sets(artifact_id: str, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
                db: Session = Depends(get_db), user=Depends(get_current_user)):
    return service.history(db, _owned_artifact(db, artifact_id, user), user, "model_golden_set", limit, offset)


@router.post("/{artifact_id}/fingerprints")
def create_baseline(artifact_id: str, request: BaselineRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return service.baseline(db, _owned_artifact(db, artifact_id, user), user, request)


@router.get("/{artifact_id}/fingerprints")
def baselines(artifact_id: str, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
              db: Session = Depends(get_db), user=Depends(get_current_user)):
    return service.history(db, _owned_artifact(db, artifact_id, user), user, "model_fingerprint", limit, offset)


@router.post("/{artifact_id}/behavior/verify")
def verify(artifact_id: str, request: BehaviorCheckRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return service.verify(db, _owned_artifact(db, artifact_id, user), user, request)


@router.post("/{artifact_id}/drift")
def drift(artifact_id: str, request: BehaviorCheckRequest, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return service.verify(db, _owned_artifact(db, artifact_id, user), user, request, drift=True)


@router.get("/{artifact_id}/behavior/history")
def history(artifact_id: str, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
            db: Session = Depends(get_db), user=Depends(get_current_user)):
    return service.history(db, _owned_artifact(db, artifact_id, user), user, limit=limit, offset=offset)
