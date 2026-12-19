from tortoise import fields, models


class BusinessRank(models.Model):
    """业务职级定义"""

    id = fields.IntField(pk=True)

    code = fields.CharField(
        max_length=30,
        unique=True
    )

    name = fields.CharField(
        max_length=50
    )

    rank = fields.IntField(
        unique=True
    )

    # 达标所需个人有效销售业绩
    required_personal_pv = fields.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0
    )

    # 达标所需团队有效销售业绩
    required_team_pv = fields.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0
    )

    # 是否启用
    is_active = fields.BooleanField(
        default=True
    )

    created_at = fields.DatetimeField(
        auto_now_add=True
    )

    class Meta:
        table = "business_ranks"

'''
这里的 PV 是我暂定的有效销售业绩指标，需要与你白皮书里的定义保持一致。

我不建议直接把奖金比例放进这张表。

因为业务职级与奖金规则不应该强绑定。
'''