from decimal import Decimal
from fastapi import Query, Depends
from core.security import require_min_role
from . import router, module
from .schemas import SettlementSummaryResp

# ==========================================
# 2. 管理员 / 定时任务结算接口
# ==========================================

@router.post("/settle-matching", response_model=SettlementSummaryResp)
async def admin_trigger_matching_settlement(
    admin: module.User = Depends(require_min_role(module.MemberRole.LEADER))
):
    """
    手动/定时触发全网双轨对碰奖金结算并自动入账
    """
    summary = await module.run_daily_matching_settlement()
    return SettlementSummaryResp(
        total_users_processed=summary["processed_partners"],
        total_bonus_distributed=summary["total_bonus_distributed"],
        details=summary
    )


@router.post("/distribute-leader-pool")
async def admin_distribute_leader_pool(
    pool_amount: Decimal = Query(..., gt=0, description="本次注入分红池的总金额"),
    admin: module.User = Depends(require_min_role(module.MemberRole.LEADER))
):
    """
    管理员发放全球领袖分红池
    """
    result = await module.calculate_global_leader_pool(pool_amount)
    return {"status": "success", "data": result}