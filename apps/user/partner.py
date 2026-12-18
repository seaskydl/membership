from typing import Optional, List, Dict, Any
from core.security import get_current_partner
from core.hashidsvc import id_service
from apps.models import User

# ==========================================
# 2. 合伙人专属路由 (Partner 级别及以上)
# ==========================================
# 2. 只有“合伙人”可以获取邀请海报/邀请码
async def get_invite_code(partner: User):
    if partner.invite_code is None:
        partner.invite_code = id_service.encode(partner.id)
        await partner.save()
    return {"invite_code": partner.invite_code}

async def get_partner_invite_card(partner: User):
    """获取合伙人的专属邀请海报 / 邀请码"""
    if partner.invite_code is None:
        partner.invite_code = id_service.encode(partner.id)
        await partner.save()

    #TODO: Build Qr Code Url: ....
    return {"invite_code": partner.invite_code, "qr_code_url": f"https://..."}

async def get_partner_team_tree(partner: User):
    """获取合伙人的直推团队树与放置树拓扑"""
    return {"user_id": partner.id, "tree_path": partner.tree_path}

async def get_direct_referral_list(user_id: int, page: int = 1, page_size: int = 10) -> List[User]:
    """获取合伙人的直推下线列表 (Sponsor 第一代)"""
    offset = (page - 1) * page_size
    return await User.filter(sponsor_id=user_id).order_by("-created_at").offset(offset).limit(page_size)

async def build_placement_tree(node_id: Optional[int], current_depth: int, max_depth: int) -> Optional[Dict[str, Any]]:
    """递归构建双轨放置拓扑树 (Placement/对碰树)"""
    if not node_id or current_depth > max_depth:
        return None

    if not (node := await User.get_or_none(id=node_id)):
        return None

    left_child = await User.get_or_none(parent_id=node.id, position="L")
    right_child = await User.get_or_none(parent_id=node.id, position="R")

    return {
        "id": node.id,
        "username": node.username,
        "role": node.role,
        "rank_level": node.rank_level,
        "left_cv": float(node.left_cv),
        "right_cv": float(node.right_cv),
        "left": await build_placement_tree(left_child.id if left_child else None, current_depth + 1, max_depth),
        "right": await build_placement_tree(right_child.id if right_child else None, current_depth + 1, max_depth)
    }


