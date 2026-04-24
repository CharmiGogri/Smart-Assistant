from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from enum import Enum


class TranscriptionStatus(str, Enum):
    pending = "pending"
    processing = "processing"
    done = "done"
    failed = "failed"


class UserRole(str, Enum):
    admin = "admin"
    superadmin = "superadmin"


class User(BaseModel):
    id: str
    email: str
    name: str
    avatar_url: Optional[str] = None
    role: UserRole
    created_at: datetime


class TranscriptionRecord(BaseModel):
    id: str
    telegram_user_id: str
    telegram_username: Optional[str] = None
    file_name: str
    file_type: str
    duration_seconds: Optional[int] = None
    transcript: Optional[str] = None
    summary: Optional[str] = None
    status: TranscriptionStatus
    error_message: Optional[str] = None
    created_at: datetime


class UpdateSummaryFormat(BaseModel):
    value: str


class UpdateUserRole(BaseModel):
    role: UserRole


class StatsResponse(BaseModel):
    total_transcriptions: int
    done: int
    failed: int
    pending: int
    total_users: int
