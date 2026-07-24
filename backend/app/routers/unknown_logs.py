"""Nhóm 5 — Unknown Log (docs/07-RestApi.md mục 5). Triển khai ở Giai đoạn 4."""

from fastapi import APIRouter, HTTPException, status

router = APIRouter(prefix="/unknown-logs", tags=["Unknown Log"])

_NOT_IMPLEMENTED = "Chưa triển khai — xem docs/08-ExecutionPlan.md Giai đoạn 4"


@router.get("")
def list_unknown_logs():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.patch("/{unknown_log_id}")
def mark_reviewed(unknown_log_id: int):
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.delete("/{unknown_log_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_unknown_log(unknown_log_id: int):
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)
