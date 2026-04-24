from fastapi import APIRouter, Depends
from app.services.auth import get_current_user
from app.database import get_db

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("")
async def get_stats(user: dict = Depends(get_current_user)):
    db = get_db()
    is_superadmin = user["role"] == "superadmin"

    base_query = db.table("transcriptions").select("status", count="exact")
    if not is_superadmin:
        base_query = base_query.eq("telegram_user_id", user["sub"])

    all_result = base_query.execute()
    done_result = (base_query if is_superadmin else db.table("transcriptions")
                   .select("status", count="exact")
                   .eq("telegram_user_id", user["sub"])).eq("status", "done").execute()

    # Rebuild queries properly
    def count_by_status(status: str) -> int:
        q = db.table("transcriptions").select("id", count="exact").eq("status", status)
        if not is_superadmin:
            q = q.eq("telegram_user_id", user["sub"])
        return q.execute().count or 0

    total = all_result.count or 0
    done = count_by_status("done")
    failed = count_by_status("failed")
    pending = count_by_status("pending") + count_by_status("processing")

    users_count = 0
    if is_superadmin:
        users_result = db.table("users").select("id", count="exact").execute()
        users_count = users_result.count or 0

    # Recent activity (last 7 days, per day)
    from datetime import datetime, timedelta, timezone
    recent = []
    for i in range(6, -1, -1):
        day = datetime.now(timezone.utc) - timedelta(days=i)
        day_str = day.strftime("%Y-%m-%d")
        q = db.table("transcriptions").select("id", count="exact").gte(
            "created_at", f"{day_str}T00:00:00"
        ).lte("created_at", f"{day_str}T23:59:59")
        if not is_superadmin:
            q = q.eq("telegram_user_id", user["sub"])
        recent.append({"date": day_str, "count": q.execute().count or 0})

    return {
        "total": total,
        "done": done,
        "failed": failed,
        "pending": pending,
        "total_users": users_count,
        "recent_activity": recent,
    }
