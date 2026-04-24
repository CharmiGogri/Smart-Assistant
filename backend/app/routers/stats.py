from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends
from sqlalchemy import select, func, case
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_session
from app.models.db_models import Transcription, User
from app.services.auth import get_current_user

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("")
async def get_stats(
    user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    is_superadmin = user["role"] == "superadmin"

    # Single query for all status counts
    count_query = select(
        func.count().label("total"),
        func.sum(case((Transcription.status == "done", 1), else_=0)).label("done"),
        func.sum(case((Transcription.status == "failed", 1), else_=0)).label("failed"),
        func.sum(case((Transcription.status.in_(["pending", "processing"]), 1), else_=0)).label("pending"),
    )
    if not is_superadmin:
        count_query = count_query.where(Transcription.telegram_user_id == user["sub"])

    counts = (await session.execute(count_query)).one()

    total_users = 0
    if is_superadmin:
        total_users = (await session.execute(select(func.count()).select_from(User))).scalar_one()

    # Recent activity — last 7 days
    recent_activity = []
    for i in range(6, -1, -1):
        day = datetime.now(timezone.utc) - timedelta(days=i)
        day_start = day.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day.replace(hour=23, minute=59, second=59, microsecond=999999)

        q = select(func.count()).select_from(Transcription).where(
            Transcription.created_at >= day_start,
            Transcription.created_at <= day_end,
        )
        if not is_superadmin:
            q = q.where(Transcription.telegram_user_id == user["sub"])

        count = (await session.execute(q)).scalar_one()
        recent_activity.append({"date": day.strftime("%Y-%m-%d"), "count": count})

    return {
        "total": counts.total or 0,
        "done": counts.done or 0,
        "failed": counts.failed or 0,
        "pending": counts.pending or 0,
        "total_users": total_users,
        "recent_activity": recent_activity,
    }
