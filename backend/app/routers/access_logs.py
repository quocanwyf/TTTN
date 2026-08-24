"""Nhóm 4 — Access Log (docs/07-RestApi.md mục 4). Giai đoạn 4 (trái tim nghiệp vụ)."""

from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import Date, case, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_admin, require_roles
from app.core.errors import ApiError
from app.models.access_log import AccessLog
from app.models.admin import Admin
from app.models.camera import Camera
from app.models.user import User
from app.models.visitor import Visitor
from app.schemas.access_log import ManualAccessLogRequest
from app.services.access_control import get_last_access_log

router = APIRouter(prefix="/access-logs", tags=["Access Log"])
VIETNAM_TZ = ZoneInfo("Asia/Ho_Chi_Minh")


def _to_utc(dt: datetime) -> datetime:
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc)
    return dt.replace(tzinfo=timezone.utc)


def _day_bounds_utc(value: date) -> tuple[datetime, datetime]:
    return (
        datetime.combine(value, time.min, VIETNAM_TZ).astimezone(timezone.utc),
        datetime.combine(value, time.max, VIETNAM_TZ).astimezone(timezone.utc),
    )


@router.get("")
def list_access_logs(
    user_id: int | None = Query(default=None),
    visitor_id: int | None = Query(default=None),
    subject_type: str | None = Query(default=None, pattern="^(user|visitor)$"),
    date_from: date | None = Query(default=None, alias="from"),
    date_to: date | None = Query(default=None, alias="to"),
    direction: str | None = Query(default=None, pattern="^(IN|OUT)$"),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    if date_from is not None and date_to is not None and date_from > date_to:
        raise ApiError(status.HTTP_400_BAD_REQUEST, "INVALID_DATE_RANGE", "Khoảng thời gian không hợp lệ")

    query = select(
        AccessLog,
        case(
            (AccessLog.user_id.isnot(None), User.full_name),
            (AccessLog.visitor_id.isnot(None), Visitor.full_name)
        ).label("full_name"),
        case(
            (AccessLog.user_id.isnot(None), "user"),
            (AccessLog.visitor_id.isnot(None), "visitor")
        ).label("subject_type")
    ).outerjoin(User, AccessLog.user_id == User.user_id) \
     .outerjoin(Visitor, AccessLog.visitor_id == Visitor.visitor_id)

    if user_id is not None:
        query = query.where(AccessLog.user_id == user_id)
    if visitor_id is not None:
        query = query.where(AccessLog.visitor_id == visitor_id)
    if subject_type == "user":
        query = query.where(AccessLog.user_id.isnot(None))
    elif subject_type == "visitor":
        query = query.where(AccessLog.visitor_id.isnot(None))
    if date_from is not None:
        query = query.where(AccessLog.event_time >= _day_bounds_utc(date_from)[0])
    if date_to is not None:
        query = query.where(AccessLog.event_time <= _day_bounds_utc(date_to)[1])
    if direction is not None:
        query = query.where(AccessLog.direction == direction)

    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.execute(
        query.order_by(AccessLog.event_time.desc()).offset((page - 1) * limit).limit(limit)
    ).all()

    return {
        "data": [
            {
                "access_log_id": log.access_log_id,
                "user_id": log.user_id,
                "visitor_id": log.visitor_id,
                "subject_type": subject_type,
                "full_name": full_name,
                "event_time": log.event_time,
                "direction": log.direction,
                "camera_id": log.camera_id,
                "source": log.source,
                "note": log.note,
                "created_by_admin": log.created_by_admin,
            }
            for log, full_name, subject_type in rows
        ],
        "meta": {"page": page, "limit": limit, "total": total},
    }


@router.get("/statistics")
def access_log_statistics(
    date_from: date = Query(..., alias="from"),
    date_to: date = Query(..., alias="to"),
    group_by: str = Query(..., pattern="^(day|user)$"),
    user_id: int | None = Query(default=None),
    visitor_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    if date_from > date_to:
        raise ApiError(status.HTTP_400_BAD_REQUEST, "INVALID_DATE_RANGE", "Khoảng thời gian không hợp lệ")

    range_start = _day_bounds_utc(date_from)[0]
    range_end = _day_bounds_utc(date_to)[1]
    day_expr = func.cast(func.timezone("Asia/Ho_Chi_Minh", AccessLog.event_time), Date)
    total_in = func.sum(case((AccessLog.direction == "IN", 1), else_=0))
    total_out = func.sum(case((AccessLog.direction == "OUT", 1), else_=0))

    if group_by == "day":
        rows = db.execute(
            select(day_expr.label("date"), total_in.label("total_in"), total_out.label("total_out"), func.count().label("total_events"))
            .where(AccessLog.event_time.between(range_start, range_end))
            .group_by(day_expr)
            .order_by(day_expr)
        ).all()
        return {
            "group_by": "day",
            "data": [
                {
                    "date": row.date.isoformat(),
                    "total_in": row.total_in,
                    "total_out": row.total_out,
                    "total_events": row.total_events,
                }
                for row in rows
            ],
        }

    query = (
        select(
            AccessLog.user_id,
            User.full_name,
            day_expr.label("date"),
            total_in.label("total_in"),
            total_out.label("total_out"),
            func.count().label("total_events"),
        )
        .join(User, AccessLog.user_id == User.user_id)
        .where(AccessLog.event_time.between(range_start, range_end))
    )
    if user_id is not None:
        query = query.where(AccessLog.user_id == user_id)
    if visitor_id is not None:
        query = query.where(AccessLog.visitor_id == visitor_id)
    query = query.group_by(AccessLog.user_id, User.full_name, day_expr).order_by(day_expr, AccessLog.user_id)
    rows = db.execute(query).all()

    return {
        "group_by": "user",
        "data": [
            {
                "user_id": row.user_id,
                "full_name": row.full_name,
                "date": row.date.isoformat(),
                "total_in": row.total_in,
                "total_out": row.total_out,
                "total_events": row.total_events,
            }
            for row in rows
        ],
    }


@router.get("/current-status/{user_id}")
def current_status(user_id: int, db: Session = Depends(get_db), admin: Admin = Depends(get_current_admin)):
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "USER_NOT_FOUND", "Không tìm thấy người dùng")

    last = get_last_access_log(db, user_id)
    current_state = "INSIDE" if (last is not None and last.direction == "IN") else "OUTSIDE"

    return {
        "user_id": user_id,
        "current_state": current_state,
        "last_event": {"direction": last.direction, "event_time": last.event_time} if last is not None else None,
    }


@router.get("/export")
def export_access_logs_excel(
    user_id: int | None = Query(default=None),
    visitor_id: int | None = Query(default=None),
    subject_type: str | None = Query(default=None, pattern="^(user|visitor)$"),
    date_from: date | None = Query(default=None, alias="from"),
    date_to: date | None = Query(default=None, alias="to"),
    direction: str | None = Query(default=None, pattern="^(IN|OUT)$"),
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin),
):
    """Xuất Access Log ra file Excel (.xlsx) với các bộ lọc tương tự list endpoint."""
    import io
    import openpyxl
    from fastapi.responses import StreamingResponse
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    query = select(
        AccessLog,
        case(
            (AccessLog.user_id.isnot(None), User.full_name),
            (AccessLog.visitor_id.isnot(None), Visitor.full_name)
        ).label("full_name"),
        case(
            (AccessLog.user_id.isnot(None), "user"),
            (AccessLog.visitor_id.isnot(None), "visitor")
        ).label("subject_type")
        ,case((AccessLog.user_id.isnot(None), User.user_code), else_=None).label("subject_code")
        ,Camera.camera_name.label("camera_name")
    ).outerjoin(User, AccessLog.user_id == User.user_id) \
     .outerjoin(Visitor, AccessLog.visitor_id == Visitor.visitor_id) \
     .outerjoin(Camera, AccessLog.camera_id == Camera.camera_id)
     
    if user_id is not None:
        query = query.where(AccessLog.user_id == user_id)
    if visitor_id is not None:
        query = query.where(AccessLog.visitor_id == visitor_id)
    if subject_type == "user":
        query = query.where(AccessLog.user_id.isnot(None))
    elif subject_type == "visitor":
        query = query.where(AccessLog.visitor_id.isnot(None))
    if date_from is not None:
        query = query.where(AccessLog.event_time >= _day_bounds_utc(date_from)[0])
    if date_to is not None:
        query = query.where(AccessLog.event_time <= _day_bounds_utc(date_to)[1])
    if direction is not None:
        query = query.where(AccessLog.direction == direction)

    rows = db.execute(query.order_by(AccessLog.event_time.desc()).limit(10000)).all()

    # Tạo workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Lịch sử ra vào"

    # Style header — màu Forest Green của design system
    header_fill = PatternFill("solid", fgColor="2D3A31")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)

    headers = ["STT", "Thời điểm (Việt Nam)", "Loại", "Họ tên", "Mã số", "Chiều", "Camera", "Nguồn", "Ghi chú"]
    col_widths = [6, 24, 12, 25, 15, 8, 22, 12, 30]

    for col_idx, (header, width) in enumerate(zip(headers, col_widths), 1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = header_align
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    ws.row_dimensions[1].height = 28

    # Điền dữ liệu
    direction_label = {"IN": "Vào", "OUT": "Ra"}
    source_label = {"AUTO": "Tự động", "MANUAL": "Thủ công"}

    for stt, (log, full_name, row_subject_type, subject_code, camera_name) in enumerate(rows, 1):
        event_time = log.event_time
        if event_time and event_time.tzinfo is None:
            event_time = event_time.replace(tzinfo=timezone.utc)
        local_time = event_time.astimezone(VIETNAM_TZ) if event_time else None
        ws.append([
            stt,
            local_time.strftime("%d/%m/%Y %H:%M:%S") if local_time else "",
            "Khách" if row_subject_type == "visitor" else "Người dùng",
            full_name,
            subject_code or f"VIS-{log.visitor_id}",
            direction_label.get(log.direction, log.direction),
            camera_name or (f"Camera #{log.camera_id}" if log.camera_id else "Thủ công"),
            source_label.get(log.source, log.source),
            log.note or "",
        ])
        # Canh giữa cột STT và Chiều
        ws.cell(row=stt + 1, column=1).alignment = Alignment(horizontal="center")
        ws.cell(row=stt + 1, column=6).alignment = Alignment(horizontal="center")

    # Thêm dòng tổng kết ở cuối
    ws.append([])
    summary_row = ws.max_row + 1
    ws.cell(row=summary_row, column=1, value=f"Tổng cộng: {len(rows)} sự kiện")
    ws.cell(row=summary_row, column=1).font = Font(italic=True, color="6B7A6E")

    # Freeze header row
    ws.freeze_panes = "A2"

    # Xuất ra bytes
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)

    # Tên file có khoảng thời gian
    from_str = date_from.strftime("%d%m%Y") if date_from else "all"
    to_str = date_to.strftime("%d%m%Y") if date_to else "all"
    filename = f"access_log_{from_str}_{to_str}.xlsx"

    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.get("/{access_log_id}")
def get_access_log(access_log_id: int, db: Session = Depends(get_db), admin: Admin = Depends(get_current_admin)):
    log = db.get(AccessLog, access_log_id)
    if log is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "ACCESS_LOG_NOT_FOUND", "Không tìm thấy bản ghi sự kiện ra/vào")

    return {
        "access_log_id": log.access_log_id,
        "user_id": log.user_id,
        "visitor_id": log.visitor_id,
        "event_time": log.event_time,
        "direction": log.direction,
        "camera_id": log.camera_id,
        "source": log.source,
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_manual_access_log(
    payload: ManualAccessLogRequest,
    db: Session = Depends(get_db),
    admin: Admin = Depends(require_roles("super_admin")),
):
    """FR-16/UC-23 — hiệu chỉnh thủ công direction desync. BR-13: KHÔNG áp dụng 3 guard
    chống nhiễu (n-frame/presence/cooldown) — đây là thao tác chủ đích của Admin."""
    if payload.user_id is not None and db.get(User, payload.user_id) is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "USER_NOT_FOUND", "Không tìm thấy người dùng")
    if payload.visitor_id is not None and db.get(Visitor, payload.visitor_id) is None:
        raise ApiError(status.HTTP_404_NOT_FOUND, "VISITOR_NOT_FOUND", "Không tìm thấy khách")

    now = datetime.now(timezone.utc)
    event_time = _to_utc(payload.event_time) if payload.event_time is not None else now
    if event_time > now:
        raise ApiError(
            status.HTTP_400_BAD_REQUEST,
            "VALIDATION_ERROR",
            "Thời điểm sự kiện không được ở tương lai",
            [{"field": "event_time", "issue": "event_time is in the future"}],
        )

    last = get_last_access_log(db, payload.user_id, payload.visitor_id)
    if last is not None and event_time <= last.event_time:
        raise ApiError(
            status.HTTP_409_CONFLICT,
            "EVENT_TIME_NOT_LATEST",
            "Thời điểm sự kiện phải mới hơn sự kiện gần nhất của người dùng",
        )

    log = AccessLog(
        user_id=payload.user_id,
        visitor_id=payload.visitor_id,
        event_time=event_time,
        direction=payload.direction,
        camera_id=None,
        source="MANUAL",
        created_by_admin=admin.admin_id,
        note=payload.note,
    )
    db.add(log)
    db.commit()
    db.refresh(log)

    return {
        "access_log_id": log.access_log_id,
        "user_id": log.user_id,
        "visitor_id": log.visitor_id,
        "direction": log.direction,
        "event_time": log.event_time,
        "source": log.source,
        "created_by_admin": log.created_by_admin,
    }
