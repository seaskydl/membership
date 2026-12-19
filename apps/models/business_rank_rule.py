from tortoise import fields, models


class BusinessRankRule(models.Model):
    """业务职级评定规则"""

    id = fields.BigIntField(pk=True)

    # 所属制度版本
    rule_set = fields.ForeignKeyField(
        "models.RankRuleSet",
        related_name="rules",
        on_delete=fields.RESTRICT,
    )

    # 对应业务职级
    rank = fields.ForeignKeyField(
        "models.BusinessRank",
        related_name="rules",
        on_delete=fields.RESTRICT,
    )

    # 个人有效销售业绩要求
    required_personal_pv = fields.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
    )

    # 团队有效销售业绩要求
    required_team_pv = fields.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
    )

    # 是否允许自动晋升
    auto_promote = fields.BooleanField(default=True)

    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "business_rank_rules"

        unique_together = (
            ("rule_set", "rank"),
        )
