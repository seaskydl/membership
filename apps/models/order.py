from tortoise import fields, models

class Order(models.Model):
    id = fields.IntField(pk=True)
    user = fields.ForeignKeyField("models.User", related_name="orders")
    product = fields.ForeignKeyField("models.Product")
    original_amount = fields.DecimalField(max_digits=10, decimal_places=2, description="原价")
    final_amount = fields.DecimalField(max_digits=10, decimal_places=2, description="折后实际支付价")
    earned_cv = fields.DecimalField(max_digits=10, decimal_places=2, description="实际获得的CV")
    created_at = fields.DatetimeField(auto_now_add=True)

'''
3. 消费/订单日志表（db_order_logs）—— 记录单次消费对应您提到的消费 Log。
记录每一次真实的购买，用于触发“即时推荐奖”和“业绩向上燃烧”。

CREATE TABLE db_order_logs (
    order_id VARCHAR(50) PRIMARY KEY,
    user_id INT NOT NULL,                      -- 下单用户 ID
    order_amount DECIMAL(10,2) NOT NULL,       -- 实际支付现金金额
    order_pv DECIMAL(10,2) NOT NULL,           -- 该订单折算后的业绩分值 (奖金池基础)
    is_first_order TINYINT DEFAULT 1,          -- 是否是入会首购首单：1-是, 0-后期的月度重消
    payment_status VARCHAR(20) DEFAULT 'PAID', -- 支付状态
    paid_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at
    INDEX idx_user_order (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
'''
