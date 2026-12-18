from models import User, BusinessCenter, Wallet
from common.utils.codec import Base36Codec

async def initialize_gold_triangle_root():
    """
    【黄金金三角初始化】在空库中强行批量创建 1号、2号、3号官方始祖节点，锁死前两层核心机位
    """
    if await User.filter(user_id=1).exists():
        print("系统提示：黄金三角根节点已存在，无需重复初始化。")
        return

    # 1. 批量创建 1, 2, 3 号官方用户主表记录
    # 2号和3号的推荐人(referrer_id)都是1号总账号
    await User.create(user_id=1, username="SYSTEM_ROOT_POOL", user_role="PARTNER", rank_level=3, is_activated=1, referrer_id=0, referral_path="", monthly_personal_sales=99999.00)
    await User.create(user_id=2, username="ADMIN_MARKET_LEAD", user_role="PARTNER", rank_level=3, is_activated=1, referrer_id=1, referral_path="1", monthly_personal_sales=99999.00)
    await User.create(user_id=3, username="GLOBAL_PUBLIC_FUND", user_role="PARTNER", rank_level=3, is_activated=1, referrer_id=1, referral_path="1", monthly_personal_sales=99999.00)

    # 2. 批量初始化 3 个官方财务钱包
    await Wallet.create(user_id=1)
    await Wallet.create(user_id=2)
    await Wallet.create(user_id=3)

    # 3. 强行创建 1 号物理根节点 (全网宇宙中心起点)
    root_bc = await BusinessCenter.create(
        id=1, user_id=1, bc_number=1, placement_id=0, position=None, placement_path_b36="", path_positions_binary=b"", status="ACTIVE"
    )

    # 4. 强行创建 2 号物理节点 (挂在 1 号的左区 'L')
    # 1的36进制还是1
    await BusinessCenter.create(
        id=2, user_id=2, bc_number=1, placement_id=1, position="L", placement_path_b36="1", path_positions_binary=b"\x00", status="ACTIVE" # \x00 代表向左的方向位图
    )

    # 5. 强行创建 3 号物理节点 (挂在 1 号的右区 'R')
    await BusinessCenter.create(
        id=3, user_id=3, bc_number=1, placement_id=1, position="R", placement_path_b36="1", path_positions_binary=b"\x80", status="ACTIVE" # \x80 (10000000) 代表向右的方向位图
    )

    print("🏆 【金三角控盘矩阵】硬核初始化成功！")
    print(" -> 节点 1 (SYSTEM_ROOT_POOL) 已成为宇宙总根节点。")
    print(" -> 节点 2 (ADMIN_MARKET_LEAD) 已占领左区第一层黄金坑位，等待第一批大咖 A/B 挂载。")
    print(" -> 节点 3 (GLOBAL_PUBLIC_FUND) 已占领右区第一层黄金坑位，作为散客分发公池的血缘与物理温床。")
