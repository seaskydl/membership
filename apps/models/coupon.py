from tortoise import fields, models

class Coupon(models.Model):
    """专属折扣码/优惠券"""
    id = fields.BigIntField(pk=True)
    code = fields.CharField(max_length=32, unique=True)
    owner = fields.ForeignKeyField("models.User", related_name="coupons") # 该折扣码属于哪个推荐人
    discount_rate = fields.DecimalField(max_digits=3, decimal_places=2, default=0.90) # 打9折
    referrer_kickback_rate = fields.DecimalField(max_digits=3, decimal_places=2, default=0.05) # 给推荐人返利5%
    is_active = fields.BooleanField(default=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "coupons"