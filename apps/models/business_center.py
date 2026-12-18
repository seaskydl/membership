from typing import Any
from enum import Enum
from tortoise import fields, models
from tortoise.fields.data import BinaryField


'''
刚注册未花钱 ➔ 只是 CONSUMER ➔ 不进树，不创建 BC。
完成了首购，但未申请做合伙人 ➔ 升级为 VIP_CONSUMER ➔ 进树创建 BC-1，业绩正常往上烧，但自己锁死对碰权限（只贡献，不领钱）。
完成了首购，且申请成为合伙人 ➔ 升级为正式 PARTNER ➔ 进树创建 BC-1，正常业绩上烧，满足左一右一即可对碰提现，并开始积累推荐人数以升级管理职衔。
'''

class Varbinary64Field(BinaryField):
    """
    自定义 Tortoise-ORM 字段，严格映射到数据库的 VARBINARY(64) 列。
    适用于高并发、长度确定且需要高性能位操作（如左/右方向链位图）的场景。
    """
    SQL_TYPE = "VARBINARY(64)"

    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        # VARBINARY 类型长度短，在 MySQL 中支持直接建立高效的主键索引或普通索引
        self.indexable = True

class PositionEnum(str, Enum):
    LEFT = "L"
    RIGHT = "R"

class BCStatus(int, Enum):
    ACTIVE = 0
    LOCKED = 1

#User 1:n BusinessCenter
class BusinessCenter(models.Model):
    """商务中心(Business Center Model)"""
    id = fields.BigIntField(pk=True)

    # 关联归人：该商务中心属于哪一个自然人合伙人
    user_id = fields.IntField(index=True)

    # 商务中心编号：1 代表主中心 BC-1，2 代表分身中心 BC-2，以此类推
    bc_num = fields.IntField(default=1)

    # 安置线拓扑关系（针对该商务中心独立排位）
    # 🌿 核心自关联外键：直接指向物理上级的 BC 记录主键 id！
    # Tortoise 会自动在底层数据库生成 `placement_id` 字段，彻底去除了 bc_number 复合寻址冗余
    placement  = fields.ForeignKeyField(
        "models.BusinessCenter",
        related_name="children", # 允许通过上级反向查询其物理子节点（如 center.children）
        null=True,
        on_delete=fields.SET_NULL,
        description="物理二叉树上的直接上级商务中心节点"
    )
    # 安置方位：'L' 代表挂在上级 BC 的左区，'R' 代表挂在右区
    position = fields.CharField(max_length=1, null=True, description="挂在上级BC的左区(L)或右区(R)")

    # 高性能路径压缩（36进制文本路径）
    placement_path = fields.TextField(null=True, description="由上级所有 BC 节点的自增 ID 转换成 36 进制后用逗号拼接的绝对路径串") #独立36进制路径串，如 "5YC1S,3A,9F"
    # 位图压缩方向链：利用上面自定义的 VARBINARY(64) 存储纯 bytes 字节流（0左1右）
    path_positions_binary = Varbinary64Field(null=True, description="物理路径上每一层选择左或右的二进制位图压缩") # 沿途每层相对于上级的位置（0左1右，二进制位图压缩）

    # 💰 原 Performance 表的业绩账本【完全内聚并独立归属到各个 BC】
    left_balance = fields.DecimalField(max_digits=12, decimal_places=2, default=0.00)   # 左区【剩余未对碰】PV
    right_balance = fields.DecimalField(max_digits=12, decimal_places=2, default=0.00)  # 右区【剩余未对碰】PV
    left_total = fields.DecimalField(max_digits=12, decimal_places=2, default=0.00)    # 左区【历史累计总】PV
    right_total = fields.DecimalField(max_digits=12, decimal_places=2, default=0.00)   # 右区【历史累计总】PV

    status = fields.IntField(default=BCStatus.ACTIVE, description="节点状态：ACTIVE(正常对碰), LOCKED(锁定挂起)") #ACTIVE(正常对碰), LOCKED(未解锁)

   # ⚡ 防躺平开局门槛（属于该 BC 独立管辖下、自己亲手带出来的活跃合伙人数）
    total_active_direct_left = fields.IntField(default=0)
    total_active_direct_right = fields.IntField(default=0)

    class Meta:
        table = "business_center"
        # 建立联合唯一索引，确保一个用户的一个商务中心在全网只有唯一一条记录
        unique_together = (("user_id", "bc_number"),)
    #INDEX idx_placement_lookup (placement_id, placement_bc_number)


'''
资金与资产：现金余额、购物积分、冻结资金（这些位于 wallets 表）。

个人与身份信息：会员级别（如 VIP/总裁）、注册时间、推荐人信息（位于 db_members 表）。

团队网络：推荐线树状图、安置线二叉树视图（需要根据路径动态渲染）。


在多商务中心（Multi-BC）的设计中，business_centers 表里的 status（状态：ACTIVE 或 LOCKED） 是整个会员系统用来控制“开局权限”和“防止提前薅羊毛”的核心开关。这两个状态的切换和设置，是严格遵循以下两个业务规则和时间窗口自动触发的：1. STATUS = 'ACTIVE' (活跃/正常对碰状态)当一个商务中心处于 ACTIVE 状态时，意味着它在物理树中是一个“活”的节点，不仅允许累积上下级产生的 PV 业绩，而且具备参加周结算对碰拿钱的资格。💡 触发设置时机：BC-1（主商务中心）：当新用户成功支付了首购入会礼包的那一秒，系统在创建其第一个主中心 BC-1 时，默认状态直接设置为 ACTIVE。因为他付了真金白银，理应立刻开启物理占坑和业绩累积。BC-2 / BC-3（分身商务中心）：当用户达到了我们第 5 章规划的“满载考核”（例如 BC-1 旗下总人数满 1,000 人），且他主动（或系统自动）在二叉树的最底层选好了位置完成安置入网的一瞬间，这个新诞生的 BC-2 记录的状态也会被设置为 ACTIVE。2. STATUS = 'LOCKED' (未激活/锁定分身状态)当状态为 LOCKED 时，意味着这个商务中心只是一个“幽灵占位符”或者“尚未有资格开启的新考场”。它不能用来对碰结算，甚至可能暂时不接收任何滑落业绩。在现实的资深操盘盘口中，LOCKED 状态主要用于以下两种绝妙的控盘场景：场景 A：满载已达成，但“尚未选好物理位置”的 BC-2 预备态当用户的 BC-1 刚刚满 1,000 人时，系统会自动在后台为他解锁 BC-2。但是大咖今天可能还在出差，或者还在考虑要把 BC-2 放在哪位下线的下面最合适。系统处理：在这一瞬间，系统会在 db_business_centers 里自动插入一条 BC-2 的记录，但由于还没有物理位置，它的 placement_id 是空，状态（status）被死死设为 LOCKED。解锁时机：直到大咖某天登录后台，点击“安置我的 BC-2”，并在可视化树状图里确认了位置。系统执行第 4 章的行锁安置事务，把物理路径写进去的那一刻，状态才会由 LOCKED 变更为 ACTIVE。场景 B：开盘赠送的“三中心占坑，后置激活”策略（美商极度风客玩法）为了刺激用户一开盘就买最高级别的“豪华大礼包”，公司在设计套餐时会宣称：“只要购买 $999 总裁礼包，公司直接赠送你 3 个商务中心（BC-1, BC-2, BC-3）！让你未来可以赚 3 倍的周封顶奖金！”技术漏洞：如果一开盘就把 3 个 BC 全部变成 ACTIVE 放在树里，大咖一个人就占了三个核心位置，这会造成严重的物理树空心化和穿仓风险。风控设置（LOCKED 的妙用）：当他买了 $999 礼包，系统在树里只把他的 BC-1 设为 ACTIVE 并排位。同时，系统在数据库里直接为他创建好 BC-2 和 BC-3，但是把它们的状态全部设为 LOCKED。解锁考核（通关密码）：系统在后台规则里写死：“虽然送了你 BC-2，但它是锁定的。只有当你的 BC-1 左右两区各自产生了 5,000 PV 的业绩时，你的 BC-2 才会自动转为 ACTIVE，并允许你放到最底层去开启新战场。”💻 3. 在 Python (Tortoise-ORM) 中的状态机流转业务伪代码在后端的定时批处理或业务 Hook 中，这个状态的变更逻辑非常清晰：pythonasync def check_and_unlock_next_business_center(user_id: int):
    """
    【月度/周跑批触发】检查合伙人的业绩，决定是否解锁其全新的商务中心 BC-2
    """
    # 1. 统计该用户首个主中心 BC-1 下方的总团队人数
    # 利用我们在第3章设计的物理路径进行扁平化模糊查询，性能极高
    bc1_node = await BusinessCenter.get(user_id=user_id, bc_number=1)

    # 查找物理路径中包含 BC-1 36进制ID 的子孙节点总数
    from tortoise.functions import Count
    # 假设此处通过 path 统计出了总人数
    total_team_members = await count_downline_nodes(bc1_node.id)

    # 2. 考核阈值判定：如果满 1000 人，且之前从未解锁过 BC-2
    if total_team_members >= 1000:
        bc2_exists = await BusinessCenter.filter(user_id=user_id, bc_number=2).exists()

        if not bc2_exists:
            # 🌟 触发解锁：在数据库中插入 BC-2 记录，但此时大咖还没选位置，状态必须设为 LOCKED
            await BusinessCenter.create(
                user_id=user_id,
                bc_number=2,
                placement_id=0, # 尚未安置
                status="LOCKED" # 锁定挂起状态，不参与对碰，不计业绩
            )
            # 在前端弹窗或者发送短信通知大咖去后台“排兵布阵”选位置

async def activate_locked_business_center(user_id: int, target_parent_id: int, position: str):
    """
    【大咖手动安置时触发】当大咖在树状图上选好了 BC-2 的坑位，触发此函数正式将其激活
    """
    # 执行第4章的悲观行锁事务，算好 36 进制物理路径 new_path_b36
    # ... 略去加锁和路径拼接逻辑 ...

    # 正式变更为 ACTIVE 状态，开启财富新战场
    await BusinessCenter.filter(user_id=user_id, bc_number=2).update(
        placement_id=target_parent_id,
        position=position,
        placement_path_b36=new_path_b36,
        status="ACTIVE" # 🔥 状态正式转为活跃，新战局开启！
    )

    🎨 总结白皮书的设计归宿在您的系统里，status 是老板用来拿捏大咖积极性的无形杠杆：
    你买大礼包或者业绩刚起步，公司送你的未来分身全部以 LOCKED 的形式在数据库里静静躺着，对服务器和公司财务没有任何压力。你想把它们变成 ACTIVE
    去赚取多一倍的周封顶奖金？拿你真实的团队人数或当月 PV 业绩来换！什么时候达标，什么时候完成排位，什么时候才给你变成 ACTIVE 开闸放水。

'''