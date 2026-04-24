from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services.auth import verify_google_token, get_or_create_user, create_jwt

router = APIRouter(prefix="/api/auth", tags=["auth"])


class GoogleLoginRequest(BaseModel):
    id_token: str


@router.post("/google")
async def google_login(body: GoogleLoginRequest):
    google_data = await verify_google_token(body.id_token)
    user = await get_or_create_user(google_data)
    token = create_jwt(user)
    return {
        "token": token,
        "user": {
            "id": user["id"],
            "email": user["email"],
            "name": user["name"],
            "avatar_url": user.get("avatar_url"),
            "role": user["role"],
        }
    }
