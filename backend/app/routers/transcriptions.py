from fastapi import APIRouter, Depends, Query
from app.services.auth import get_current_user, require_superadmin
from app.database import get_db

router = APIRouter(prefix="/api/transcriptions", tags=["transcriptions"])


@router.get("")
async def list_transcriptions(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    user: dict = Depends(get_current_user),
):
    db = get_db()
    offset = (page - 1) * limit

    query = db.table("transcriptions").select("*", count="exact").order("created_at", desc=True)

    # Admins only see their own records
    if user["role"] != "superadmin":
        query = query.eq("telegram_user_id", user["sub"])

    result = query.range(offset, offset + limit - 1).execute()

    return {
        "data": result.data,
        "total": result.count,
        "page": page,
        "limit": limit,
    }


@router.get("/{record_id}")
async def get_transcription(record_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    result = db.table("transcriptions").select("*").eq("id", record_id).execute()

    if not result.data:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Not found")

    record = result.data[0]

    if user["role"] != "superadmin" and record["telegram_user_id"] != user["sub"]:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Access denied")

    return record


@router.delete("/{record_id}")
async def delete_transcription(record_id: str, user: dict = Depends(require_superadmin)):
    db = get_db()
    db.table("transcriptions").delete().eq("id", record_id).execute()
    return {"success": True}
