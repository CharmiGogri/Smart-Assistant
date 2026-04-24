from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.services.auth import get_current_user, require_superadmin
from app.database import get_db

router = APIRouter(prefix="/api/settings", tags=["settings"])


class UpdateSettingRequest(BaseModel):
    value: str


@router.get("/summary-format")
async def get_summary_format(user: dict = Depends(get_current_user)):
    db = get_db()
    result = db.table("settings").select("value, updated_at").eq("key", "summary_format").execute()
    if result.data:
        return result.data[0]
    return {"value": "", "updated_at": None}


@router.put("/summary-format")
async def update_summary_format(
    body: UpdateSettingRequest,
    user: dict = Depends(require_superadmin),
):
    db = get_db()
    existing = db.table("settings").select("key").eq("key", "summary_format").execute()

    payload = {"key": "summary_format", "value": body.value, "updated_by": user["sub"]}

    if existing.data:
        db.table("settings").update(payload).eq("key", "summary_format").execute()
    else:
        db.table("settings").insert(payload).execute()

    return {"success": True}
