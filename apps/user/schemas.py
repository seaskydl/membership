from typing import Optional
from pydantic import BaseModel
from decimal import Decimal
from datetime import datetime
from apps.models import MemberRole

class UserProfileResp(BaseModel):
    id: int
    username: str
    nickname: Optional[str] = None
    avatar: Optional[str] = None
    role: MemberRole
    rank_level: int
    invite_code: Optional[str] = None
    left_cv: Decimal
    right_cv: Decimal
    sponsor_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True

class UpdateProfileReq(BaseModel):
    nickname: Optional[str] = None
    avatar: Optional[str] = None
    email: Optional[str] = None

class TeamNodeResp(BaseModel):
    id: int
    username: str
    role: int
    rank_level: int
    left_cv: float
    right_cv: float
    left: Optional['TeamNodeResp'] = None
    right: Optional['TeamNodeResp'] = None

    created_at: datetime

    class Config:
        from_attributes = True

class PerformanceResp(BaseModel):
    left_cv: float
    right_cv: float
    total_left_cv: float
    total_right_cv: float

