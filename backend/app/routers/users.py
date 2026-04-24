from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.services.auth import get_current_user, require_superadmin
from app.database import get_db

router = APIRouter(prefix="/api/users", tags=["users"])


class UpdateRoleRequest(BaseModel):
    role: str  # "admin" or "superadmin"


@router.get("")
async def list_users(user: dict = Depends(require_superadmin)):
    db = get_db()
    result = db.table("users").select("*").order("created_at", desc=True).execute()
    return result.data


@router.get("/me")
async def get_me(user: dict = Depends(get_current_user)):
    db = get_db()
    result = db.table("users").select("*").eq("id", user["sub"]).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="User not found")
    return result.data[0]


@router.put("/{user_id}/role")
async def update_role(
    user_id: str,
    body: UpdateRoleRequest,
    user: dict = Depends(require_superadmin),
):
    if body.role not in ("admin", "superadmin"):
        raise HTTPException(status_code=400, detail="Invalid role")

    db = get_db()
    db.table("users").update({"role": body.role}).eq("id", user_id).execute()
    return {"success": True}


@router.delete("/{user_id}")
async def delete_user(user_id: str, user: dict = Depends(require_superadmin)):
    if user_id == user["sub"]:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")

    db = get_db()
    db.table("users").delete().eq("id", user_id).execute()
    return {"success": True}
