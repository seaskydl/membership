from tortoise import fields, models

class RankHistory(models.Model):
    """业务职级变更历史"""

    id = fields.BigIntField(pk=True)

    user = fields.ForeignKeyField(
        "models.User",
        related_name="rank_histories"
    )

    rule = fields.ForeignKeyField(
        "models.BusinessRankRule",
        related_name="rank_histories",
        null=True,
        on_delete=fields.RESTRICT
    )

    old_rank = fields.ForeignKeyField(
        "models.BusinessRank",
        related_name="previous_rank_records",
        null=True
    )

    new_rank = fields.ForeignKeyField(
        "models.BusinessRank",
        related_name="new_rank_records"
    )

    reason = fields.CharField(
        max_length=100
    )

    effective_at = fields.DatetimeField()

    created_at = fields.DatetimeField(
        auto_now_add=True
    )

    class Meta:
        table = "rank_histories"