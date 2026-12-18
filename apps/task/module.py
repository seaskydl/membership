import logging
from decimal import Decimal
from typing import Dict, Any
from apps.reward import module as reward_module
from apps.models import User, MemberRole, BusinessCenter, Wallet, WalletLog
from tortoise.transactions import in_transaction

logger = logging.getLogger("tasks")


async def notify_sponsor_new_referral(sponsor_id, partner_id):
    #sponsor_id - the sponsor id for this partner
    #partner_id - the new partner's id
    try:
        pass
        print("notify_sponsor_new_referral")
    except Exception as e:
        logger.error(f"通知sponsor任务失败: {str(e)}")
        return {"status": "failed", "error": str(e)}

async def run_daily_matching_task() -> Dict[str, Any]:
    """
    1. 定时任务：全网双轨对碰每日/每小时自动结算
    """
    logger.info("开始执行全网双轨对碰定时结算任务...")
    try:
        summary = await reward_module.run_daily_matching_settlement()
        logger.info(f"双轨对碰结算完成: 成功结算 {summary['rewarded_partners']} 人，发放奖金 {summary['total_bonus_distributed']} 美元")
        return {"status": "success", "summary": summary}
    except Exception as e:
        logger.error(f"双轨对碰结算任务失败: {str(e)}")
        return {"status": "failed", "error": str(e)}


async def run_monthly_leader_qualify_check() -> Dict[str, Any]:
    """
    2. 月度考核任务：检查领袖级合伙人的月度保级状态 (ABP/个人消费考核)
       若未达标则临时冻结其无限代拓展奖或全球分红资格
    """
    logger.info("开始执行领袖级月度保级考核...")
    leaders = await User.filter(role=MemberRole.LEADER).all()
    demoted_count = 0

    for leader in leaders:
        #TODO: Rule to be set.
        # 假设业务规则：领袖每个月必须有活跃消费或直推新合伙人
        # 这里进行规则校验，不达标者做标记
        is_active_this_month = True  # 替换为真实的月度消费/业绩判定逻辑

        if not is_active_this_month:
            # 标记降级或失去当月分红资格
            leader.rank_level = 0
            await leader.save()
            demoted_count += 1

    return {
        "status": "success",
        "total_checked": len(leaders),
        "unqualified_count": demoted_count
    }

async def run_global_pool_settlement_task(pool_amount: Decimal) -> Dict[str, Any]:
    """
    3. 周期任务：按季度/年度发放全球领袖分红池
    """
    logger.info(f"开始发放全球领袖分红池，总金额: {pool_amount}...")
    result = await reward_module.calculate_global_leader_pool(pool_amount)
    return {"status": "success", "result": result}


# 1. 假设系统后台配置的全局奖金拨比参数
#TODO:
MATCH_RATE = Decimal("0.10")        # 对碰奖：小区业绩的 10%
WEEKLY_CAP = Decimal("20000.00")    # 单个 BC 对碰奖周封顶：20,000 美元
MANAGEMENT_RATES = {                # 管理奖推荐线代数配置（紧缩后）：1代20%, 2代10%
    1: Decimal("0.20"),
    2: Decimal("0.10")
}
MAX_K_LIMIT = Decimal("0.65")       # 全网最高拨出率安全红线（65%）

async def execute_weekly_system_settlement():
    """
    【每周薪结算超级引擎】核心跑批脚本（周一凌晨 02:00 闭门触发）
    """
    print("⏰ [周结算] 启动全网数据快照冻结，开始批量结算周薪...")

    # 全网周账目临时缓冲区，用于最后的 K 值校验与合流派发
    weekly_payout_registry = {}  # { user_id: {"binary": 0, "management": 0} }
    total_binary_payout = Decimal("0.00")
    total_management_payout = Decimal("0.00")

    # 临时记录哪个 BC 产生了多少对碰，作为管理奖的计算基数
    bc_binary_bonus_map = {}  # { bc_id: decimal_amount }

    # 全网进单总 PV，用于计算大盘拨出率
    # 实际开发中通过查询上周 db_order_logs 的总和，此处假设本周进单 100,000 PV
    total_incoming_pv = Decimal("100000.00")

    async with in_transaction() as conn:
        # =====================================================================
        # 步骤 1：全网商务中心（BC）业绩独立对碰计算（安置线）
        # =====================================================================
        # 轮询全网所有正常的活跃商务中心
        all_active_bcs = await BusinessCenter.using_db(conn).filter(status="ACTIVE").select_for_update()

        for bc in all_active_bcs:
            # 💡 跨表联动初审：检查“人（User）”本月重消是否满足最低活跃标准
            member = await User.using_db(conn).get(user_id=bc.user_id)
            if member.monthly_personal_sales < 100.00:
                continue # 自身不活跃，本周该 BC 跳过对碰，业绩原地留存

            # 🛡️ 拦截防躺平门槛：考核该 BC 独立的左一右一开局门槛
            if bc.total_active_direct_left < 1 or bc.total_active_direct_right < 1:
                continue # 靠物理滑落躺平，拦截对碰

            # 计算碰撞基数
            match_base = min(bc.left_balance, bc.right_balance)
            if match_base <= 0:
                continue

            # 独立计算对碰奖金，并应用单 BC 周封顶截断
            binary_bonus = match_base * MATCH_RATE
            if binary_bonus > WEEKLY_CAP:
                binary_bonus = WEEKLY_CAP # 强制截断到两万美金上限

            # 扣减 db_business_centers 表中的剩余业绩其余额
            bc.left_balance -= match_base
            bc.right_balance -= match_base
            await bc.save(using_db=conn)

            # 缓存对碰结果，用于后续步骤
            bc_binary_bonus_map[bc.id] = binary_bonus
            total_binary_payout += binary_bonus

            # 归集到人
            if bc.user_id not in weekly_payout_registry:
                weekly_payout_registry[bc.user_id] = {"binary": Decimal("0"), "management": Decimal("0")}
            weekly_payout_registry[bc.user_id]["binary"] += binary_bonus

        # =====================================================================
        # 步骤 2：推荐线管理协同奖计算（深度融合【月度临时紧缩机制】）
        # =====================================================================
        # 遍历本周所有拿到了对碰奖的 BC 节点
        for source_bc_id, binary_bonus_amount in bc_binary_bonus_map.items():
            source_bc = await BusinessCenter.using_db(conn).get(id=source_bc_id)

            # 直接从用户主表调取该触发人的血缘祖先链
            child_member = await User.using_db(conn).get(user_id=source_bc.user_id)
            if not child_member.referral_path:
                continue

            # 解析血缘长辈 ID 链 ➔ ["老大ID", "老大的老大ID"...]
            referrer_ids = [int(x) for x in child_member.referral_path.split(",") if x]

            effective_generation = 1 # 紧缩后的【有效代数计数器】
            max_generations = 2       # 后台配置管理奖最高只发 2 代

            for parent_user_id in referrer_ids:
                if effective_generation > max_generations:
                    break

                # 🚨【核心紧缩动态判定】：检查这个血缘上级本月是否活跃
                parent_member = await User.using_db(conn).get(user_id=parent_user_id)
                if parent_member.monthly_personal_sales < 100.00:
                    # 💡 触发临时紧缩：此人本月躺平未消费！直接将其跳过（蒸发）
                    # referral_ids 指针继续往上走，但 effective_generation 本次不计数！
                    continue

                # 走到这里说明该上级是活跃的，开始匹配他的领奖职衔
                # 假设 rank_level=1(经理)只拿1代, rank_level>=2(钻石)拿2代
                if effective_generation == 2 and parent_member.rank_level < 2:
                    # 职衔不够拿第2代，名额消耗，不便宜更上面的人（职衔级差截断）
                    effective_generation += 1
                    continue

                # 计算管理奖
                rate = MANAGEMENT_RATES[effective_generation]
                management_bonus = binary_bonus_amount * rate
                total_management_payout += management_bonus

                # 归集到钱包分发缓存
                if parent_user_id not in weekly_payout_registry:
                    weekly_payout_registry[parent_user_id] = {"binary": Decimal("0"), "management": Decimal("0")}
                weekly_payout_registry[parent_user_id]["management"] += management_bonus

                effective_generation += 1 # 只有成功找到合格活跃的人并满足发奖，有效代数才加 1

        # =====================================================================
        # 步骤 3：全网拨出安全检查与终极 K 值纠偏机制
        # =====================================================================
        actual_total_payout = total_binary_payout + total_management_payout
        payout_ratio = actual_total_payout / total_incoming_pv

        k_factor = Decimal("1.0")
        if payout_ratio > MAX_K_LIMIT:
            # 🚨 触发 K 值终极防守熔断！计算缩水系数
            k_factor = MAX_K_LIMIT / payout_ratio
            print(f"⚠️ [风控熔断] 本周理论拨出率达 {payout_ratio*100:.2f}% 超过红线！启动 K 值调节，全网奖金乘以 {k_factor:.4f}")

        # =====================================================================
        # 步骤 4：奖金通过 K 值纠偏后，正式派发钱包并记入流水（User 钱包表）
        # =====================================================================
        for user_id, bonus_dict in weekly_payout_registry.items():
            final_binary = bonus_dict["binary"] * k_factor
            final_management = bonus_dict["management"] * k_factor

            user_wallet = await Wallet.using_db(conn).select_for_update().get(user_id=user_id)

            if final_binary > 0:
                user_wallet.cash_balance += final_binary
                await WalletLog.using_db(conn).create(
                    user_id=user_id, wallet_type="CASH", transaction_type="CREDIT_BONUS",
                    bonus_type="BINARY_MATCH", amount=final_binary, note="周结算：双轨团队对碰奖（已结算K值）"
                )
            if final_management > 0:
                user_wallet.cash_balance += final_management
                await WalletLog.using_db(conn).create(
                    user_id=user_id, wallet_type="CASH", transaction_type="CREDIT_BONUS",
                    bonus_type="COMPRESSED_MANAGEMENT", amount=final_management, note="周结算：推荐线临时紧缩管理奖（已结算K值）"
                )
            await user_wallet.save(using_db=conn)

    print(f"💰 [周结算成功] 批处理圆满完成。现金池总下发: {actual_total_payout * k_factor} 美元。")
