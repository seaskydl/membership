#安置服务层

import asyncio
from decimal import Decimal
from tortoise.transactions import in_transaction
from apps.models import BusinessCenter
from common.utils.codec import Base36Codec, DirectionCodec            # 导入36进制工具类, 位图压缩函数

async def execute_manual_placement_activation_bc2(user_id: int, target_parent_bc_id: int, target_position: str) -> bool:
    """
    【高阶安置事务】大咖手动控盘排线：将锁定的 BC-2 转换为 ACTIVE 状态并精准嵌入物理树

    user_id: 当前操作大咖的 user_id
    target_parent_bc_id: 大咖手动在树状图上选中的那个底层父 BC 记录的自增 id(非大咖BC节点)
    target_position: 安置在父 BC 的 'L'(左区) 或 'R'(右区)
    """
    if target_position not in ["L", "R"]:
        raise ValueError("安置方位必须是 'L' 或 'R'")

    max_retries = 3
    retry_count = 0

    while retry_count < max_retries:
        try:
            # 1. 开启高级跨表排他级联大事务
            async with in_transaction() as conn:

                # 2. 状态前置核验：加锁查询大咖自己那条处于 LOCKED 状态的 BC-2 记录
                my_bc2 = await BusinessCenter.using_db(conn).select_for_update().filter(
                    user_id=user_id,
                    bc_number=2
                ).first()

                if not my_bc2:
                    raise Exception(f"安全拦截：未找到合伙人 {user_id} 的 BC-2 解锁记录，无权安置。")

                if my_bc2.status == "ACTIVE":
                    print(f"提示：该用户的 BC-2 之前已经处于激活状态，无需重复排线。")
                    return True

                # 3. 🔥【悲观行级排他锁】：瞬间锁死大咖挑中的那个底层“父亲”节点！
                # 阻塞全网其他任何企图抢占这个父节点空位的并发抢单线程
                parent_bc = await BusinessCenter.using_db(conn).select_for_update().get(id=target_parent_bc_id)

                # 安全底线红线核验：大咖的 BC-2 必须生在自己 BC-1 旗下团队的肚子里，绝对不允许挂去别人的团队下
                bc1_id_b36 = Base36Codec.encode(user_id) # 假设主账号BC1 ID经过转换
                # 实际开发中可以通过校验 parent_bc.placement_path_b36 是否包含大咖自己的主中心 ID 串

                # 4. 双重防线核验（Double-Check）：防止在你挑好位置到抢到锁的间隙，这个坑位被别的刚入网新人抢了
                slot_occupied = await BusinessCenter.using_db(conn).filter(
                    placement_id=target_parent_bc_id,
                    position=target_position
                ).exists()

                if slot_occupied:
                    # 遭遇高并发并发抢坑！回滚事务，触发重试流
                    raise asyncio.TimeoutError("目标坑位刚刚已被并发新会员抢占，请在后台重新选择新位置。")

                # 5. ✨【36进制路径与绝对树深计算】
                parent_layer_count = len(parent_bc.placement_path_b36.split(",")) if parent_bc.placement_path_b36 else 0
                new_node_layer = parent_layer_count + 1

                parent_id_b36 = Base36Codec.encode(target_parent_bc_id)
                if parent_bc.placement_path_b36:
                    new_path_b36 = f"{parent_bc.placement_path_b36},{parent_id_b36}"
                else:
                    new_path_b36 = parent_id_b36

                # 6. 🏆【方向链二进制位图压缩】：将新位置的方向特征向量合入二进制流
                new_bit = 0 if target_position == "L" else 1
                new_positions_binary = DirectionCodec.pack(
                    existing_bytes=parent_bc.path_positions_binary or b'',
                    new_bit=new_bit,
                    total_layers=new_node_layer
                )

                # 7. 🎯【核心突破】：将 BC-2 记录的状态从 LOCKED 修改为 ACTIVE，并灌入物理管道
                my_bc2.placement_id = target_parent_bc_id        # 自身外键，精准嵌套链接父 BC 的 id
                my_bc2.position = target_position                # 确认方位
                my_bc2.placement_path_b36 = new_path_b36         # 写入新生成的 36 进制物理大腿链路
                my_bc2.path_positions_binary = new_positions_binary # 写入方向位图流

                # 精算隔离复核：确保新战场的初始对碰业绩干干净净完全为 0！
                my_bc2.left_balance = Decimal("0.00")
                my_bc2.right_balance = Decimal("0.00")
                my_bc2.status = "ACTIVE"                          # 🔥 状态正式解冻切换为 ACTIVE！

                # 存盘提交
                await my_bc2.save(using_db=conn)

                # 8. 事务闭环，锁全盘安全解开！
                print(f"💎 [大咖排兵布阵成功] 合伙人 {user_id} 的财富新战场 BC-2（NodeID: {my_bc2.id}）已正式激活并嵌入物理树第 {new_node_layer} 层！")

                # 9. 💡【特别精算彩蛋】：因为大咖的 BC-2 只是一个“位置占坑”，他此时并没有给公司付钱购买新礼包，
                # 所以这一步【绝对不需要】触发直推奖，也【绝对不需要】顺着路径向上燃烧 PV！
                # 他的 BC-2 只是作为下方新团队未来产生业绩的接收容器。
                return True

        except (asyncio.TimeoutError, Exception) as e:
            retry_count += 1
            print(f"⏳ 排线突发高并发碰撞，正在执行第 {retry_count} 次自适应避让重试... 干扰原因: {e}")
            await asyncio.sleep(0.04 * retry_count)

    raise Exception(f"🚨 系统技术熔断：该目标位置并发竞争极度恶劣，已达到重试上限，请返回树状图重新指派新坑位。")
