from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_session
from app.models.db_models import Setting
from app.services.auth import require_superadmin

router = APIRouter(prefix="/api/config", tags=["config"])


class UpdateKeyRequest(BaseModel):
    value: str


@router.get("/groq-key")
async def get_groq_key_status(
    user: dict = Depends(require_superadmin),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(Setting).where(Setting.key == "groq_api_key"))
    setting = result.scalar_one_or_none()
    if setting and setting.value:
        # Return masked key — show only last 4 characters
        masked = "•" * (len(setting.value) - 4) + setting.value[-4:]
        return {"is_set": True, "preview": masked, "updated_at": setting.updated_at.isoformat()}
    return {"is_set": False, "preview": None, "updated_at": None}


@router.put("/groq-key")
async def update_groq_key(
    body: UpdateKeyRequest,
    user: dict = Depends(require_superadmin),
    session: AsyncSession = Depends(get_session),
):
    if not body.value.strip():
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="API key cannot be empty")

    result = await session.execute(select(Setting).where(Setting.key == "groq_api_key"))
    setting = result.scalar_one_or_none()
    if setting:
        setting.value = body.value.strip()
        setting.updated_by = user["sub"]
    else:
        session.add(Setting(key="groq_api_key", value=body.value.strip(), updated_by=user["sub"]))
    await session.commit()
    return {"success": True}


@router.delete("/groq-key")
async def delete_groq_key(
    user: dict = Depends(require_superadmin),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(Setting).where(Setting.key == "groq_api_key"))
    setting = result.scalar_one_or_none()
    if setting:
        await session.delete(setting)
        await session.commit()
    return {"success": True}
