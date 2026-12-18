# app/coupon/module.py
from decimal import Decimal
from fastapi import HTTPException
from apps.models import User, MemberRole

#TODO:
async def validate_rank_coupon(coupon_code: str, user: User) -> Decimal:
    """校验折扣码是否适用当前用户的 Rank"""
    # 示例折扣码规则：
    # LEADER60 -> 仅限 LEADER 级，打 6 折
    # PARTNER80 -> 仅限 PARTNER 及以上，打 8 折

    if coupon_code == "LEADER60":
        if user.role < MemberRole.LEADER:
            raise HTTPException(status_code=403, detail="该折扣码仅限领袖级会员使用")
        return Decimal("0.60")

    if coupon_code == "PARTNER80":
        if user.role < MemberRole.PARTNER:
            raise HTTPException(status_code=403, detail="该折扣码仅限合伙人及以上会员使用")
        return Decimal("0.80")

    raise HTTPException(status_code=400, detail="无效的折扣码")

'''
CV 计算与折扣的联动：

需明确业务规则：商品打折后，向上抛转的 CV 是按原价抛还是按折后价抛？

一般直销系统会选择“等比例缩减 CV”或“固定 CV”，需防止低价买入却抛出高额 CV 导致系统“爆板（拨出率过高导致亏损）”。

越级代购/囤货风控：

领袖（6 折）可能会帮普通会员（原价）代下单赚取差价。如果业务上不允许代购，订单的收货人/账号必须严格校验限制。
'''