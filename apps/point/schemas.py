from pydantic import BaseModel, Field
from typing import Optional
from decimal import Decimal
from datetime import datetime

class CVTransferReq(BaseModel):
    """手动充值/业绩发放请求 (后台/管理员使用)"""
    target_user_id: int
    cv_amount: Decimal = Field(..., gt=0, description="业绩点数")
    remark: Optional[str] = "管理员操作"

class CVLogResp(BaseModel):
    """CV 流水记录响应"""
    id: int
    user_id: int
    action_type: str  # 'earn'(上抛获得), 'matching_consume'(对碰消耗), 'manual'(手动)
    amount: Decimal
    balance_left_cv: Decimal
    balance_right_cv: Decimal
    source_user_id: Optional[int] = None
    remark: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class PairingResultResp(BaseModel):
    """对碰计算结果"""
    user_id: int
    matched_units: int
    consumed_cv: Decimal
    bonus_earned: Decimal
    remaining_left_cv: Decimal
    remaining_right_cv: Decimal