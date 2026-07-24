"""Nhóm 8.1-8.3 — Evaluation (docs/07-RestApi.md mục 8). Triển khai ở Giai đoạn 6 (Thực nghiệm)."""

from fastapi import APIRouter, HTTPException, status

router = APIRouter(prefix="/evaluations", tags=["Evaluation & Benchmarking"])

_NOT_IMPLEMENTED = "Chưa triển khai — xem docs/08-ExecutionPlan.md Giai đoạn 6"


@router.post("", status_code=status.HTTP_202_ACCEPTED)
def run_evaluation():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.get("")
def list_evaluations():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.get("/{evaluation_id}")
def get_evaluation(evaluation_id: int):
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)
