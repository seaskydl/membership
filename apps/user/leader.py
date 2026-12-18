from typing import Dict, Any
from fastapi import HTTPException
from apps.models import User, MemberRole

# ==========================================
# 3. 领袖级专属路由 (Leader 级别及以上)
# ==========================================

# 3. 只有“领袖级合伙人（Leader）”及以上才能查看全球分红池
async def get_global_bonus(leader: User):
    return {"message": "钻石领袖专属数据，查询成功"}

async def get_leader_bonus_overview(leader: User):
    """领袖级专属：查看团队加权分红池与无限代拓展提成看板"""
    return {
        "rank_level": leader.rank_level,
        "global_pool_share": "3%",
        "total_bonus": 12500.00
    }

async def calculate_leader_analytics(leader: User) -> Dict[str, Any]:
    """利用 Path Enumeration 统计领袖整个直系团队 (无限代) 拓扑与业绩"""
    try:
        prefix_path = f"{leader.tree_path or ''}{leader.id}/"

        total_team = await User.filter(tree_path__startswith=prefix_path).count()
        partners_count = await User.filter(tree_path__startswith=prefix_path, role__gte=MemberRole.BASIC).count()
        leaders_count = await User.filter(tree_path__startswith=prefix_path, role=MemberRole.LEADER).count()

        return {
            "leader_id": leader.id,
            "rank_level": leader.rank_level,
            "total_team_members": total_team,
            "total_partners": partners_count,
            "total_leaders": leaders_count,
            "global_pool_qualified": leader.rank_level >= 1
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))