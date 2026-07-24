"""Nhóm 8.4-8.5 — Benchmarking (docs/07-RestApi.md mục 8). Triển khai ở Giai đoạn 6 (Thực nghiệm)."""

from fastapi import APIRouter, HTTPException, status

router = APIRouter(prefix="/benchmarks", tags=["Evaluation & Benchmarking"])

_NOT_IMPLEMENTED = "Chưa triển khai — xem docs/08-ExecutionPlan.md Giai đoạn 6"


@router.post("", status_code=status.HTTP_201_CREATED)
def create_benchmark():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.get("/{benchmark_id}")
def get_benchmark(benchmark_id: int):
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)
