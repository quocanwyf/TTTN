"""Nhóm 1 — Authentication (docs/07-RestApi.md mục 1).

Skeleton Giai đoạn 1: khai báo đúng route/method/status code theo đặc tả.
Business logic đầy đủ (JWT, bcrypt, RBAC, quên mật khẩu) triển khai ở Giai đoạn 3.
"""

from fastapi import APIRouter, HTTPException, status

router = APIRouter(prefix="/auth", tags=["Authentication"])

_NOT_IMPLEMENTED = "Chưa triển khai — xem docs/08-ExecutionPlan.md Giai đoạn 3"


@router.post("/login")
def login():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.post("/refresh")
def refresh():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.patch("/password", status_code=status.HTTP_204_NO_CONTENT)
def change_password():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.post("/forgot-password")
def forgot_password():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.post("/reset-password", status_code=status.HTTP_204_NO_CONTENT)
def reset_password():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)
