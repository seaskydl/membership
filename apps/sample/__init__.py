# 创建路由对象
from fastapi import APIRouter
router = APIRouter()
from . import views

# 路由挂载
def mount_app(app):
  global router
  app.include_router(router, prefix='/path', tags=['path-desc', '通用模块'])

'''
4. Reward (奖金与权益发放模块)

核心职责：管理用户奖金钱包（提现、转账、流水明细）与非资金权益（如折扣券、专属礼包）。

与会员结合点：

权益校验：发放推荐奖、管理奖时，调用 User/Auth 的身份信息（如“高级合伙人才能拿10代分销”）。

生成对碰奖、无限代拓展奖和全球分红流水。

'''