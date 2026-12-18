# 创建路由对象
from fastapi import APIRouter
router = APIRouter()
from . import views

# 路由挂载
def mount_app(app):
  global router
  app.include_router(router, prefix='/rewards', tags=['Rewards', '通用模块'])

'''
4. Reward (奖金与权益发放模块)

核心职责：管理用户奖金钱包(提现、转账、流水明细)与非资金权益(如折扣券、专属礼包)。

与会员结合点：

权益校验：发放推荐奖、管理奖时,调用 User/Auth 的身份信息(如“高级合伙人才能拿10代分销”)。

生成对碰奖、无限代拓展奖和全球分红流水。


如果只有双轨对碰奖(Binary Bonus),新人的正向反馈周期太长(必须拉满左右两区才能拿到钱)。推荐奖励(Referral/Direct Bonus) 可以让会员在成功推荐(Refer)新人的第一时间内拿到现金/积分回报,极大地刺激团队裂变。

设计推荐奖励逻辑时,可以从以下几种主流模式和代码实现入手：

一、 推荐奖励(Referral Bonus)的三种主流模式
首单/入门套餐直推奖(Fixed / Percentage Bonus)
机制：当被推荐人(Referee)通过推荐人的 invite_code 注册并完成首单(或购买开户套餐)时,推荐人(Referrer)获得一定比例(如 10%~20%)的现金奖励或固定的奖励金额。

多代推荐穿透奖(Multi-Tier Direct Bonus)
机制：不仅直接推荐人有奖,上级、上上级也能拿小比例提成。

例：第 1 代(直推)拿 10%,第 2 代(间推)拿 5%,第 3 代拿 2%。

折扣码/优惠券转介绍奖(Referral Coupon)
机制：如果被推荐人不想直接成为 Partner,推荐人给被推荐人发一个“专属折扣码”,被推荐人享受 9 折,推荐人获得订单金额 5% 的返现积分(类似传统电商的 Affiliates/带货模式)。

防刷与风控建议
首单/门槛限制：直推奖通常只在新人购买“开户套餐”或“首次下单”时发放,避免同一个人反复注册小号套取推荐奖励。

身份门槛（Qualifying Rank）：推荐人必须达到一定等级（如 MemberRole.BASIC 及以上合伙人）才有资格接收 Referral 提成,普通 Consumer 推荐人可以只奖励“商城购物积分（Points）”或“立减券”。

退款扣回机制：如果被推荐人退货退款,关联的 ReferralLog 对应的资金与 CV 点数需要做逆向扣减（Reverse Settlement）。
'''