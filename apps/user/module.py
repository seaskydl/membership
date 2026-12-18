import asyncio
from decimal import Decimal
from fastapi import HTTPException
from tortoise.transactions import in_transaction
from common.utils.codec import Base36Codec
from apps.models import User, BusinessCenter, Wallet, WalletLog
from .schemas import UpdateProfileReq

'''
在直销或双轨制（Binary Plan）营销体系中，“左右区平衡”（通常也叫对碰，Pairing / Binary Matching）是决定会员能拿多少“团队奖金”或“对碰奖金”的核心机制。

一、 核心原理：双轨树与左右区

在双轨体系下，每个会员名下只能直接挂 2 个分支：左边叫左区（左轨），右边叫右区（右轨）。
你推荐的所有新会员（或你上级“溢出”下来的会员），都只能放置在这两个区的下级树状网络中。

业绩生成：当左右区内的会员购买套餐或产品时，产生的业绩点数（通常称为 CV 或 PV）会自动向上累加到你的左右区业绩池中。

对碰条件：奖金发放不看你的团队有多少人，只看左右两区业绩点数的比例匹配。

二、 如何进行“平衡与对碰”（以常见的 1:1 对碰为例）

假设系统规定的对碰规则是：左右区各产生 100 CV，即可完成 1 次对碰，获得 10 美元对碰奖金。

实际场景示例：

当前业绩：

左区累计：1,000 CV

右区累计：400 CV（业绩较少的一区称为“大区/小区”或“弱区”）

触发对碰：

系统会以较小业绩的右区（400 CV）为基准，提取左区对应的 400 CV 进行 1:1 匹配对碰。

计算奖励：完成 4 组对碰（400 CV ÷ 100 CV），获得 $40 美元奖金。

业绩结算（保留与清零）：

右区：400 CV - 400 CV = 0 CV（小区业绩清零）

左区：1,000 CV - 400 CV = 600 CV（大区剩余的 600 CV 保留，等待右区新增业绩后继续对碰）

三、 为什么设计“左右区平衡”机制？

防止“瘸腿”躺赚（考核团队均衡发展）：
如果只培养出了一个极其厉害的直系下线（大区单线爆发），但另一侧（小区）没有业绩，左右区无法形成平衡对碰，你就拿不到对碰奖金。这强制会员必须去扶持另一侧弱区。

控制平台风险与奖金泡沫：
通过以“弱区业绩”作为奖金发放的上限，防止资金盘因为无限代层级提成而导致奖金超发（即崩盘）。

上级溢出与团队借力：
上级招募的第三、第四个人必须放进下级的左区或右区，这种“借力”机制能帮下线快速构建其中一侧（通常称为“公区”），下线只需集中精力做另一侧（“私区”）即可完成平衡拿奖。
'''

'''
未支付状态的合伙人处理（占位与激活）
如果合伙人注册必须“先购买套组才算有效合伙人”，可以在注册时将其状态标记为 is_active=False 或 role=CONSUMER，待支付回调成功（Point/Reward 模块通知）后再将其状态升阶为合伙人并解锁对碰树网络。

推荐码/邀请码自动生成
在合伙人注册成功后，必须为其生成全局唯一的 invite_code（如基于 user_id 的 Hash/Base62 缩略码），方便其继续向下推人。

双轨区防冲突
如果在 PartnerSignUpRequest 中允许指定 parent_id 和 position（左/右区），必须在 Auth/User 服务中开启加锁校验，确保同一个 parent 的 L 区或 R 区不会被两人同时占用。
'''

'''
1. 业绩上抛（当用户 A 下线下单产生 100 CV 时）从 A 的放置父节点（parent）开始逐级向上递归查找，沿着对碰树更新上级的 CV：
如果 A 在上级的左子树中 $\rightarrow$ 上级的 left_cv += 100, total_left_cv += 100
如果 A 在上级的右子树中 $\rightarrow$ 上级的 right_cv += 100, total_right_cv += 100

2. 周期/实时对碰结算（Task 模块执行）计算用户当前可领取的对碰奖金：
'''

# 假设 100 CV 对碰一次，奖金 10 美元
UNIT_CV = 100
BONUS_PER_UNIT = 10

MAX_DOWNLINE_COUNT = 1000


async def settle_binary_bonus(user: User):
    # 找出左右区的较小值（弱区）
    min_cv = min(user.left_cv, user.right_cv)

    if min_cv >= UNIT_CV:
        units = int(min_cv // UNIT_CV)  # 可对碰次数
        matched_cv = units * UNIT_CV  # 本次消耗的CV
        bonus_amount = units * BONUS_PER_UNIT  # 本次奖金

        # 1. 扣减已对碰的 CV
        user.left_cv -= matched_cv
        user.right_cv -= matched_cv
        await user.save()

        # 2. 写入 Reward 奖金流水表
        #TODO:
        await RewardLog.create(
            user=user, bonus_type="binary_matching", amount=bonus_amount
        )

'''
并发更新加锁：当团队多人同时下单时，上级的 left_cv / right_cv 会被频繁并发修改。在 Tortoise-ORM 中执行业绩上抛累加时，务必使用原子更新，避免覆盖数据：

Python
# 使用 F 表达式进行数据库层面的原子自增，避免脏写
from tortoise.expressions import F

await User.filter(id=parent_id).update(
    left_cv=F("left_cv") + added_cv, total_left_cv=F("total_left_cv") + added_cv
)
读写分离/扩展表：如果系统规模非常大，users 表频繁被更新 left_cv 会导致行锁冲突。此时可以考虑将 left_cv, right_cv 拆分到独立的性能子表 user_performances 中，但对于常规中小型直销系统，直接放在 User 表中效率最高。
'''

# ==========================================
# 1. 通用路由 (所有已登录用户: Consumer / Partner / Leader)
# ==========================================
#TODO:
async def read_user_me(current_user: User):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "role": current_user.role,
        "left_cv": current_user.left_cv,
        "right_cv": current_user.right_cv
    }

async def update_user_profile(user: User, req: UpdateProfileReq) -> User:
    """更新用户基础资料"""
    values = [req.nickname, req.email, req.avatar]

    # 校验是否全部为 None
    if all(v is None for v in values):
        raise HTTPException(status_code=400, detail="name、email 和 phone 不能同时为空，请至少提供一个参数")

    if req.nickname is not None:
        user.nickname = req.nickname
    if req.avatar is not None:
        user.avatar = req.avatar
    if req.email is not None:
        user.email = req.email

    await user.save()
    return user

'''
晋升规则设计 (Upgrade Rules)
直销体系通常提供 “套餐一次性达标” 和 “业绩/消费累积达标” 两种并行路径：

层级 (Level)    路径 A：一次性购买套餐 (CV)路径   B：个人累积消费 (CV)路径      C：团队业绩 (PV)
CONSUMER (0)    0 CV (仅注册)                   < 100$ CV                   无要求
BASIC (1)       购买 100 CV 入门礼包            累积 100 ~ 299 CV           无要求
ADVANCED (2)    购买 300 CV 中级礼包            累积 300 ~ 599 CV           直推 2 个 BASIC，且小轨累积 1,000 PV
LEADER (3)      购买 600+ CV 旗舰礼包           累积>= 600 CV               直推 4 个 ADVANCED，且小轨累积 5,000

PV名词解释：
CV (Commissionable Volume)：结算奖金用的个人消费分值。
PV (Point Volume)：团队或小轨产生的业绩点数。

3. 奖金与权限控制表 (Payout Matrix)在结算程序中，根据用户层级控制奖金的计算逻辑：

PythonLEVEL_PERMISSIONS = {
    UserLevel.CONSUMER: {
        "direct_bonus_rate": 0.00,  # 直推奖系数
        "binary_bonus_rate": 0.00,  # 双轨对碰奖系数
        "matching_generations": 0,  # 拿几代管理奖
        "weekly_cap": 0,            # 周奖金封顶 (USD)
    },
    UserLevel.BASIC: {
        "direct_bonus_rate": 0.10,  # 10% 直推奖
        "binary_bonus_rate": 0.05,  # 5% 对碰奖
        "matching_generations": 0,
        "weekly_cap": 500,
    },
    UserLevel.ADVANCED: {
        "direct_bonus_rate": 0.15,  # 15% 直推奖
        "binary_bonus_rate": 0.10,  # 10% 对碰奖
        "matching_generations": 1,  # 拿 1 代管理奖 (如 10%)
        "weekly_cap": 2500,
    },
    UserLevel.LEADER: {
        "direct_bonus_rate": 0.20,  # 20% 直推奖
        "binary_bonus_rate": 0.15,  # 15% 对碰奖
        "matching_generations": 3,  # 拿 3 代管理奖 (如 15%, 10%, 5%)
        "weekly_cap": 10000,
    },
}
4. 系统运行规则与风控细节状态流转与触发时机：

只在“订单支付成功”后触发：升级逻辑必须绑定在订单支付回调（Webhook）中，严禁在提交订单时升级，防止取消/假支付刷等级。
单向递进机制：只升不降（或者设置 30 天保级期）。如果发生退款（Refund），触发状态回滚校验。

高并发与防刷（乐观锁更新）：
在更新用户层级时，必须校验当前层级，确保不会因为并发处理多个订单导致状态覆盖：

async def check_and_upgrade_user(user_id: int, added_cv: int):
    async with in_transaction():
        user = await User.get_for_update(id=user_id) # 锁住用户记录

        # 计算新 CV 并判断是否达到新等级
        new_cv = user.accumulated_cv + added_cv
        new_level = calculate_level_by_cv(new_cv)

        if new_level > user.user_level:
            user.user_level = new_level
            user.accumulated_cv = new_cv
            await user.save(update_fields=["user_level", "accumulated_cv"])
            # 记录升级日志 / 触发升级奖励通知
活跃度/保级机制 (Active Status)：在此类直销体系中，除了 user_level，通常还有一个布尔值 is_active（月度活跃状态）。
规则：
用户必须每月自购（例如 50 CV），is_active 才为 True。如果 is_active 为 False，即使层级是 LEADER，当月也无法领取对碰奖和管理奖（防止静止不动白拿钱）。


'''


async def on_team_size_changed_listener(user_id: int):
    """
    【升级事件监听器】当合伙人下盘有新首购进单激活、团队人数递增时异步触发
    """
    # 1. 跨表精准盘点该合伙人首个主中心 BC-1 旗下的物理子孙团队总人数
    bc1_node = await BusinessCenter.get(user_id=user_id, bc_number=1)

    # 💡 极速路径模糊计数：查找 placement_path_b36 里包含“当前BC-1主键ID的36进制串”的所有后代行数
    from common.utils.codec import Base36Codec
    bc1_id_b36 = Base36Codec.encode(bc1_node.id)

    # SQL 等价于: WHERE placement_path_b36 LIKE '%,bc1_id_b36' OR placement_path_b36 LIKE 'bc1_id_b36,%' ...
    # 这是一个高性能扁平化树深度人数统计法，复杂度极低
    total_downline_count = await BusinessCenter.filter(
        placement_path_b36__contains=bc1_id_b36
    ).count()

    # 2. 满载考核：如果物理下盘总人数突破 1,000 人
    if total_downline_count >= MAX_DOWNLINE_COUNT:

        # 3. 跨表加锁，原子性验证该用户之前是否已经拥有或解锁过 BC-2
        async with in_transaction() as conn:
            bc2_exists = await BusinessCenter.using_db(conn).filter(
                user_id=user_id,
                bc_number=2
            ).select_for_update().exists()

            if not bc2_exists:
                # 🌟 核心风控点：正式为其解锁并自动创建全新的第二商务中心（BC-2）
                # 此时大咖尚未登录后台手动指派排线位置，因此 placement_id=0, 状态严格设为 LOCKED！
                await BusinessCenter.using_db(conn).create(
                    user_id=user_id,
                    bc_number=2,
                    placement_id=0,                  # 物理上级暂空，处于“待安置池”
                    position=None,                   # 方位暂空
                    placement_path_b36=None,         # 路径暂空
                    path_positions_binary=None,      # 方向链位图暂空
                    left_balance=Decimal("0.00"),    # 🚨 精算风控边界：新战场初始业绩铁律强制为 0！
                    right_balance=Decimal("0.00"),
                    left_total=Decimal("0.00"),
                    right_total=Decimal("0.00"),
                    status="LOCKED"                  # 🔒 锁定挂起状态！不吃滑落，不参与对碰结算
                )

                # 4. 触发前端站内信、短信弹窗或 APP Push 提示大咖“二次创业”
                await trigger_app_push_notification(
                    user_id=user_id,
                    title="🎉 恭喜解锁全新财富战场 BC-2！",
                    message="您的主中心团队已满 1,000 人！系统已为您在后台发放了全新的 BC-2 预备节点。请立即前往合伙人后台树状图选择您的‘黄金位置’进行手动安置激活，开启翻倍周薪新战场！"
                )
                print(f"🔥 [监听器唤醒] 已成功为 1000 人满载大咖 {user_id} 自动签发 LOCKED 状态的 BC-2 预备节点。")

async def trigger_app_push_notification(user_id: int, title: str, message: str):
    """虚拟 APP 消息投递 Hook"""
    pass
