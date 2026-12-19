from tortoise import fields, models

class UserLevel(models.Model):
    """用户当前等级表"""

    id = fields.IntField(pk=True)

    user = fields.OneToOneField(
        "models.User",
        related_name="level",
        on_delete=fields.CASCADE,
    )

    level = fields.ForeignKeyField(
        "models.MemberLevel",
        related_name="users",
        on_delete=fields.RESTRICT,
    )

    growth_value = fields.IntField(
        default=0,
        description="当前累计成长值",
    )

    updated_at = fields.DatetimeField(
        auto_now=True,
    )

    class Meta:
        table = "user_level"