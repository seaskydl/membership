from tortoise import fields, models


class ReferralLog(models.Model):
    """推荐奖励明细表"""
    id = fields.IntField(pk=True)
    referrer = fields.ForeignKeyField("models.User", related_name="referral_rewards") # 推荐人
    referee = fields.ForeignKeyField("models.User", related_name="referred_by_logs") # 被推荐人
    order_id = fields.BigIntField(null=True, description="关联订单ID")
    reward_type = fields.CharField(max_length=20, description="cash, point, coupon")
    amount = fields.DecimalField(max_digits=12, decimal_places=2, description="奖励数值")
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "referral_log"
