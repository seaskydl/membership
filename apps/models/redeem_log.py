from tortoise import fields, models


class RedeemLog(models.Model):
    id = fields.IntField(pk=True)
    user = fields.ForeignKeyField("models.User", related_name="redeems")
    reward = fields.ForeignKeyField("models.Reward", related_name="redeems")
    points_used = fields.IntField()
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "redeem_log"
