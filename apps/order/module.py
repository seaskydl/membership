# app/order/module.py

from decimal import Decimal
from apps.models import User, Product, RankDiscount, Order, MemberRole
from apps.point import module as point_module
from apps.reward import module as reward_module

async def get_user_discount_rate(user_role: MemberRole) -> Decimal:
    """查询当前 Rank 的折扣率"""
    discount_config = await RankDiscount.get_or_none(role=user_role)
    if discount_config:
        return discount_config.discount_rate

    # 默认兜底逻辑：普通用户不折 (1.0)，合伙人 8 折，领袖 6 折
    default_rates = {
        MemberRole.BASIC: Decimal("1.00"),
        MemberRole.PARTNER: Decimal("0.80"),
        MemberRole.LEADER: Decimal("0.60"),
    }
    return default_rates.get(user_role, Decimal("1.00"))


async def create_order_with_rank_discount(user: User, product_id: int) -> Order:
    """含 Rank 折扣计价的下单逻辑"""
    product = await Product.get_or_none(id=product_id)
    if not product:
        raise ValueError("商品不存在")

    # 1. 计算会员专属折扣价
    discount_rate = await get_user_discount_rate(user.role)
    final_amount = product.base_price * discount_rate

    # 2. 按实际支付比例（或原价）计算上抛的 CV
    actual_cv = product.cv_value * discount_rate

    # 3. 创建订单
    order = await Order.create(
        user=user,
        product=product,
        original_amount=product.base_price,
        final_amount=final_amount,
        earned_cv=actual_cv
    )

    # 4. 触发直推奖结算与 CV 业绩向上抛转
    await reward_module.calculate_direct_bonus(order_user=user, order_amount=final_amount)
    await point_module.propagate_cv_upwards(source_user=user, cv_amount=actual_cv)

    return order
