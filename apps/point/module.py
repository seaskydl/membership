from decimal import Decimal
from typing import List, Dict, Any
from tortoise.transactions import in_transaction
from tortoise.expressions import F
from apps.models import User, BonusLog, MemberRole # 引入统一模型

async def propagate_cv_upwards(source_user: User, cv_amount: Decimal) -> None:
    """
    1. 业绩上抛算法：当 source_user 下单/购套产生 CV 时，沿对碰树 (Placement Tree) 向上抛给上级。
    """
    if cv_amount <= 0 or not source_user.parent_id:
        return

    current_node = source_user

    # 沿 Placement Tree 递归向上更新父节点业绩
    while current_node.parent_id:
        parent = await User.get_or_none(id=current_node.parent_id)
        if not parent:
            break

        # 判断 current_node 在 parent 的左区还是右区
        is_left = (current_node.position == "L")

        async with in_transaction():
            if is_left:
                # 原子更新左区待对碰 CV 与总累积 CV
                await User.filter(id=parent.id).update(
                    left_cv=F("left_cv") + cv_amount,
                    total_left_cv=F("total_left_cv") + cv_amount
                )
            else:
                # 原子更新右区待对碰 CV 与总累积 CV
                await User.filter(id=parent.id).update(
                    right_cv=F("right_cv") + cv_amount,
                    total_right_cv=F("total_right_cv") + cv_amount
                )

        # 继续向上追踪父节点
        current_node = parent


async def execute_binary_pairing(user: User, unit_cv: Decimal = Decimal("100.0"), bonus_per_unit: Decimal = Decimal("10.0")) -> Dict[str, Any]:
    """
    2. 对碰结算算法：计算 user 的左右区平衡对碰
       - unit_cv: 多少 CV 完成一次对碰 (如 100 CV)
       - bonus_per_unit: 每次对碰给多少奖金 (如 10 美元)
    """
    # 重新加载最新的 用户 CV 状态
    await user.refresh_from_db()

    left_cv = user.left_cv
    right_cv = user.right_cv

    # 取左右区最小额度（弱区）
    min_cv = min(left_cv, right_cv)

    if min_cv < unit_cv:
        return {
            "user_id": user.id,
            "matched_units": 0,
            "consumed_cv": Decimal("0"),
            "bonus_earned": Decimal("0"),
            "remaining_left_cv": left_cv,
            "remaining_right_cv": right_cv
        }

    # 计算可对碰次数与消耗的 CV
    matched_units = int(min_cv // unit_cv)
    consumed_cv = matched_units * unit_cv
    bonus_earned = matched_units * bonus_per_unit

    async with in_transaction():
        # 扣减左右区待对碰业绩
        user.left_cv -= consumed_cv
        user.right_cv -= consumed_cv
        await user.save()

        # 生成对碰奖金流水，通知 Reward 模块
        await BonusLog.create(
            user=user,
            bonus_type="matching",
            amount=bonus_earned,
            remark=f"左右区成功对碰 {matched_units} 组，消耗 {consumed_cv} CV"
        )

    return {
        "user_id": user.id,
        "matched_units": matched_units,
        "consumed_cv": consumed_cv,
        "bonus_earned": bonus_earned,
        "remaining_left_cv": user.left_cv,
        "remaining_right_cv": user.right_cv
    }


async def get_user_bonus_logs(user_id: int, page: int = 1, page_size: int = 10) -> List[BonusLog]:
    """获取指定用户的业绩与对碰奖金流水记录"""
    offset = (page - 1) * page_size
    return await BonusLog.filter(user_id=user_id).order_by("-created_at").offset(offset).limit(page_size)