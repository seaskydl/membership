from tortoise import fields, models


class MemberLevel(models.Model):
    """会员等级定义"""

    id = fields.IntField(pk=True)

    code = fields.CharField(
        max_length=30,
        unique=True
    )

    name = fields.CharField(
        max_length=50
    )

    level = fields.IntField(
        unique=True
    )

    is_active = fields.BooleanField(
        default=True
    )

    class Meta:
        table = "member_levels"