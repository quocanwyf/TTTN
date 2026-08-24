from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_admin, require_roles
from app.core.errors import ApiError
from app.models.admin import Admin
from app.models.benchmark_report import BenchmarkReport
from app.models.evaluation_result import EvaluationResult

router = APIRouter(prefix="/benchmarks", tags=["Evaluation & Benchmarking"])

class BenchmarkCreate(BaseModel):
    report_name: str = Field(min_length=1, max_length=100)
    evaluation_ids: list[int] = Field(min_length=2, max_length=20)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_benchmark(payload: BenchmarkCreate, admin: Admin = Depends(require_roles("super_admin")), db: Session = Depends(get_db)):
    ids = list(dict.fromkeys(payload.evaluation_ids))
    rows = db.scalars(select(EvaluationResult).where(EvaluationResult.evaluation_id.in_(ids))).all()
    if len(rows) != len(ids):
        raise ApiError(422, "INVALID_EVALUATION_IDS", "Danh sách evaluation chứa ID không tồn tại")
    report = BenchmarkReport(report_name=payload.report_name.strip(), evaluation_ids=ids, created_by=admin.admin_id)
    db.add(report); db.commit(); db.refresh(report)
    return _payload(report, rows)


@router.get("/{benchmark_id}")
def get_benchmark(benchmark_id: int, db: Session = Depends(get_db), admin: Admin = Depends(get_current_admin)):
    report = db.get(BenchmarkReport, benchmark_id)
    if report is None:
        raise ApiError(404, "BENCHMARK_NOT_FOUND", "Không tìm thấy báo cáo benchmark")
    rows = db.scalars(select(EvaluationResult).where(EvaluationResult.evaluation_id.in_(report.evaluation_ids))).all()
    return _payload(report, rows)


def _payload(report: BenchmarkReport, rows: list[EvaluationResult]) -> dict:
    by_id = {row.evaluation_id: row for row in rows}
    return {
        "benchmark_id": report.benchmark_id, "report_name": report.report_name,
        "evaluation_ids": report.evaluation_ids, "created_by": report.created_by, "created_at": report.created_at,
        "evaluations": [{"evaluation_id": row.evaluation_id, "model_name": row.model_name,
            "condition": row.test_condition, "f1_score": row.f1_score, "far": row.far,
            "frr": row.frr, "fps": row.fps, "avg_inference_time_ms": row.avg_inference_time_ms}
            for item in report.evaluation_ids if (row := by_id.get(item)) is not None],
    }
