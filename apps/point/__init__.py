# 创建路由对象
from fastapi import APIRouter
router = APIRouter()
from . import views

# 路由挂载
def mount_app(app):
  global router
  app.include_router(router, prefix='/points', tags=['Points', '通用模块'])

'''
3. Point (积分与 CV 业绩模块)

核心职责：记录并计算 CV 点数、积分流水、左右区业绩对碰。

与会员结合点：

业绩上抛：用户购套或消费产生的 CV，沿 User 模块的树状关系向上累加。

业绩快照与对碰：为满足左右区平衡（对碰奖）提供数据计算支持，维护左右区剩余 CV 余额。


数据库事务与幂等性
Point（积分）与 Reward（奖金）模块的数据操作涉及资金/资产，在 Tortoise-ORM 中必须强制使用 in_transaction()，
且必须为每笔奖金生成全局唯一的 order_sn 或 idempotency_key，防止 Task 模块重复跑批计算导致重复发奖。
'''