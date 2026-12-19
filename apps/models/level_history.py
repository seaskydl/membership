from tortoise import fields, models


class LevelHistory(models.Model):
    """会员等级变更历史"""

    id = fields.BigIntField(pk=True)

    # 所属会员
    user = fields.ForeignKeyField(
        "models.User",
        related_name="level_histories",
        on_delete=fields.RESTRICT,
    )

    rule = fields.ForeignKeyField(
        "models.MemberLevelRule",
        related_name="level_histories",
        null=True,
        on_delete=fields.RESTRICT
    )

    # 原等级
    old_level = fields.ForeignKeyField(
        "models.MemberLevel",
        related_name="previous_level_records",
        null=True,
        on_delete=fields.RESTRICT,
    )

    # 新等级
    new_level = fields.ForeignKeyField(
        "models.MemberLevel",
        related_name="new_level_records",
        on_delete=fields.RESTRICT,
    )

    # 变更前成长值
    old_growth = fields.IntField(
        default=0,
    )

    # 变更后成长值
    new_growth = fields.IntField(
        default=0,
    )

    # 变更类型
    change_type = fields.CharField(
        max_length=20,
    )

    # 变更原因
    reason = fields.CharField(
        max_length=255,
        null=True,
    )

    # 操作人（系统自动操作时为空）
    operator = fields.ForeignKeyField(
        "models.User",
        related_name="operated_level_changes",
        null=True,
        on_delete=fields.RESTRICT,
    )

    # 等级生效时间
    effective_at = fields.DatetimeField()

    # 记录创建时间
    created_at = fields.DatetimeField(
        auto_now_add=True,
    )

    class Meta:
        table = "level_histories"

        indexes = [
            ("user", "created_at"),
        ]