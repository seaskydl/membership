from enum import IntEnum
from tortoise import fields, models

'''
这四个层级（CONSUMER、BASIC、ADVANCED、LEADER）主要代表了身份属性、入门门槛（购货套餐/点数）以及收益/奖金解锁权限的区别。
各层级核心区别
层级 (Code)      身份定位                       入门/门槛条件                           核心权益与奖金权限
--------------- ----------------------------- -------------------------------------- ------------------------------
CONSUMER (0)    纯产品终端用户                  仅注册账号或购买零售单品（不满足套餐要求）• 享受会员折扣价购买产品
普通消费者                                                                           • 无推荐奖金、组织对碰奖金等商业收益权限
                                                                                    • 不占用/不累积团队业绩 PV 点数

BASIC (1)       初级创客 / 试试看心态的推广者   购买基础套餐（如 100~200 CV 左右的入门礼包）• 解锁直接推荐奖金（零售/推荐利润）
基础合伙人                                                                             • 开始占位并累积团队点数
                                                                                     • 对碰奖金（管理奖金）比例较低或有封顶上限


ADVANCED (2)    主力经营者 / 全职/半全职代理    购买中级/高级套餐（如 400~500 CV 的中型礼包）• 享受更高比例的推荐奖金
高级合伙人                                                                              • 解锁多层级的管理对碰奖金（如可拿 1-2 代对碰提成）
                                                                                       • 拥有更高的每周/每月奖金封顶上限

LEADER (3)      核心团队领导 / 大团队长         购买顶级大套餐（如 1000+ CV 旗舰礼包）      • 全额解锁所有奖金池（包括全球分红、多代领导管理奖）
领袖合伙人                                     或达到指定团队业绩标准                     • 享受最高比例的推荐提成与对碰系数
                                                                                       • 享受最高额度的每周/每月提现封顶限制

系统设计与代码实现注意事项如果在系统中使用枚举或状态字段（如 activation_status 或 user_level）来控制这四个层级，
业务逻辑通常涉及以下规则：
升级机制（Upgrade Path）：
    一次性升级：用户通过购买特定规格的套餐直接从 BASIC 变成 LEADER。
    累积升级：用户通过补差价或在一定时间内累积个人消费/推荐业绩升级。
状态与奖金结算（Commission Logic）：
    CONSUMER 在结算脚本中直接被跳过（skip）。
    对碰奖/代数奖在计算时，需要判定当前用户的 level >= ADVANCED 或 level == LEADER 才能开启相应层级的分红算法。
'''

from enum import IntEnum

from tortoise import fields, models


class AccountStatus(IntEnum):
    """账户状态"""

    ACTIVE = 0
    FROZEN = 1
    DISABLED = 2


class MemberStatus(IntEnum):
    """会员消费生命周期"""

    REGISTERED = 0
    CONVERTED = 1
    LOYAL = 2


class MemberRole(IntEnum):
    """会员身份类型"""

    CONSUMER = 0
    PARTNER = 1


class User(models.Model):
    """统一用户账户模型"""

    id = fields.BigIntField(pk=True)

    # =====================================
    # 1. 账号基础信息
    # =====================================

    username = fields.CharField(
        max_length=50,
        unique=True,
    )

    nickname = fields.CharField(
        max_length=50,
        null=True,
    )

    avatar = fields.CharField(
        max_length=255,
        null=True,
    )

    mobile = fields.CharField(
        max_length=20,
        unique=True,
        null=True,
    )

    email = fields.CharField(
        max_length=254,
        unique=True,
        null=True,
    )

    password_hash = fields.CharField(
        max_length=255,
    )

    pay_password_hash = fields.CharField(
        max_length=255,
        null=True,
    )

    # =====================================
    # 2. 账户与会员状态
    # =====================================

    account_status = fields.IntEnumField(
        AccountStatus,
        default=AccountStatus.ACTIVE,
    )

    status = fields.IntEnumField(
        MemberStatus,
        default=MemberStatus.REGISTERED,
    )

    role = fields.IntEnumField(
        MemberRole,
        default=MemberRole.CONSUMER,
    )

    # =====================================
    # 3. 推荐关系
    # =====================================

    sponsor = fields.ForeignKeyField(
        "models.User",
        related_name="direct_referrals",
        null=True,
        on_delete=fields.RESTRICT,
    )

    sponsor_path = fields.TextField(
        default="",
    )

    invite_code = fields.CharField(
        max_length=20,
        unique=True,
        null=True,
    )

    # =====================================
    # 4. 时间信息
    # =====================================

    created_at = fields.DatetimeField(
        auto_now_add=True,
    )

    updated_at = fields.DatetimeField(
        auto_now=True,
    )

    # =====================================
    # 5. 状态判断
    # =====================================

    @property
    def is_active(self) -> bool:
        return self.account_status == AccountStatus.ACTIVE

    @property
    def is_frozen(self) -> bool:
        return self.account_status == AccountStatus.FROZEN

    @property
    def is_partner(self) -> bool:
        return self.role == MemberRole.PARTNER

    @property
    def is_converted(self) -> bool:
        return self.status in (
            MemberStatus.CONVERTED,
            MemberStatus.LOYAL,
        )

    @property
    def is_loyal(self) -> bool:
        return self.status == MemberStatus.LOYAL

    # =====================================
    # 6. 账户管理方法
    # =====================================

    async def freeze(self):
        self.account_status = AccountStatus.FROZEN

        await self.save(
            update_fields=[
                "account_status",
                "updated_at",
            ]
        )

    async def unfreeze(self):
        self.account_status = AccountStatus.ACTIVE

        await self.save(
            update_fields=[
                "account_status",
                "updated_at",
            ]
        )

    class Meta:
        table = "users"
        indexes = [
            ("role", "account_status"),
        ]

#INDEX idx_referrer (sponsor_id)

'''
1. 普通用户注册（Consumer Signup）

创建记录：role = MemberRole.CONSUMER，sponsor 设为推荐人（若有）。

行为特征：只有直推关系，不占用双轨放置节点（parent 和 position 留空）。

2. 升级/购买套餐成为合伙人（Upgrade to Partner）

无需新建数据记录，直接在原有账户记录上更新：

修改身份：role = MemberRole.BASIC 或 ADVANCED。

绑定放置位置：计算并写入 parent_id 与 position（进入双轨对碰树）。

生成专属于他的 invite_code（解锁招募下线的权限）。

3. Auth 鉴权体验

登录（signin）成功后，JWT 直接载入 user_id、role 与 rank_level。

路由中间件无需查库，通过 JWT 载荷直接判断当前操作者是普通消费者还是高级合伙人。

无缝平滑升级：用户从普通买家购买套餐升级为合伙人时，订单流水、历史消费记录、收货地址等数据全部保留，无需做跨表数据迁移。

高性能关系链查询：无论是拿 10 代直推分销奖，还是算左右区对碰，只需在 users 单张表内根据 tree_path 检索，避免了 users JOIN members 的联表开销。

架构清晰：auth 模块负责对 User 的身份颁发凭证，point 和 reward 模块直接作用于 User.id，模块逻辑极大简化。
'''