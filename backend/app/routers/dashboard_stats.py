from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends
from sqlalchemy import func, case, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_admin
from app.models.access_log import AccessLog
from app.models.visitor import Visitor

router = APIRouter(prefix="/dashboard-stats", tags=["Dashboard Stats"])

@router.get("/summary")
def get_dashboard_summary(db: Session = Depends(get_db), admin=Depends(get_current_admin)):
    vietnam = ZoneInfo("Asia/Ho_Chi_Minh")
    local_today = datetime.now(vietnam).date()
    today_start = datetime.combine(local_today, time.min, vietnam).astimezone(timezone.utc)
    today_end = datetime.combine(local_today, time.max, vietnam).astimezone(timezone.utc)
    
    # 1. Lượt vào hôm nay
    today_in = db.scalar(
        select(func.count(AccessLog.access_log_id))
        .where(AccessLog.event_time >= today_start, AccessLog.event_time <= today_end, AccessLog.direction == 'IN')
    ) or 0

    # 2. Khách đang trong tòa nhà (IN nhưng chưa OUT)
    # Filter logs where visitor_id is not null and the LAST log for that visitor is 'IN'
    subq = (
        select(AccessLog.visitor_id, func.max(AccessLog.event_time).label("last_event_time"))
        .where(AccessLog.visitor_id.isnot(None))
        .group_by(AccessLog.visitor_id)
    ).subquery()
    
    visitors_inside = db.scalar(
        select(func.count())
        .select_from(subq)
        .join(AccessLog, (AccessLog.visitor_id == subq.c.visitor_id) & (AccessLog.event_time == subq.c.last_event_time))
        .where(AccessLog.direction == 'IN')
    ) or 0

    # 3. Hourly chart hôm nay
    # Trả về mảng 24 phần tử (0-23) đếm số sự kiện (in/out)
    hour_expr = func.extract('hour', func.timezone('Asia/Ho_Chi_Minh', AccessLog.event_time))
    hourly_rows = db.execute(
        select(
            hour_expr.label("hour"),
            func.sum(case((AccessLog.direction == "IN", 1), else_=0)).label("in_count"),
            func.sum(case((AccessLog.direction == "OUT", 1), else_=0)).label("out_count"),
        )
        .where(AccessLog.event_time >= today_start, AccessLog.event_time <= today_end)
        .group_by(hour_expr)
    ).all()
    
    hourly_data = []
    for h in range(24):
        hourly_data.append({"hour": h, "in": 0, "out": 0})
    for row in hourly_rows:
        h = int(row.hour)
        hourly_data[h]["in"] = row.in_count
        hourly_data[h]["out"] = row.out_count

    return {
        "today_in": today_in,
        "visitors_inside": visitors_inside,
        "hourly": hourly_data
    }
