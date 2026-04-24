from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_session
from app.models.db_models import Transcription
from app.services.auth import get_current_user, require_superadmin

router = APIRouter(prefix="/api/transcriptions", tags=["transcriptions"])


def _row_to_dict(r: Transcription) -> dict:
    return {
        "id": r.id,
        "telegram_user_id": r.telegram_user_id,
        "telegram_username": r.telegram_username,
        "file_name": r.file_name,
        "file_type": r.file_type,
        "duration_seconds": r.duration_seconds,
        "transcript": r.transcript,
        "summary": r.summary,
        "status": r.status,
        "error_message": r.error_message,
        "created_at": r.created_at.isoformat(),
    }


@router.get("")
async def list_transcriptions(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    offset = (page - 1) * limit
    query = select(Transcription).order_by(Transcription.created_at.desc())
    count_query = select(func.count()).select_from(Transcription)

    if user["role"] != "superadmin":
        query = query.where(Transcription.telegram_user_id == user["sub"])
        count_query = count_query.where(Transcription.telegram_user_id == user["sub"])

    total = (await session.execute(count_query)).scalar_one()
    rows = (await session.execute(query.offset(offset).limit(limit))).scalars().all()

    return {"data": [_row_to_dict(r) for r in rows], "total": total, "page": page, "limit": limit}


@router.get("/{record_id}")
async def get_transcription(
    record_id: str,
    user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(Transcription).where(Transcription.id == record_id))
    record = result.scalar_one_or_none()

    if not record:
        raise HTTPException(status_code=404, detail="Not found")
    if user["role"] != "superadmin" and record.telegram_user_id != user["sub"]:
        raise HTTPException(status_code=403, detail="Access denied")

    return _row_to_dict(record)


@router.delete("/{record_id}")
async def delete_transcription(
    record_id: str,
    user: dict = Depends(require_superadmin),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(Transcription).where(Transcription.id == record_id))
    record = result.scalar_one_or_none()
    if record:
        await session.delete(record)
        await session.commit()
    return {"success": True}
