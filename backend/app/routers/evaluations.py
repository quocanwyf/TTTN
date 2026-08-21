"""Import and expose precomputed notebook evaluation results."""

import json

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import PROJECT_ROOT
from app.core.database import get_db
from app.core.deps import get_current_admin, require_roles
from app.core.errors import ApiError
from app.models.admin import Admin
from app.models.evaluation_result import EvaluationResult

router = APIRouter(prefix="/evaluations", tags=["Evaluation & Benchmarking"])
EVAL_ROOT = (PROJECT_ROOT / "data" / "eval").resolve()
ALLOWED_ARTIFACTS = {"clean": "model_comparison.json", "mixed_hard": "model_comparison_mixed_hard.json"}


def _serialize(row: EvaluationResult) -> dict:
    return {column.name: getattr(row, column.name) for column in EvaluationResult.__table__.columns}


@router.post("/import", status_code=status.HTTP_201_CREATED)
def import_evaluation_artifact(
    artifact: str = Query(pattern="^(clean|mixed_hard)$"),
    admin: Admin = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    path = (EVAL_ROOT / ALLOWED_ARTIFACTS[artifact]).resolve()
    if path.parent != EVAL_ROOT or not path.is_file():
        raise ApiError(404, "EVALUATION_ARTIFACT_NOT_FOUND", "Không tìm thấy artifact đánh giá")
    payload = json.loads(path.read_text(encoding="utf-8"))
    condition = str(payload.get("condition") or artifact)
    imported: list[EvaluationResult] = []
    for model_name, metrics in payload.get("results", {}).items():
        row = db.scalar(select(EvaluationResult).where(
            EvaluationResult.model_name == model_name,
            EvaluationResult.test_condition == condition,
        ))
        if row is None:
            row = EvaluationResult(model_name=model_name[:50], model_type="recognition", test_condition=condition[:50], evaluated_by=admin.admin_id)
            db.add(row)
        latency = float(metrics.get("detect_ms", 0)) + float(metrics.get("embed_ms", 0))
        row.status = "DONE"
        row.avg_inference_time_ms = latency or None
        row.accuracy = metrics.get("macro_f1")
        row.recall_score = metrics.get("macro_recall")
        row.f1_score = metrics.get("macro_f1")
        row.far = metrics.get("macro_far")
        row.frr = 1 - float(metrics["macro_recall"]) if metrics.get("macro_recall") is not None else None
        row.fps = 1000 / latency if latency > 0 else None
        row.evaluated_by = admin.admin_id
        imported.append(row)
    db.commit()
    for row in imported:
        db.refresh(row)
    return {"artifact": artifact, "condition": condition, "imported": len(imported), "data": [_serialize(r) for r in imported]}


@router.get("")
def list_evaluations(
    condition: str | None = None,
    page: int = Query(default=1, ge=1), limit: int = Query(default=100, ge=1, le=200),
    db: Session = Depends(get_db), admin: Admin = Depends(get_current_admin),
):
    query = select(EvaluationResult)
    if condition:
        query = query.where(EvaluationResult.test_condition == condition)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(EvaluationResult.test_condition, EvaluationResult.f1_score.desc().nullslast()).offset((page - 1) * limit).limit(limit)).all()
    return {"data": [_serialize(r) for r in rows], "meta": {"page": page, "limit": limit, "total": total}}


@router.get("/{evaluation_id}")
def get_evaluation(evaluation_id: int, db: Session = Depends(get_db), admin: Admin = Depends(get_current_admin)):
    row = db.get(EvaluationResult, evaluation_id)
    if row is None:
        raise ApiError(404, "EVALUATION_NOT_FOUND", "Không tìm thấy kết quả đánh giá")
    return _serialize(row)
