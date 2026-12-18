from enum import Enum
from tortoise import fields
from tortoise.models import Model


class BonusType(str, Enum):
    REFERRAL = "REFERRAL"  # 直推奖
    BINARY_MATCH = "BINARY_MATCH"  # 对碰奖
    COMPRESSED_MANAGEMENT = "COMPRESSED_MANAGEMENT"  # 管理奖
    WELCOME_COUPON = "WELCOME_COUPON"  # 新人券


class WalletType(str, Enum):
    CASH = "CASH"  # 现金钱包
    COUPON = "COUPON"  # 消费券钱包

class TranType(str, Enum):
    CREDIT_BONUS = "bonus" #奖金发放
    CREDIT_WELCOME = "welcome" #新人券
    CREDIT_REFUND = "refund" #退款返还
    DEBIT_WITHDRAW = "withdraw" #提现扣除
    DEBIT_CONSUME = "consum"#消费抵扣
    DEBIT_PENALTY = "penalty" #强行罚扣

#transaction_type（交易/入账类型）作用：这笔钱是进还是出，以及是因为什么业务动作引起的。常见取值：
#方向维度：CREDIT（贷/增加/收入） / DEBIT（借/减少/支出）。业务动作维度：BONUS（奖金发放） / WITHDRAW（提现扣除） / CONSUME（消费抵扣） / REFUND（退款返还）。

'''
业务场景                影响哪个口袋 (wallet_type)  交易大类 (action)   记账方向 (direction)    最终交易类型 (transaction_type)     钱包余额变化
拿直推奖/对碰奖/管理奖      CASH                   BONUS               CREDIT (增加)           CREDIT_BONUS                    ➕ 现金增加
新入会获得系统消费券        COUPON                 WELCOME             CREDIT (增加)           CREDIT_WELCOME                  ➕ 消费券增加
会员商城退货，资金原路退回  CASH 或 COUPON          REFUND              CREDIT (增加)           CREDIT_REFUND                    ➕ 余额退回
增加合伙人申请奖金提现      CASH                    WITHDRAW            DEBIT (减少)            DEBIT_WITHDRAW                  ➖ 现金扣减在
商城购物时用消费券抵扣      COUPON                  CONSUME             DEBIT (减少)            DEBIT_CONSUME                   ➖ 消费券扣减
恶意套现被公司官方强行罚扣  CASH                    PENALTY             DEBIT (减少)            DEBIT_PENALTY                   ➖ 现金强制扣减


'''
class  WalletLogStatus(str, Enum):
    PAID = "PAID"  # 已到账
    LOCKED = "LOCKED" #直推奖计入退货锁仓期
    PREVIEW = "PREVIEW"  # 待解锁预估


class WalletLog(Model):
    # 自增流水号（主键）
    id = fields.BigIntField(pk=True, description="日志ID")

    # 关联归人：这笔钱发给了哪个自然人用户
    user_id = fields.IntField(
        index=True, description="收到钱的用户 ID"
    )  # 对应 MySQL 索引 idx_user_wallet

    # 奖金类型：REFERRAL(直推奖), BINARY_MATCH(对碰奖), COMPRESSED_MANAGEMENT(管理奖), WELCOME_COUPON(新人券)
    bonus_type = fields.CharEnumField(
        BonusType, max_length=50, description="奖金类型"
    )

    # 变动金额/积分（支持两位小数的精确财务计算）
    amount = fields.DecimalField(
        max_digits=12, decimal_places=2, description="变动金额/积分"
    )

    # 钱包类型分类：CASH (现金钱包) 或 COUPON (消费券/积分钱包)
    wallet_type = fields.CharEnumField(
        WalletType, max_length=20, description="钱包类型"
    )

    # 🔄 维度二：交易/记账类型（如 CREDIT_BONUS 收入奖金，DEBIT_WITHDRAW 支出提现）
    transaction_type = fields.CharEnumField(
        TranType, max_length=20, description="交易类型"
    ) # e.g., CREDIT_BONUS, DEBIT_WITHDRAW, DEBIT_CONSUME


    # 💡 核心对账追踪：这笔奖金是由哪个下线用户的什么动作触发的？
    #（例如：小王进单触发了你的直推奖，这里存小王的 user_id，实现完美的账目审计）
    source_user_id = fields.IntField(
        null=True,
        description="奖金来源：由哪个下线的消费或对碰触发的",
    )

    # 备注说明，如“本月动态紧缩层级奖”
    note = fields.CharField(max_length=255, null=True)

    # 状态控制：PAID(已正式发放可用), PREVIEW(结算期不活跃暂存的流失警告预显数据)
    status = fields.CharEnumField(
        WalletLogStatus, default= WalletLogStatus.PAID, max_length=20, description="日志状态"
    )
    created_at = fields.DatetimeField(
        auto_now_add=True, description="创建时间"
    )

    class Meta:
        table = "wallet_logs"
        table_description = "钱包变动日志表"
        indexes = [("user_id",)]

    def __str__(self):
        return f"<WalletLog log_id={self.id} user_id={self.user_id} {self.bonus_type}: amount={self.amount}>"
