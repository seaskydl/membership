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

class MemberRole(IntEnum):
    CONSUMER = 0   # 普通消费者
    BASIC = 1      # 基础合伙人
    ADVANCED = 2   # 高级合伙人
    LEADER = 3     # 领袖合伙人

    @classmethod
    def is_consumer(cls, user):
        return user.user_role in (cls.CONSUMER,)

    @classmethod
    def is_partner(cls, user):
        return user.user_role in (cls.BASIC, cls.ADVANCED, cls.LEADER)

class MemberStatus(IntEnum):
    #actived status 0-9
    REGISTERED = 0  # 未激活/仅注册
    CONVERTED = 1   # 已激活/首购用户， 正常活跃
    LOYAL = 2   # 已完成复购的用户

    #inactived status >=10
    #FROZEN = 10     # 账户冻结

    @classmethod
    def is_actived(cls, status):
        #only about the a/c is a valid registed
        return status in (cls.REGISTERED, cls.CONVERTED, cls.LOYAL)

    @classmethod
    def is_converted(cls, user):
        return user.status in (cls.CONVERTED, cls.LOYAL)

    @classmethod
    def is_loyal(cls, user):
        return user.status in (cls.LOYAL)

    @classmethod
    def is_frozen(cls, user):
        MASK = 0x100
        return (user.status & MASK) > 0

    @classmethod
    def frozen(cls, user):
        user.status = user.status | 0x100

    @classmethod
    def defrozen(cls, user):
        user.status = user.status & 0xff

class User(models.Model):
    """统一的用户/会员模型 (Unified User/Member Model)"""
    id = fields.BigIntField(pk=True)

    # --- 1. 基础账号与认证信息 (Auth/User) ---
    username = fields.CharField(max_length=50, unique=True)
    nickname = fields.CharField(max_length=50, null=True)
    avatar = fields.CharField(max_length=255, null=True)
    mobile = fields.CharField(max_length=20, unique=True, null=True)
    email = fields.CharField(max_length=40, unique=True, null=True)
    password_hash = fields.CharField(max_length=128)
    pay_password_hash = fields.CharField(max_length=128, null=True)
    status = fields.IntEnumField(MemberStatus, default=MemberStatus.REGISTERED)

    # --- 2. 会员身份与领袖等级 (Membership) ---
    role = fields.IntEnumField(MemberRole, default=MemberRole.CONSUMER) # 当前合伙人身份
    rank_level = fields.IntField(default=0)  # 0:无, 1:一星领袖 ... 7:七钻领袖
    invite_code = fields.CharField(max_length=20, unique=True, null=True) # 自己的邀请码

   # --- 3. 关系树网络拓扑 (MLM Topology) ---
    # 直系推荐人 (Sponsor Tree)
    sponsor = fields.ForeignKeyField("models.User", related_name="direct_referrals", null=True, on_delete=fields.SET_NULL)
    sponsor_path = fields.TextField(default="") # 节点路径, 如 "1/5/12/"，用于快速判定代数, 极大地提升多代查询效率

    # 📊 🌟【核心考核字段】：当月个人重消销售额 PV
    # 每月1号凌晨清零，平时有新复购订单时实时在此字段累加
    monthly_personal_sales = fields.DecimalField(
        max_digits=10, decimal_places=2, default=0.00, description="本月个人累计重消业绩，用于判定领奖活性"
    )

    # --- 4. 统计与时间 ---
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    @property
    def is_actived(self):
        return MemberStatus.is_active(self)

    @property
    def frozen(self):
        MemberStatus.frozen(self)

    @property
    def defrozen(self):
        MemberStatus.defrozen(self)

    class Meta:
        table = "users"

#INDEX idx_referrer (sponsor_id)

class BonusLog(models.Model):
    """流水与奖金记录表"""

    id = fields.BigIntField(pk=True)
    member = fields.ForeignKeyField("models.User", related_name="bonuses")
    bonus_type = fields.CharField(
        max_length=20
    )  # referral(推荐), matrix(矩阵), matching(对碰/管理)
    amount = fields.DecimalField(max_digits=10, decimal_places=2)
    source_member = fields.ForeignKeyField(
        "models.User", null=True
    )  # 贡献业绩的下线ID
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "bonus_logs"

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