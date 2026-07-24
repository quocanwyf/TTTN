"""Nhóm 2 — Admin Management (docs/07-RestApi.md mục 2). Chỉ Super Admin — RBAC ở Giai đoạn 3."""

from fastapi import APIRouter, HTTPException, status

router = APIRouter(prefix="/admins", tags=["Admin Management"])

_NOT_IMPLEMENTED = "Chưa triển khai — xem docs/08-ExecutionPlan.md Giai đoạn 3"


@router.get("")
def list_admins():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_admin():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.patch("/{admin_id}/status")
def toggle_admin_status(admin_id: int):
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)
