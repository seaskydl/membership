from typing import List
from fastapi import Query, Depends, HTTPException
from core.security import get_current_partner, require_min_role
from . import router, module
from .schemas import CVLogResp, PairingResultResp, CVTransferReq

# ==========================================
# 1. 普通合伙人接口 (Partner 及以上)
# ==========================================

@router.get("/logs", response_model=List[CVLogResp])
async def get_my_cv_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, le=100),
    partner: module.User = Depends(get_current_partner)
):
    """查看个人业绩流转与对碰奖金日志"""
    return await module.get_user_bonus_logs(partner.id, page, page_size)


@router.post("/trigger-pairing", response_model=PairingResultResp)
async def trigger_manual_pairing(partner: module.User = Depends(get_current_partner)):
    """
    手动触发当前账号的左右区对碰结算 (亦可由 Task 模块定时自动触发)
    """
    result = await module.execute_binary_pairing(partner)
    return result


# ==========================================
# 2. 管理员 / 系统内部调用的高级接口
# ==========================================

@router.post("/admin/grant-cv")
async def admin_grant_cv(
    req: CVTransferReq,
    admin: module.User = Depends(require_min_role(module.MemberRole.LEADER))  # 示例：需领袖及以上/管理员权限
):
    """
    管理员向指定用户充值 CV 业绩，并自动触发业绩向上抛机制
    """
    target_user = await module.User.get_or_none(id=req.target_user_id)
    if not target_user:
        raise HTTPException(status_code=404, detail="目标用户不存在")

    # 执行业绩上抛
    await module.propagate_cv_upwards(target_user, req.cv_amount)
    return {"status": "success", "message": f"成功向用户 {target_user.username} 上抛 {req.cv_amount} CV"}