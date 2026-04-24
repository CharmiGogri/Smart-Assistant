from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    telegram_bot_token: str
    telegram_webhook_secret: str = ""

    groq_api_key: str

    supabase_url: str
    supabase_anon_key: str
    supabase_service_key: str

    google_client_id: str
    google_client_secret: str

    jwt_secret: str
    frontend_url: str = "http://localhost:3000"

    superadmin_email: str = ""

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
