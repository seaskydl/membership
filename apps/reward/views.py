from typing import List, Optional
from fastapi import Query, Depends
from core.security import get_current_partner
from . import router, module
from .schemas import BonusDetailResp

# ==========================================
# 1. 个人奖金查询接口 (Partner 及以上)
# ==========================================

@router.get("/my-bonuses", response_model=List[BonusDetailResp])
async def get_my_bonuses(
    bonus_type: Optional[str] = Query(None, description="奖金类型: direct, matching, leader_pool"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, le=100),
    partner: module.User = Depends(get_current_partner)
):
    """合伙人查询个人的奖金收益明细"""
    return await module.get_user_rewards(partner.id, bonus_type, page, page_size)

