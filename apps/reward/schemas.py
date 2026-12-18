from pydantic import BaseModel, Field
from typing import Optional, List
from decimal import Decimal
from datetime import datetime

class SettleRewardReq(BaseModel):
    """手动触发奖金结算请求"""
    bonus_types: Optional[List[str]] = Field(default=["direct", "matching"], description="需结算的奖金类型")

class BonusDetailResp(BaseModel):
    """奖金明细响应"""
    id: int
    user_id: int
    bonus_type: str  # 'direct'(直推奖), 'matching'(对碰奖), 'leader'(领袖分红)
    amount: Decimal
    source_user_id: Optional[int] = None
    remark: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
