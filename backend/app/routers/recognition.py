"""Nhóm 9 — Recognition Pipeline hỗ trợ (docs/07-RestApi.md mục 9).

Luồng camera realtime chính dùng WebSocket (/ws/recognition/{camera_id}), không phải REST —
xem docs/07-RestApi.md phần "ĐỀ XUẤT API NÊN DÙNG WEBSOCKET". Endpoint dưới đây chỉ phục vụ
test/debug ảnh tĩnh qua pipeline, triển khai ở Giai đoạn 2 (Pipeline core).
"""

from fastapi import APIRouter, HTTPException, status

router = APIRouter(prefix="/recognition", tags=["Recognition Pipeline"])

_NOT_IMPLEMENTED = "Chưa triển khai — xem docs/08-ExecutionPlan.md Giai đoạn 2"


@router.post("/test")
def test_recognition():
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)
