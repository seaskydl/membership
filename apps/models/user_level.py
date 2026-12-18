from tortoise import fields, models


class UserLevel(models.Model):
    id = fields.IntField(pk=True)
    user = fields.OneToOneField("models.User", related_name="level")
    level = fields.ForeignKeyField("models.MemberLevel", related_name="users")
    growth_value = fields.IntField(default=0)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "user_level"
