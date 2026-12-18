from common.utils.codec import Base36Codec
from apps.models import BusinessCenter, User, MemberRole
from config import settings

async def check_bc_matching_qualification(bc: BusinessCenter) -> bool:
    """
    通过关联的用户主表，审查某个具体的商务中心（BC）本周是否具备对碰领奖资格
    """
    # 1. 联动查询该 BC 的拥有者（人）的全局状态
    member = await User.get(user_id=bc.user_id)

    # 2. 刚性安全门槛：只有角色是合伙人，且【当前月个人总重消 >= 100 PV】的“人”，才给放行！
    if not MemberRole.is_partner(member) or member.monthly_personal_sales < settings.MONTHLY_PERSONAL_SALES:
        return False # 自身不活跃，直接剥夺该 BC 本周领奖资格

    # 3. 拦截防躺平门槛：该 BC 独立的左区和右区，必须各自有亲手带出来的活跃合伙人
    if bc.total_active_direct_left < settings.TOTAL_ACTIVE_DIRECT_LFET or bc.total_active_direct_right < settings.TOTAL_ACTIVE_DIRECT_RIGHT:
        return False # 靠滑落躺平，拦截领奖

    return True # 资格全盘通关，允许本周对碰发钱！


async def burn_pv_upward(user_placement_path_b36: str, order_pv: float):
    """
    【高性能业绩上溯】将 36 进制路径瞬间还原为 10 进制 ID 数组，一枪爆头批量更新业绩
    """
    if not user_placement_path_b36:
        return # 根节点，无需上溯

    # 1. 瞬间将字符串按逗号切分 ➔ ['A', 'U', '3C']
    b36_array = user_placement_path_b36.split(",")

    # 2. 利用列表推导式与工具类，瞬间将所有人还原为 10 进制数字 ➔ [10, 30, 120]
    ancestor_ids = [Base36Codec.decode(item) for item in b36_array]

    # 3. 🚀【一枪爆头批量更新】：直接向 MySQL 发送一条 IN 语句
    # 彻底告别逐层递归查询，无论多深，复杂度永远是 O(1)！
    # 沿途这 3 个商务中心的左区或右区业绩会同时被批量加上对应 PV
    #（注：实际开发中，需要结合我们在第四章设计的二进制方向链，区分沿途谁加左区、谁加右区）
    await BusinessCenter.filter(id__in=ancestor_ids).update(
        left_balance=BusinessCenter.left_balance + order_pv,
        left_total=BusinessCenter.left_total + order_pv
    )
