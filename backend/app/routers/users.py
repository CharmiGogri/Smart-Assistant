from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_session
from app.models.db_models import User
from app.services.auth import get_current_user, require_superadmin

router = APIRouter(prefix="/api/users", tags=["users"])


def _user_dict(u: User) -> dict:
    return {
        "id": u.id,
        "email": u.email,
        "name": u.name,
        "avatar_url": u.avatar_url,
        "role": u.role,
        "created_at": u.created_at.isoformat(),
    }


class UpdateRoleRequest(BaseModel):
    role: str


@router.get("")
async def list_users(
    user: dict = Depends(require_superadmin),
    session: AsyncSession = Depends(get_session),
):
    rows = (await session.execute(select(User).order_by(User.created_at.desc()))).scalars().all()
    return [_user_dict(u) for u in rows]


@router.get("/me")
async def get_me(
    user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(User).where(User.id == user["sub"]))
    u = result.scalar_one_or_none()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    return _user_dict(u)


@router.put("/{user_id}/role")
async def update_role(
    user_id: str,
    body: UpdateRoleRequest,
    user: dict = Depends(require_superadmin),
    session: AsyncSession = Depends(get_session),
):
    if body.role not in ("admin", "superadmin"):
        raise HTTPException(status_code=400, detail="Invalid role")
    result = await session.execute(select(User).where(User.id == user_id))
    u = result.scalar_one_or_none()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    u.role = body.role
    await session.commit()
    return {"success": True}


@router.delete("/{user_id}")
async def delete_user(
    user_id: str,
    user: dict = Depends(require_superadmin),
    session: AsyncSession = Depends(get_session),
):
    if user_id == user["sub"]:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")
    result = await session.execute(select(User).where(User.id == user_id))
    u = result.scalar_one_or_none()
    if u:
        await session.delete(u)
        await session.commit()
    return {"success": True}
