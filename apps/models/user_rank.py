from tortoise import fields, models


class UserRank(models.Model):
    """用户当前业务职级"""

    id = fields.BigIntField(pk=True)

    user = fields.OneToOneField(
        "models.User",
        related_name="business_rank",
        on_delete=fields.RESTRICT
    )

    rank = fields.ForeignKeyField(
        "models.BusinessRank",
        related_name="users",
        on_delete=fields.RESTRICT
    )

    # 职级生效时间
    effective_at = fields.DatetimeField(
        auto_now_add=True
    )

    updated_at = fields.DatetimeField(
        auto_now=True
    )

    class Meta:
        table = "user_ranks"

#UserRank 只保存当前职级，不保存完整的职级变化历史。
'''
会员等级：累计成长制

例如：

普通会员：0
银卡会员：1000
金卡会员：5000
钻石会员：20000

达到条件后永久保留等级，除非存在违规或者其他特殊业务规则。

业务职级：周期评定制

例如：

职级	个人有效销售业绩	团队有效销售业绩
业务代表	0	0
业务主管	1000	5000
业务经理	3000	20000
高级经理	5000	50000
总监	10000	150000

以上只是示例，不是建议你直接采用的奖金制度。

我的建议是：

每个月评定一次业务职级。
根据有效销售业绩决定下个月职级。
保存评定依据。
允许业务职级升降。
已结算的历史奖金不因后续职级变化而自动改变。

实际评定规则应当来自你的业务制度，而不是直接写死在模型中。
'''
