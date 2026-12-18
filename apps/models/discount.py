from decimal import Decimal
from tortoise import fields, models
from .user import MemberRole

class RankDiscount(models.Model):
    """等级折扣配置表 (可在后台动态配置)"""
    id = fields.IntField(pk=True)
    name = fields.CharField(max_length=50)
    role = fields.IntEnumField(MemberRole, description="适用会员角色")
    discount_rate = fields.DecimalField(max_digits=3, decimal_places=2, description="折扣率, 如 0.80 代表 8 折")
    cv_rate = fields.DecimalField(max_digits=3, decimal_places=2, default=Decimal("1.00"), description="CV点数计算系数")

    class Meta:
        table = "rank_discount"
