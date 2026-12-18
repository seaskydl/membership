from decimal import Decimal
from typing import List
from tortoise.transactions import in_transaction
from apps.models import User, BonusLog, MemberRole, ReferralLog

async def process_referral_reward(order_user: User, order_amount: Decimal) -> Decimal:
    """
    处理订单的直推/推荐奖励 (以两代穿透为例)
    """
    # 1. 检查是否存在直推推荐人 (Sponsor)
    if not order_user.sponsor_id:
        return Decimal("0")

    direct_sponsor = await User.get_or_none(id=order_user.sponsor_id)
    if not direct_sponsor:
        return Decimal("0")

    # 配置奖励比例 (可读取系统配置或根据 Rank 差异化)
    tier1_rate = Decimal("0.10")  # 直推 10%
    tier2_rate = Decimal("0.05")  # 间推 5%

    async with in_transaction():
        # --- 算第 1 代（直推奖） ---
        tier1_bonus = order_amount * tier1_rate
        direct_sponsor.balance += tier1_bonus
        await direct_sponsor.save()

        # 记录直推奖励流水
        await ReferralLog.create(
            referrer=direct_sponsor,
            referee=order_user,
            reward_type="cash",
            amount=tier1_bonus
        )
        await BonusLog.create(
            user=direct_sponsor,
            bonus_type="direct_referral",
            amount=tier1_bonus,
            source_user_id=order_user.id,
            remark=f"下线 {order_user.username} 下单直推奖励 ({tier1_rate * 100}%)"
        )

        # --- 算第 2 代（间推奖） ---
        if direct_sponsor.sponsor_id:
            indirect_sponsor = await User.get_or_none(id=direct_sponsor.sponsor_id)
            if indirect_sponsor and indirect_sponsor.role >= MemberRole.PARTNER:
                tier2_bonus = order_amount * tier2_rate
                indirect_sponsor.balance += tier2_bonus
                await indirect_sponsor.save()

                await BonusLog.create(
                    user=indirect_sponsor,
                    bonus_type="indirect_referral",
                    amount=tier2_bonus,
                    source_user_id=order_user.id,
                    remark=f"团队二级成员 {order_user.username} 下单间推奖励 ({tier2_rate * 100}%)"
                )

    return tier1_bonus

async def calculate_direct_bonus(order_user: User, order_amount: Decimal, ratio: Decimal = Decimal("0.10")) -> Decimal:
    """
    1. 直推奖结算：当用户下单时，向其直推上级 (Sponsor) 发放固定比例奖金
    """
    if not order_user.sponsor_id or order_amount <= 0:
        return Decimal("0")

    sponsor = await User.get_or_none(id=order_user.sponsor_id)
    if not sponsor:
        return Decimal("0")

    bonus_amount = order_amount * ratio

    async with in_transaction():
        # 增加推荐人账户余额
        sponsor.balance += bonus_amount
        await sponsor.save()

        # 记录奖金发放日志
        await BonusLog.create(
            user=sponsor,
            bonus_type="direct",
            amount=bonus_amount,
            source_user_id=order_user.id,
            remark=f"来自下线用户 {order_user.username} 下单直推奖励 ({ratio * 100}%)"
        )

    return bonus_amount


async def get_user_rewards(user_id: int, bonus_type: str = None, page: int = 1, page_size: int = 10) -> List[BonusLog]:
    """获取用户的奖金明细"""
    query = BonusLog.filter(user_id=user_id)
    if bonus_type:
        query = query.filter(bonus_type=bonus_type)

    offset = (page - 1) * page_size
    return await query.order_by("-created_at").offset(offset).limit(page_size)

async def calculate_global_leader_pool(pool_amount):
    #TODO:
    pass

    print("calculate_global_leader_pool not impl")