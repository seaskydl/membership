from tortoise import fields, models


class UserTaskLog(models.Model):
    id = fields.IntField(pk=True)
    user = fields.ForeignKeyField("models.User", related_name="task_logs")
    task = fields.ForeignKeyField("models.Task", related_name="user_logs")
    completed_times = fields.IntField(default=0)
    last_completed_at = fields.DatetimeField(null=True)

    class Meta:
        table = "user_task_log"
