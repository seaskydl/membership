#-----------------------
import uuid
from datetime import datetime

class OrderSystem:
    def __init__(self):
        # 使用字典存储订单，结构为 {order_id: order_details}
        self.orders = {}
        # 定义合法的状态流转（当前状态: [允许变更为的状态])
        self._STATUS_TRANSITIONS = {
            "PENDING": ["PAID", "CANCELLED"],
            "PAID": ["SHIPPED", "CANCELLED"],
            "SHIPPED": ["COMPLETED"],
            "CANCELLED": [],
            "COMPLETED": []
        }

    def create_order(self, user_id: str, items: list, total_amount: float) -> dict:
        """创建订单 (状态默认为 PENDING - 待付款)"""
        if not items or total_amount <= 0:
            raise ValueError("订单商品不能为空且总金额必须大于 0")

        order_id = f"ORD-{uuid.uuid4().hex[:8].upper()}"  # 生成 8 位简易唯一订单号

        order = {
            "order_id": order_id,
            "user_id": user_id,
            "items": items,
            "total_amount": round(total_amount, 2),
            "status": "PENDING",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        self.orders[order_id] = order
        return order

    def update_status(self, order_id: str, next_status: str) -> dict:
        """更新订单状态（带状态机流转校验）"""
        order = self.orders.get(order_id)
        if not order:
            raise KeyError(f"未找到订单号为 {order_id} 的订单")

        current_status = order["status"]
        next_status = next_status.upper()

        # 校验状态流转是否合法
        if next_status not in self._STATUS_TRANSITIONS.get(current_status, []):
            raise ValueError(f"不合法的状态变更：无法从未付/当前状态 [{current_status}] 变更为 [{next_status}]")

        order["status"] = next_status
        order["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return order

    def get_order(self, order_id: str) -> dict:
        """查询单个订单"""
        return self.orders.get(order_id)

    def get_user_orders(self, user_id: str) -> list:
        """查询指定用户的所有订单"""
        return [order for order in self.orders.values() if order["user_id"] == user_id]

# ================= 运行测试 =================
if __name__ == "__main__":
    sys = OrderSystem()

    print("--- 1. 创建订单 ---")
    my_items = [{"product": "iPhone 17", "price": 5999, "quantity": 1}]
    new_order = sys.create_order(user_id="user_1001", items=my_items, total_amount=5999.00)
    order_id = new_order["order_id"]
    print(f"成功创建订单：{order_id}，当前状态：{new_order['status']}")

    print("\n--- 2. 模拟支付订单 ---")
    sys.update_status(order_id, "PAID")
    print(f"支付成功，当前状态：{sys.get_order(order_id)['status']}")

    print("\n--- 3. 模拟异常状态流转拦截 ---")
    try:
        # 已付款的订单不能不经发货直接变更为“已完成”
        sys.update_status(order_id, "COMPLETED")
    except ValueError as e:
        print(f"拦截成功（符合预期）：{e}")

    print("\n--- 4. 模拟正常发货并完成 ---")
    sys.update_status(order_id, "SHIPPED")
    sys.update_status(order_id, "COMPLETED")
    print(f"订单最终状态：{sys.get_order(order_id)['status']}")
