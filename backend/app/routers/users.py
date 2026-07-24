"""Nhóm 3 — User Management / Enrollment (docs/07-RestApi.md mục 3). Triển khai ở Giai đoạn 3."""

from fastapi import APIRouter, HTTPException, status

router = APIRouter(prefix="/users", tags=["User Management"])

_NOT_IMPLEMENTED = "Chưa triển khai — xem docs/08-ExecutionPlan.md Giai đoạn 3"


@router.get("")
def list_users():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.get("/{user_id}")
def get_user(user_id: int):
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.post("", status_code=status.HTTP_201_CREATED)
def enroll_user():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.patch("/{user_id}")
def update_user(user_id: int):
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.post("/{user_id}/embeddings", status_code=status.HTTP_201_CREATED)
def add_embeddings(user_id: int):
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.delete("/{user_id}/embeddings/{embedding_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_embedding(user_id: int, embedding_id: int):
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def soft_delete_user(user_id: int):
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.post("/{user_id}/restore")
def restore_user(user_id: int):
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)
