from tortoise import fields, models


class MemberLevelRule(models.Model):
    """会员等级升级规则"""

    id = fields.BigIntField(pk=True)

    # 所属制度版本
    rule_set = fields.ForeignKeyField(
        "models.LevelRuleSet",
        related_name="rules",
        on_delete=fields.RESTRICT,
    )

    # 对应会员等级
    level = fields.ForeignKeyField(
        "models.MemberLevel",
        related_name="rules",
        on_delete=fields.RESTRICT,
    )

    # 升级所需成长值
    required_growth = fields.IntField(default=0)

    # 是否允许该等级自动升级
    auto_upgrade = fields.BooleanField(default=True)

    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "member_level_rules"

        unique_together = (
            ("rule_set", "level"),
        )