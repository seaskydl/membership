#每周薪批量对碰与管理奖临时紧缩结算跑批脚本
import asyncio
from decimal import Decimal
from tortoise.transactions import in_transaction
from apps.models import User, BusinessCenter, Wallet, WalletLog

# =====================================================================
# ⚙️ 后台精算核心拨比配置参数
# =====================================================================
MATCH_RATE = Decimal("0.10")         # 对碰奖：小区业绩的 10%
WEEKLY_CAP = Decimal("20000.00")     # 单个 BC 独立的周对碰奖金封顶上限
MAX_K_LIMIT = Decimal("0.65")        # 全网总奖金拨出率安全熔断红线（65%）

MANAGEMENT_RATES = {                 # 管理奖推荐线（血缘树）紧缩后的多代拨比配置
    1: Decimal("0.20"),              # 紧缩后第 1 代领下线对碰奖的 20%
    2: Decimal("0.10")               # 紧缩后第 2 代领下线对碰奖的 10%
}

'''
结算引擎的三大硬核风控防线
跨表活跃度过滤（monthly_personal_sales < 100）：
    在第一阶段，系统直接通过 BC 表的 user_id 联查 Member 表。如果发现该用户的当月重消没达标，直接将他整个人移出对碰队列 [INDEX, INDEX]。
    这极大提高了服务器的跑批效率，因为不合格的人连进内存算 min(L, R) 的资格都没有。
血缘临时紧缩的“跳跃指针”：
    在第二阶段算管理奖时，如果中间某一代推荐人是不活跃状态（如小张的师父本月没消费），系统在代码循环里直接不为他计算奖金，且不占用 effective_generation
    （有效代数）的名额，继续顺着 referrer_ids 数组往上探寻。这就保证了奖金穿透僵尸层，精准发给真正干活的领导人 [INDEX]。
银行级复式流水的 CREDIT_BONUS 闭环：
    发出的每一笔钱在 wallet_logs 表里都有绝对唯一的交易类型 CREDIT_BONUS，且打上了对应的 bonus_type（BINARY_MATCH 或 COMPRESSED_MANAGEMENT）标签。
    月底对账时，公司财务执行一条 SUM 语句就能对全网的奖金拨比一目了然，实现了最严密的内控审计。
'''

async def is_active_bc(conn, bc):
    # 💡 跨表联动审核1：检查这个 BC 归属的“人（User）”，看他本月个人累计重消是否达标
    member = await User.using_db(conn).get(user_id=bc.user_id)
    if member.monthly_personal_sales < 100.00: #NOTE: 检查member是否活跃
        # 自身不活跃：本周该 BC 彻底剥夺对碰领奖权！业绩原地留存不扣减，用于帮上级燃烧
        return False

    # 🛡️ 跨表联动审核2：防躺平门槛拦截。该 BC 独立的左一右一开局门槛必须达成
    if bc.total_active_direct_left < 1 or bc.total_active_direct_right < 1:
        # 靠滑落躺平：虽然自身重消买了，但没有亲手带出两边的活跃线，拦截领奖，业绩保留
        return False

    return True

async def execute_weekly_binary_and_matching_settlement(incoming_pv_this_week: float):
    """
    【每周薪结算超级引擎】核心跑批脚本
    触发时机：每周日深夜 24:00 截单冻结数据后，周一凌晨 02:00 定时任务（Cron Job）闭门触发。
    """
    print("⏰ [周结算] 数据全盘冻结完毕，开始批量处理全网双轨对碰与管理奖临时紧缩...")

    # 10进制全局本周进单总 PV，用于期末进行大盘拨出率 K 值熔断审计
    total_incoming_pv = Decimal(str(incoming_pv_this_week))
    if total_incoming_pv <= 0:
        print("系统提示：本周进单总业绩为0，无须对碰，流程终止。")
        return

    # 全网周账目临时内存缓冲区（防止跑批过程中发生频繁的中间数据写盘）
    # 格式: { user_id: {"binary": Decimal, "management": Decimal} }
    weekly_payout_registry = {}

    # 核心内存靶心：用来缓存本周“哪个具体的 BC 节点对碰拿了多少钱”，作为后续算管理奖的精准基数
    bc_binary_bonus_matrix = {} # { bc_id: binary_bonus_amount }

    total_theoretical_binary = Decimal("0.00")
    total_theoretical_management = Decimal("0.00")

    # 启动最高隔离级别的跨表级联数据库大事务，确保账目绝对的原子性
    async with in_transaction() as conn:
        # =====================================================================
        # 🏁 【第一战役】：全网商务中心（BC）业绩独立对碰计算（安置线二叉树）
        # =====================================================================
        # 使用 select_for_update() 行锁，将全网所有活跃的 BC 记录全部锁死，防止跑批期间并发脏读
        all_active_bcs = await BusinessCenter.using_db(conn).filter(status="ACTIVE").select_for_update()

        for bc in all_active_bcs:
            if is_active_bc(conn, bc):
                continue

            '''
            # 💡 跨表联动审核1：检查这个 BC 归属的“人（User）”，看他本月个人累计重消是否达标
            member = await User.using_db(conn).get(user_id=bc.user_id)
            if member.monthly_personal_sales < 100.00: #NOTE: 检查member是否活跃
                # 自身不活跃：本周该 BC 彻底剥夺对碰领奖权！业绩原地留存不扣减，用于帮上级燃烧
                continue

            # 🛡️ 跨表联动审核2：防躺平门槛拦截。该 BC 独立的左一右一开局门槛必须达成
            if bc.total_active_direct_left < 1 or bc.total_active_direct_right < 1:
                # 靠滑落躺平：虽然自身重消买了，但没有亲手带出两边的活跃线，拦截领奖，业绩保留
                continue
            '''

            # 计算本周碰撞基数
            match_base = min(bc.left_balance, bc.right_balance)
            if match_base <= 0:
                continue # 单边或无业绩，不触发碰撞

            # 独立计算对碰奖金
            binary_bonus = match_base * MATCH_RATE

            # 🛡️ 极限周封顶防火墙控制
            if binary_bonus > WEEKLY_CAP:
                binary_bonus = WEEKLY_CAP # 强行截断至两万美金上限，超出部分的对碰业绩沉淀给公司

            # 扣减当前商务中心对应行在数据库里的剩余业绩余额
            bc.left_balance -= match_base
            bc.right_balance -= match_base
            await bc.save(using_db=conn)

            # 将该 BC 产生的对碰奖计入内存矩阵，作为后面推荐线上溯发奖的基数
            bc_binary_bonus_matrix[bc.id] = binary_bonus
            total_theoretical_binary += binary_bonus

            # 归集到自然人名下的临时账目本
            if bc.user_id not in weekly_payout_registry:
                weekly_payout_registry[bc.user_id] = {"binary": Decimal("0"), "management": Decimal("0")}
            weekly_payout_registry[bc.user_id]["binary"] += binary_bonus

        # =====================================================================
        # 👥 【第二战役】：推荐线管理协同奖计算（血缘多叉树 ➔ 深度结合【临时紧缩】）
        # =====================================================================
        # 只有下面的人拿到了对碰奖，上面的推荐线长辈才能拿管理奖
        for source_bc_id, binary_bonus_amount in bc_binary_bonus_matrix.items():
            source_bc = await BusinessCenter.using_db(conn).get(id=source_bc_id)

            # 直接从用户主表（Member）里调取当前获利合伙人的血缘路径（referral_path）
            child_member = await User.using_db(conn).get(user_id=source_bc.user_id)
            if not child_member.referral_path:
                continue # 没有上线，说明是公司1号初始金三角本身，无需上溯管理奖

            # 解析出由近及远的所有推荐人 user_id 数组 ➔ [师父ID, 师爷ID, 太师爷ID...]
            referrer_ids = [int(x) for x in child_member.referral_path.split(",") if x]

            effective_generation = 1  # 紧缩后的【有效代数计数器】
            max_generations = 2       # 假设当前后台配置管理奖只发放紧缩后前 2 代

            for parent_user_id in referrer_ids:
                if effective_generation > max_generations:
                    break # 超过设定的最高考核代数，终止上溯

                # 🚨【核心紧缩动态判定点】：检查这个血缘上级本月是否属于活跃合伙人
                parent_member = await User.using_db(conn).get(user_id=parent_user_id)
                if parent_member.monthly_personal_sales < 100.00:
                    # 💡 触发月度临时紧缩：此人本月躺平未消费！
                    # 推荐人指针继续往上走，但有效代数计数器本轮【绝对不累加】！利益向其上方合格节点蒸发跳跃
                    continue

                # 走到这里说明该上级是活跃的。匹配他的领奖职衔门槛
                # 规则： rank_level=1(经理)只拿1代； rank_level>=2(钻石)有资格拿2代
                if effective_generation == 2 and parent_member.rank_level < 2:
                    # 职衔不够：名额在此处发生“职衔级差截断”消耗，不便宜更上面的人，有效代数加 1 结束当前轮次
                    effective_generation += 1
                    continue

                # 计算属于这位长辈的管理奖金
                rate = MANAGEMENT_RATES[effective_generation]
                management_bonus = binary_bonus_amount * rate
                total_theoretical_management += management_bonus

                # 归集到上级的临时钱包合并账本
                if parent_user_id not in weekly_payout_registry:
                    weekly_payout_registry[parent_user_id] = {"binary": Decimal("0"), "management": Decimal("0")}
                weekly_payout_registry[parent_user_id]["management"] += management_bonus

                # 唯有成功找到合格活跃的人并满足发奖条件后，有效代数计数器才递增 1
                effective_generation += 1

        # =====================================================================
        # 🛡️ 【第三战役】：全网拨出率大盘安全审计与 K 值终极对冲
        # =====================================================================
        total_theoretical_payout = total_theoretical_binary + total_theoretical_management
        payout_ratio = total_theoretical_payout / total_incoming_pv

        k_factor = Decimal("1.0")
        if payout_ratio > MAX_K_LIMIT:
            # 🚨 触发 K 值熔断！计算安全折水系数，锁死公司最高损失边界
            k_factor = MAX_K_LIMIT / payout_ratio
            print(f"⚠️ [风控熔断警告] 本周理论拨出率达 {payout_ratio*100:.2f}%！自动启动 K 值调节，全网拨出统一乘以系数: {k_factor:.4f}")

        # =====================================================================
        # 💰 【第四战役】：奖金正式下发，并严格按规范交易类型写入金融流水（User 钱包表）
        # =====================================================================
        for user_id, bonus_dict in weekly_payout_registry.items():
            # 经过 K 值校正后的最终实发金额
            final_binary = bonus_dict["binary"] * k_factor
            final_management = bonus_dict["management"] * k_factor

            # 行锁保护钱包，准备发钱
            user_wallet = await Wallet.using_db(conn).select_for_update().get(user_id=user_id)

            # 1. 派发对碰奖
            if final_binary > 0:
                user_wallet.cash_balance += final_binary
                # 严格按照规范：动作 BONUS, 方向 CREDIT -> 复合交易类型 CREDIT_BONUS 写入审计流水
                await WalletLog.using_db(conn).create(
                    user_id=user_id,
                    wallet_type="CASH",
                    transaction_type="CREDIT_BONUS",  # 🌟 规范交易类型
                    bonus_type="BINARY_MATCH",       # 业绩对碰小类
                    amount=final_binary,
                    status="PAID",
                    note="周薪结算：双轨团队对碰奖金（已应用大盘K值折水）"
                )

            # 2. 派发管理奖
            if final_management > 0:
                user_wallet.cash_balance += final_management
                await WalletLog.using_db(conn).create(
                    user_id=user_id,
                    wallet_type="CASH",
                    transaction_type="CREDIT_BONUS",  # 🌟 规范交易类型
                    bonus_type="COMPRESSED_MANAGEMENT", # 动态紧缩管理小类
                    amount=final_management,
                    status="PAID",
                    note="周薪结算：推荐线代数协同管理奖金（已应用月度动态紧缩与K值）"
                )

            # 存盘写入
            await user_wallet.save(using_db=conn)

    print(f"🏆 [结算成功] 本周薪批量跑批及金融流水账目审计圆满完成。全网实发总奖金: {total_theoretical_payout * k_factor:.2f} 美元。")
