from typing import List
from fastapi import Query, Depends
from core.security import get_current_user, get_current_partner, require_min_role, get_current_user_context
from . import router_user, router_partner, router_leader, module, partner, leader
from .schemas import UpdateProfileReq, UserProfileResp, TeamNodeResp, PerformanceResp

# ==========================================
# 1. 通用路由 (所有已登录用户: Consumer / Partner / Leader)
# ==========================================
@router_user.get("/me")
async def read_user_me(current_user: module.User = Depends(get_current_user)):
    return await module.read_user_me(current_user)

@router_user.put("/me", response_model=UserProfileResp)
async def update_my_profile(
    req: UpdateProfileReq,
    current_user: module.User = Depends(get_current_user)
):
    """更新用户资料"""
    return await module.update_user_profile(current_user, req)

# ==========================================
# 2. 合伙人专属路由 (Partner 级别及以上)
# ==========================================

# 2. 只有“合伙人”可以获取邀请海报/邀请码
@router_partner.get("/invite-code")
async def get_invite_code(p: module.User = Depends(get_current_partner)):
    return await partner.get_invite_code(p)

@router_partner.get("/invite-card")
async def get_partner_invite_card(p: module.User = Depends(get_current_partner)):
    """获取合伙人的专属邀请海报 / 邀请码"""
    return await partner.get_partner_invite_card(p)

@router_partner.get("/team-tree")
async def get_partner_team_tree(p: module.User = Depends(get_current_partner)):
    """获取合伙人的直推团队树与放置树拓扑"""
    return await partner.get_partner_team_tree(p)

@router_partner.get("/direct-referrals", response_model=List[TeamNodeResp])
async def get_direct_referrals(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, le=100),
    p: module.User = Depends(get_current_partner)
):
    """获取直推下线列表"""
    return await partner.get_direct_referral_list(p.id, page, page_size)


@router_partner.get("/placement-tree")
async def get_placement_tree(
    depth: int = Query(3, le=5, description="树深度"),
    p: module.User = Depends(get_current_partner)
):
    """获取合伙人双轨对碰放置树"""
    return await partner.build_placement_tree(p.id, current_depth=1, max_depth=depth)


@router_partner.get("/performance", response_model=PerformanceResp)
async def get_my_performance(p: module.User = Depends(get_current_partner)):
    """查看待对碰 CV 余额及历史累积 CV"""
    return PerformanceResp(
        left_cv=p.left_cv,
        right_cv=p.right_cv,
        total_left_cv=p.total_left_cv,
        total_right_cv=p.total_right_cv
    )

# ==========================================
# 3. 领袖级专属路由 (Leader 级别及以上)
# ==========================================

# 3. 只有“领袖级合伙人（Leader）”及以上才能查看全球分红池
@router_leader.get("/bonus-pool")
async def get_global_bonus(l: module.User = Depends(require_min_role(leader.MemberRole.LEADER))):
    return await leader.get_global_bonus(l)

@router_leader.get("/bonus-overview")
async def get_leader_bonus_overview(l: module.User = Depends(require_min_role(leader.MemberRole.LEADER))):
    """领袖级专属：查看团队加权分红池与无限代拓展提成看板"""
    return await leader.get_leader_bonus_overview(l)

@router_leader.get("/team-analytics")
async def get_leader_team_analytics(
    l: module.User = Depends(require_min_role(leader.MemberRole.LEADER))
):
    """领袖专属：团队无限代透视分析与加权分红指标"""
    return await leader.calculate_leader_analytics(l)