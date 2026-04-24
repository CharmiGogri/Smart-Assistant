import jwt
import httpx
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException, Security, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import get_settings
from app.database import get_session
from app.models.db_models import User

security = HTTPBearer()
GOOGLE_TOKEN_INFO_URL = "https://oauth2.googleapis.com/tokeninfo"


async def verify_google_token(id_token: str) -> dict:
    async with httpx.AsyncClient() as client:
        response = await client.get(GOOGLE_TOKEN_INFO_URL, params={"id_token": id_token})
    if response.status_code != 200:
        raise HTTPException(status_code=401, detail="Invalid Google token")
    data = response.json()
    if data.get("aud") != get_settings().google_client_id:
        raise HTTPException(status_code=401, detail="Token audience mismatch")
    return data


def create_jwt(user: User) -> str:
    settings = get_settings()
    payload = {
        "sub": user.id,
        "email": user.email,
        "role": user.role,
        "exp": datetime.now(timezone.utc) + timedelta(days=7),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def decode_jwt(token: str) -> dict:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(security),
) -> dict:
    return decode_jwt(credentials.credentials)


async def require_superadmin(
    credentials: HTTPAuthorizationCredentials = Security(security),
) -> dict:
    user = decode_jwt(credentials.credentials)
    if user.get("role") != "superadmin":
        raise HTTPException(status_code=403, detail="Superadmin access required")
    return user


async def get_or_create_user(google_data: dict, session: AsyncSession) -> User:
    settings = get_settings()
    email = google_data["email"]

    result = await session.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if user:
        return user

    role = "superadmin" if email == settings.superadmin_email else "admin"
    user = User(
        email=email,
        name=google_data.get("name", email),
        avatar_url=google_data.get("picture"),
        role=role,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user
