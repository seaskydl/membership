from tortoise import fields, models


class LevelRuleSet(models.Model):
    """会员等级制度版本"""

    id = fields.BigIntField(pk=True)

    # 版本编号，同一套会员等级制度内唯一
    version = fields.IntField(unique=True)

    # 版本名称
    name = fields.CharField(max_length=100)

    # 状态：draft / published / archived
    status = fields.CharField(
        max_length=20,
        default="draft",
        db_index=True,
    )

    # 规则生效时间
    effective_from = fields.DatetimeField(null=True)

    # 规则失效时间（不包含该时间点）
    effective_to = fields.DatetimeField(null=True)

    # 规则描述
    description = fields.TextField(null=True)

    # 创建人
    created_by = fields.ForeignKeyField(
        "models.User",
        related_name="created_level_rule_sets",
        null=True,
        on_delete=fields.RESTRICT,
    )

    # 发布时间
    published_at = fields.DatetimeField(null=True)

    # 创建时间
    created_at = fields.DatetimeField(auto_now_add=True)

    # 更新时间
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "level_rule_sets"
        indexes = [
            ("status", "effective_from"),
        ]