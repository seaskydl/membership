from tortoise import fields, models


class Reward(models.Model):
    id = fields.IntField(pk=True)
    sku_name = fields.CharField(max_length=100)
    points_cost = fields.IntField()
    stock = fields.IntField(default=0)
    status = fields.IntField(default=1)

    class Meta:
        table = "rewards_catalog"
