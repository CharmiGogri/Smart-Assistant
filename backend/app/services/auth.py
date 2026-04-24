import jwt
import httpx
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import get_settings
from app.database import get_db

security = HTTPBearer()
GOOGLE_TOKEN_INFO_URL = "https://oauth2.googleapis.com/tokeninfo"


async def verify_google_token(id_token: str) -> dict:
    async with httpx.AsyncClient() as client:
        response = await client.get(GOOGLE_TOKEN_INFO_URL, params={"id_token": id_token})
    if response.status_code != 200:
        raise HTTPException(status_code=401, detail="Invalid Google token")

    data = response.json()
    settings = get_settings()

    if data.get("aud") != settings.google_client_id:
        raise HTTPException(status_code=401, detail="Token audience mismatch")

    return data


def create_jwt(user: dict) -> str:
    settings = get_settings()
    payload = {
        "sub": user["id"],
        "email": user["email"],
        "role": user["role"],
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


async def get_current_user(credentials: HTTPAuthorizationCredentials = Security(security)) -> dict:
    return decode_jwt(credentials.credentials)


async def require_superadmin(credentials: HTTPAuthorizationCredentials = Security(security)) -> dict:
    user = decode_jwt(credentials.credentials)
    if user.get("role") != "superadmin":
        raise HTTPException(status_code=403, detail="Superadmin access required")
    return user


async def get_or_create_user(google_data: dict) -> dict:
    db = get_db()
    settings = get_settings()
    email = google_data["email"]

    result = db.table("users").select("*").eq("email", email).execute()

    if result.data:
        return result.data[0]

    # First user or designated superadmin email gets superadmin role
    role = "superadmin" if email == settings.superadmin_email else "admin"

    new_user = {
        "email": email,
        "name": google_data.get("name", email),
        "avatar_url": google_data.get("picture"),
        "role": role,
    }

    insert_result = db.table("users").insert(new_user).execute()
    return insert_result.data[0]
