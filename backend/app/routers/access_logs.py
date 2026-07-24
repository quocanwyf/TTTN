"""Nhóm 4 — Access Log (docs/07-RestApi.md mục 4). Triển khai ở Giai đoạn 4 (trái tim nghiệp vụ)."""

from fastapi import APIRouter, HTTPException, status

router = APIRouter(prefix="/access-logs", tags=["Access Log"])

_NOT_IMPLEMENTED = "Chưa triển khai — xem docs/08-ExecutionPlan.md Giai đoạn 4"


@router.get("")
def list_access_logs():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.get("/statistics")
def access_log_statistics():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.get("/current-status/{user_id}")
def current_status(user_id: int):
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.get("/{access_log_id}")
def get_access_log(access_log_id: int):
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_manual_access_log():
    """FR-16/UC-23 — hiệu chỉnh thủ công direction desync."""
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)
