# =====================================================================
# 💰 3. 财务账户余额表（db_wallets 转 Tortoise-ORM）
# =====================================================================

from tortoise import fields
from tortoise.models import Model

class Wallet(Model):
    user_id = fields.IntField(pk=True, description="用户ID")
    cash_balance = fields.DecimalField(max_digits=12, decimal_places=2, default=0.00, description="可提现现金钱包余额(直推奖、对碰奖落在这里)")
    coupon_points = fields.DecimalField(max_digits=12, decimal_places=2, default=0.00, description="新人消费券/购物积分余额(只能用于内部抵扣)")
    frozen_balance = fields.DecimalField(max_digits=12, decimal_places=2, default=0.00, description="结算中/退货期锁定的冻结资金")
    created_at = fields.DatetimeField(auto_now_add=True, description="创建时间")
    updated_at = fields.DatetimeField(auto_now=True, description="更新时间")

    class Meta:
        table = "wallets"
        table_description = "财务账户表"

    def __str__(self):
        return f"<DbWallet user_id={self.user_id} cash={self.cash_balance}>"


'''
财务账户与流水表（db_wallets & db_wallet_logs）对应您提到的账户表。
我们通常把“实时余额”和“变动流水”拆成两张表，保证账目绝对严密、可追溯。钱包余额表（db_wallets）
'''