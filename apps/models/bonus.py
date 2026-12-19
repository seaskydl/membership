from tortoise import fields, models

class BonusLog(models.Model):
    """会员奖金明细记录表"""

    id = fields.BigIntField(pk=True)

    # 奖金所属会员
    member = fields.ForeignKeyField(
        "models.User",
        related_name="bonuses",
        on_delete=fields.RESTRICT,
    )

    # 奖金类型
    bonus_type = fields.CharField(
        max_length=20,
        db_index=True,
    )

    # 奖金金额
    amount = fields.DecimalField(
        max_digits=18,
        decimal_places=2,
    )

    # 业绩来源会员
    source_member = fields.ForeignKeyField(
        "models.User",
        related_name="generated_bonuses",
        null=True,
        on_delete=fields.RESTRICT,
    )

    # 奖金状态
    status = fields.CharField(
        max_length=20,
        default="pending",
        db_index=True,
    )

    # 创建时间
    created_at = fields.DatetimeField(
        auto_now_add=True,
    )

    # 结算时间
    settled_at = fields.DatetimeField(
        null=True,
    )

    class Meta:
        table = "bonus_logs"
        indexes = [
            ("member", "created_at"),
        ]


#BonusSettlement	bonus_settlements	奖金结算批次
#WalletTransaction	wallet_transactions	实际钱包资金流水