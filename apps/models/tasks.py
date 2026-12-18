from tortoise import fields, models


class Task(models.Model):
    id = fields.IntField(pk=True)
    task_name = fields.CharField(max_length=100)
    task_type = fields.IntField()  # 1=每日,2=每周,3=每月,4=一次性
    points_reward = fields.IntField(default=0)
    growth_reward = fields.IntField(default=0)
    limit_per_cycle = fields.IntField(default=1)
    status = fields.IntField(default=1)

    class Meta:
        table = "tasks"
