from decimal import Decimal
from typing import Dict, Any
from tortoise.transactions import in_transaction
from apps.models import User, BonusLog, MemberRole
from apps.point import module as point_module

async def run_daily_matching_settlement() -> Dict[str, Any]:
    """
    2. 全网对碰奖批量结算 (通常由定时任务按天/按周调用)
    """
    partners = await User.filter(role__gte=MemberRole.BASIC).all()
    total_distributed = Decimal("0")
    success_count = 0

    for partner in partners:
        # 调用 point 模块的对碰计算算法
        pairing_res = await point_module.execute_binary_pairing(partner)
        bonus = pairing_res.get("bonus_earned", Decimal("0"))

        if bonus > 0:
            async with in_transaction():
                # 奖金入账到用户余额
                partner.balance += bonus
                await partner.save()

            total_distributed += bonus
            success_count += 1

    return {
        "processed_partners": len(partners),
        "rewarded_partners": success_count,
        "total_bonus_distributed": total_distributed
    }


async def calculate_global_leader_pool(pool_amount: Decimal) -> Dict[str, Any]:
    """
    3. 领袖全球加权分红 (根据符合条件的 Leader 级别加权平分)
    """
    leaders = await User.filter(role=MemberRole.LEADER).all()
    if not leaders or pool_amount <= 0:
        return {"qualified_leaders": 0, "per_leader_bonus": Decimal("0")}

    per_leader_bonus = pool_amount / Decimal(len(leaders))

    async with in_transaction():
        for leader in leaders:
            leader.balance += per_leader_bonus
            await leader.save()

            await BonusLog.create(
                user=leader,
                bonus_type="leader_pool",
                amount=per_leader_bonus,
                remark=f"全球领袖加权分红发放，共 {len(leaders)} 人平分"
            )

    return {
        "qualified_leaders": len(leaders),
        "per_leader_bonus": per_leader_bonus,
        "total_pool": pool_amount
    }
