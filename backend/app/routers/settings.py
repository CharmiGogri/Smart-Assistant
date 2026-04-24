from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_session
from app.models.db_models import Setting
from app.services.auth import get_current_user, require_superadmin

router = APIRouter(prefix="/api/settings", tags=["settings"])


class UpdateSettingRequest(BaseModel):
    value: str


@router.get("/summary-format")
async def get_summary_format(
    user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(Setting).where(Setting.key == "summary_format"))
    setting = result.scalar_one_or_none()
    if setting:
        return {"value": setting.value, "updated_at": setting.updated_at.isoformat()}
    return {"value": "", "updated_at": None}


@router.put("/summary-format")
async def update_summary_format(
    body: UpdateSettingRequest,
    user: dict = Depends(require_superadmin),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(Setting).where(Setting.key == "summary_format"))
    setting = result.scalar_one_or_none()
    if setting:
        setting.value = body.value
        setting.updated_by = user["sub"]
    else:
        session.add(Setting(key="summary_format", value=body.value, updated_by=user["sub"]))
    await session.commit()
    return {"success": True}
