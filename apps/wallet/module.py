from tortoise.transactions import in_transaction
from decimal import Decimal
from apps.models import Wallet, WalletLog

async def execute_user_refund(user_id: int, refund_amount: float, order_id: str):
    """
    【原子财务事务】执行用户退款入账（CREDIT_REFUND），确保钱包与流水绝对平平
    """
    amount_dec = Decimal(str(refund_amount))

    # 使用 Tortoise-ORM 的事务上下文管理器，任何一步失败，全盘自动回滚
    async with in_transaction() as conn:

        # 1. 🔥 悲观锁锁定用户的钱包行，防止并发更新导致的脏读
        wallet = await Wallet.select_for_update().using_db(conn).get(user_id=user_id)

        # 2. 执行加法：退款资产增加
        wallet.cash_balance += amount_dec
        await wallet.save(using_db=conn)

        # 3. 写入严密的金融流水日志（退款属于 CREDIT 贷方增加）
        await WalletLog.create(
            user_id=user_id,
            wallet_type="CASH",
            transaction_type="CREDIT_REFUND",  # 🌟 完美的退款入账标签
            amount=amount_dec,
            note=f"订单 {order_id} 售后退款成功，资金原路返还钱包",
            status="PAID",
            using_db=conn
        )

    print(f"💰 用户 {user_id} 的 {refund_amount} 元退款已安全入账，流水已成功审计。")
