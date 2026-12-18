# 凯丽升级版多商务中心双轨制会员系统设计白皮书

## （供团队内部技术评审与业务定型使用规范）

---

## 🟢 第 1 章：项目概述与核心商业逻辑

### 1.1 业务背景与系统痛点

在传统的二叉树（双轨制）分销系统中，由于业绩是无限代无损上溯的，伴随会员规模的体量扩张，系统往往会面临两大致命风险：

1. **技术雪崩（高并发穿仓风险）**：一单消费触发上千层父级节点递归查询并逐层行级加锁更新，导致数据库瞬间发生行锁超时（Lock Wait Timeout）崩溃。
2. **人性漏洞（躺平寄生虫现象）**：因为存在上级物理滑落机制，导致大量不干活的“僵尸户”或普通 Consumer 物理树下方堆积了海量业绩，从而出现“一人干活，全家躺平”的寄生现象，极大地打击了真正主动开拓市场（Partner）的积极性，且导致公司大量的奖金沉淀或拨出扭曲。

### 1.2 升级版系统三大底层核密码

本系统借鉴并升级了美商经典双轨制（Calerie 模式）的精髓，通过三大顶层机制重塑系统：

* **血缘归人（User），物理归位（BC）**：用户主表（User）纯粹管理直接推荐血缘的多叉树关系；商务中心子表（BC）解耦管理每个物理节点在二叉树上的排位与独立对碰账本。
* **损失厌恶与即时正反馈**：对新人通过秒级到账的“首单满减消费券”降低破冰门槛，对推荐人通过秒级到账的“直推现金奖”点燃裂变热情，同时在后台展示因不活跃而即将被“临时紧缩”流失的管理奖金，利用强大的损失厌恶心理强迫中间层保持高复购率。
* **横向满载裂变（多商务中心制）**：当用户旗下的物理团队总人数达到 1,000 人（满载）时，系统自动为其横向解锁第二商务中心（BC-2）。大咖新拉的人脉不再往深不见底的几百层滑落，而是从 BC-2 的第一层重新横向开辟战局，从根本上杜绝“单线单腿串糖葫芦”的畸形树体拓扑，重组全网大咖持续拓新的生产力。

---

## 📊 第 2 章：核心奖金与考核机制设计

### 2.1 即时激励模块（秒级反馈）

* **新人破冰专享券**：用户成功完成预注册时，系统立刻在其钱包中派发少量“首购满减抵扣券”（由首单利润闭环拨出，公司零财务风险），限定 48 小时或 7 天内有效，且仅限首购礼包专区核销，用于逼单。
* **即时直推奖（Referral Bonus）**：新会员支付成功的一瞬间，系统直接读取该首购订单的 PV 值，按配置比例（如 20%）秒级划入直接推荐人的现金钱包可用余额，允许提现。

### 2.2 团队业绩奖（安置线二叉树：周结算）

* **双轨对碰奖（Binary Team Bonus）**：按用户旗下各个商务中心（BC）独立的左区未对碰余额（`left_balance`）与右区未对碰余额（`right_balance`）进行小盘结算。每周结算时提取碰撞基数 $\min(\text{左}, \text{右})$ 的 10% 转化为现金发放到人。
* **精算防穿仓三大机制**：
  1. **单中心周封顶（Weekly Cap）**：单个 BC 每周最高对碰奖金不得超过 $20,000 美元，超出部分业绩本周直接烧掉并沉淀给公司。
  2. **防躺平开局门槛（Binary Qualification）**：用户想拿到当前 BC 的对碰奖，除了自身当月保持活跃外，其该 BC 旗下的左区和右区必须各自包含至少 1 名**由其本人亲自直推且当月活跃**的合伙人。否则业绩只看得到、吃不到，直至超期清零。
  3. **终极 K 值动态调节算法**：若某周市场疯狂爆发导致全网总拨出率（总奖金/总进单PV）超过 65% 安全红线，系统自动启用 K 值系数（如 $K = 0.92$），将当周全网所有人的对碰与管理奖金统一乘以该系数，从数学上彻底抹除破产可能。

### 2.3 高阶管理奖（推荐线多叉树：周期结算）

* **管理协同奖（Matching Bonus）**：根据血缘代数，拿直属下线对碰奖金的可配置百分比（如第一代 20%，第二代 10%，第三代 5%）。
* **月度动态/临时紧缩（Temporary Compression）**：每周/月结算管理奖时，系统沿着推荐线向上追溯。遇到当月未消费（不活跃）或已被终极冻结（Frozen）的节点，系统**位置保留（不损坏其历史结构）但本期利益直接将其跳过（蒸发）**，让有效领奖代数计数器不递增，直到找到更上一级合格活跃的领导人。这逼迫中间层为了不让属于自己的钱白白送给老大，必须在结算截止前按时补齐每月重消。

---

## 🛠️ 第 3 章：数据表架构与高性能拓扑设计

### 3.1 核心数据库表结构方案 DDL（MySQL 规范版）

```sql
-- 1. 会员主表（管理自然人静态属性与血缘多叉树）
CREATE TABLE db_members (
    user_id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL UNIQUE,
    user_role VARCHAR(20) DEFAULT 'CONSUMER',  -- CONSUMER(消费者), PARTNER(合伙人), FROZEN(冻结)
    rank_level INT DEFAULT 0,                 -- 职衔级别：0-普通, 1-经理, 2-钻石, 3-总裁
    is_activated TINYINT DEFAULT 0,           -- 是否完成首购激活：0-否, 1-是
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- 推荐线（血缘树路径冗余设计）
    referrer_id INT DEFAULT 0,                 -- 直接推荐人 ID
    referral_path TEXT,                        -- 推荐线完整祖先链，如 "36进制ID,36进制ID"

    INDEX idx_referrer (referrer_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 2. 商务中心子表（解耦管理多商务中心的排位与对碰账本）
CREATE TABLE db_business_centers (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,                      -- 关联的主用户 ID
    bc_number INT NOT NULL DEFAULT 1,          -- 商务中心编号：1-BC1, 2-BC2, 3-BC3

    -- 安置线拓扑关系（针对该商务中心独立排位）
    placement_id INT DEFAULT 0,                -- 物理树上挂在哪个用户的哪个BC下面
    placement_bc_number INT DEFAULT 1,         -- 挂在上级的第几个BC下
    position CHAR(1) DEFAULT NULL,             -- 挂在上级该BC的哪个区：'L' 或 'R'

    -- 高性能路径压缩（36进制文本路径）
    placement_path_b36 TEXT,                   -- 独立36进制路径串，如 "5YC1S,3A,9F"
    path_positions_binary VARBINARY(64),       -- 沿途每层相对于上级的位置（0左1右，二进制位图压缩）

    -- 独立的对碰业绩账本
    left_balance DECIMAL(12,2) DEFAULT 0.00,   -- 本BC左区【剩余未对碰】PV
    right_balance DECIMAL(12,2) DEFAULT 0.00,  -- 本BC右区【剩余未对碰】PV
    left_total DECIMAL(12,2) DEFAULT 0.00,    -- 本BC左区【历史累计】总 PV
    right_total DECIMAL(12,2) DEFAULT 0.00,   -- 本BC右区【历史累计】总 PV
    status VARCHAR(20) DEFAULT 'ACTIVE',       -- ACTIVE(正常对碰), LOCKED(未解锁)

    UNIQUE KEY uidx_user_bc (user_id, bc_number),
    INDEX idx_placement_lookup (placement_id, placement_bc_number)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 3. 消费/订单日志表（带高分辨率时间戳，精准隔离考核周期）
CREATE TABLE db_order_logs (
    order_id VARCHAR(50) PRIMARY KEY,
    user_id INT NOT NULL,                      -- 下单用户 ID
    order_amount DECIMAL(10,2) NOT NULL,       -- 实际支付金额
    order_pv DECIMAL(10,2) NOT NULL,           -- 订单业绩分值
    is_first_order TINYINT DEFAULT 1,          -- 是否是入会首购首单：1-是, 0-后期复购重消
    payment_status VARCHAR(20) DEFAULT 'PAID', -- 支付状态
    paid_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_order (user_id, paid_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 4. 钱包余额表与流水日志表（财务归集合流）
CREATE TABLE db_wallets (
    user_id INT PRIMARY KEY,
    cash_balance DECIMAL(12,2) DEFAULT 0.00,   -- 可提现现金钱包余额
    coupon_points DECIMAL(12,2) DEFAULT 0.00, -- 新人消费券余额
    frozen_balance DECIMAL(12,2) DEFAULT 0.00, -- 退货期锁定的冻结资金
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

### 3.2 周结算时两表联动的详细业务说明

系统在周结算时严格执行**“资质考核在人（User表），奖金计算在位（BC表），利润归集到人（Wallet表）”**的闭环机制：

1. **资质初审**：系统首先提取 `db_business_centers` 中有业绩流动的记录，通过 `user_id` 联查 `db_members` 及其月度统计表。若该用户当前月份的个人消费额未达标，或没满足“左一右一”的直推活跃门槛，则**剥夺其名下所有 BC 节点当周的对碰领奖资格**，业绩保留不扣，跳过计算。
2. **独立对碰**：资质合格的用户，系统遍历其在 `db_business_centers` 表下的多条记录（BC-1, BC-2 等）。它们拥有完全独立的 `left_balance` 账本，各自独立碰撞，各自独立应用单中心周封顶。计算完成后，扣减各自对应行的业绩余量。
3. **血缘上溯**：某用户的某个 BC 节点一旦结算出了对碰奖金，系统立刻以此奖金为基数，**完全跳出物理二叉树，转而调取 `db_members` 中的推荐线路径（`referral_path`）**，向上层层追溯管理协同奖。上溯过程中，结合各层上级在 User 表中的当月活跃状态进行“临时紧缩”动态过滤，最终把管理奖提成精准派发给真正合格的血缘管理层。

---

## 🔄 第 4 章：核心功能流与异步计算引擎设计

### 4.1 先预注册，首购后才放进团队树机制

系统底层禁止注册即排位。新用户仅填写手机号完成注册时，系统只在 `db_members` 中创建血缘记录，其在物理树中无任何坐标（`placement_id = NULL`）。这彻底阻止了不付费的僵尸用户占领树结构前排核心位置、切断团队上方滑落大腿线的风险。只有当其在礼包专区首购消费成功，激活 Hook 才会原子性地触发物理排位逻辑。

### 4.2 安置引擎核心算法与悲观锁死伪代码（中文规范版）

为了在高并发下单瞬间绝对防止两个线程同时抢占同一个树位，系统在寻找完最边缘空位后，采用数据库行级排他锁（`FOR UPDATE`）锁死直接目标父节点：

```python
import time

def base10_to_base36(number):
    """将标准的 10 进制正整数转换为压缩的 36 进制字符串"""
    chars = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    if number == 0:
        return "0"
    base36 = ""
    while number > 0:
        number, i = divmod(number, 36)
        base36 = chars[i] + base36
    return base36

def process_first_order_placement(new_user_id, sponsor_user_id, placement_preference='FORCE_LEFT'):
    """
    【核心原子事务】锁定目标分支父行、防重叠校验、实时拼接 36 进制路径并入网
    """
    max_retries = 3
    retry_count = 0

    while retry_count < max_retries:
        try:
            # 开启数据库事务
            db.begin_transaction()

            # 算法辅助寻找当前推荐人偏好下的最外侧边缘空坐标 (例如最左外侧末端)
            target_parent_id, target_bc_num, target_position = find_outer_edge_slot(
                sponsor_user_id,
                placement_preference
            )

            # 🔥【行级排他锁】：锁死该目标父节点行，阻塞全网其他争抢此父节点空位的并发线程
            parent_node = db.query("""
                SELECT id, placement_path_b36, path_positions_binary
                FROM db_business_centers
                WHERE user_id = %s AND bc_number = %s
                FOR UPDATE
            """, target_parent_id, target_bc_num)

            # 双重防线核验 (Double-Check)
            slot_occupied = db.query_value("""
                SELECT COUNT(*) FROM db_business_centers
                WHERE placement_id = %s AND placement_bc_number = %s AND position = %s
            """, target_parent_id, target_bc_num, target_position)

            if slot_occupied > 0:
                # 遭遇并发重叠竞争，立刻回滚事务，退避 100ms 重新寻找更深层的新边缘空位
                db.rollback()
                retry_count += 1
                time.sleep(0.1)
                continue

            # ✨【36进制路径压缩拼接】
            parent_b36 = base10_to_base36(target_parent_id)
            if parent_node['placement_path_b36']:
                new_path_b36 = f"{parent_node['placement_path_b36']},{parent_b36}"
            else:
                new_path_b36 = parent_b36

            # 方向链位图压缩写入（0左1右）
            bit_value = 0 if target_position == 'L' else 1
            existing_binary = parent_node['path_positions_binary'] or b''
            new_positions_binary = pack_direction_bit(existing_binary, bit_value)

            # 激活入网，向商务中心表写入正式新节点位置
            db.execute("""
                INSERT INTO db_business_centers (
                    user_id, bc_number, placement_id, placement_bc_number, position,
                    placement_path_b36, path_positions_binary, status
                ) VALUES (%s, 1, %s, %s, %s, %s, %s, 'ACTIVE')
            """, new_user_id, target_parent_id, target_bc_num, target_position, new_path_b36, new_positions_binary)

            # 更改主表角色状态为已激活合伙人
            db.execute("UPDATE db_members SET is_activated = 1, user_role = 'PARTNER' WHERE user_id = %s", new_user_id)

            # 正式提交，解开行锁
            db.commit()

            # 🚀【事件驱动型异步业绩燃烧】：主事务完美闭环，前台用户秒级通过。
            # 将刚刚动态生成的物理路径直接抛给 MQ 消息队列，由后台消费者执行异步上溯累加，性能复杂度降为 O(1)
            dispatch_pv_burn_message(new_path_b36, new_positions_binary, order_pv=100)
            return True

        except Exception as e:
            db.rollback()
            raise e

    raise Exception("系统高并发拥堵：排位竞争激烈，已达到重试上限。")
```

---

## 🌿 第 5 章：多商务中心（BC）横向演化机制与风控边界

### 5.1 BC-2 新节点的物理位置安置规则

当大咖的物理团队总人数达成 1,000 人考核阈值后，系统自动激活横向裂变机制，为其开辟全新的 **BC-2**。

* **位置安置规则**：系统遵循“手动控盘排线战略”。允许大咖自主将新生成的 BC-2 节点，**手动指定安插在自己 BC-1 旗下物理树最底层的任何一个弱区外侧末端**。
* **战略优势**：这完美契合了团队扶持文化。大咖为了让自己的 BC-2 对碰赚钱，后续开拓的新团队会疯狂往 BC-2 底下塞。这等于大咖亲自下场，在极深的位置为底层下线注入了一条由他亲自带队的“公排大腿滑落线”，从而极大激活底层留存率。

### 5.2 核心业绩隔离与清零风控边界

开辟全新的商务中心（BC-2）在财务拨出上必须遵守最严密的精算控盘隔离红线，否则极易引发“一单多碰”导致公司在数学上直接亏空破产：

* **绝对红线（初始业绩从0开始）**：BC-2 刚激活时，其独立的左区未对碰余额（`left_balance`）和右区未对碰余额（`right_balance`）**必须全部强制为 0 PV**。绝对不允许继承、划拨、转移其在 BC-1 积攒的历史未对碰大腿业绩。
* **死锁一单多碰漏洞原因**：若允许 BC-2 继承 BC-1 的左区历史 100 万大腿业绩。当大咖在 BC-2 的右区注入一个 1,000 PV 的新单时，在 BC-2 层级，这 1,000 PV 会和继承的左区业绩对碰，大咖提走 10%；接着，这 1,000 PV 顺着物理树一路上烧，烧到 BC-1 的右区，在 BC-1 层级，又会和 BC-1 的左区大腿业绩**再次发生碰撞**，大咖在同一个人身上又提走了 10%。这导致同一笔销售额被同一个人连续碰撞拿了两次钱，拨出率翻倍。**因此，新战场的对碰业绩必须彻底隔离，完全从零开始！**
* **考核穿通与独立直推门槛** **：大咖不需要为了 BC-2 购买多份个人重消，只要他在 **`db_members`（用户主表）里的全局自然人状态当月保持活跃，名下所有 BC 均同步获得领奖活性。 **但是** **，为了防止彻底躺平，大咖如果想拿 BC-2 的对碰奖金，** **必须在 BC-2 独立管辖的全新左区和右区里，各自重新亲自直推至少 1 名全新的活跃合伙人** **，不能挪用老 BC-1 已经直推过的人作为开局指标。**

---

🔒 第 6 章：系统防黑防作弊与风控体系（补充安全边界）

6.1 注册端防机器刷单薅羊毛

**由于系统引入了“注册即送首单满减券”的破冰让利机制，技术团队在注册接口层必须前置接入** **设备指纹（IMEI/IDFA 硬件黑名单识别）** **与 ** **IP 高频行为对抗** 。若发现相同设备、相同局域网环境在极短时间内连续注册多个新账号，系统自动拦截并拒绝发放消费券，从源头封死职业黑产养号薅光公司商城礼品库存的财务隐患。

6.2 财务端防恶意退货套现闭环

所有新会员首购触发的即时直推奖，在支付成功后会以秒级计入推荐人的钱包，但状态设为  **`PREVIEW/LOCKED`（锁仓冻结）** 。这笔钱在物理上存放在 `db_wallets` 的 `frozen_balance` 字段中。系统根据商城法定的“7天/14天无理由退货期”设立时间窗口。一旦新人在此期间发起无理由退款，公司退还其入会货款，同时系统自动在推荐人的冻结钱包中将这笔尚未解冻的直推奖 **原路拦截扣回** 。唯有安全度过退货期后，每周一的批处理定时任务才会自动将其转为 `PAID` 并移入可用现金账户，彻底死锁大批羊毛党利用退货机制恶意套取直推奖现金的商业高危红线。

* **考核穿通与独立直推门槛** **：大咖不需要为了 BC-2 购买多份个人重消，只要他在 **`db_members`（用户主表）里的全局自然人状态当月保持活跃，名下所有 BC 均同步获得领奖活性。 **但是** **，为了防止彻底躺平，大咖如果想拿 BC-2 的对碰奖金，** **必须在 BC-2 独立管辖的全新左区和右区里，各自重新亲自直推至少 1 名全新的活跃合伙人** **，不能挪用老 BC-1 已经直推过的人作为开局指标。**

---

🔒 第 6 章：系统防黑防作弊与风控体系（补充安全边界）

6.1 注册端防机器刷单薅羊毛

**由于系统引入了“注册即送首单满减券”的破冰让利机制，技术团队在注册接口层必须前置接入** **设备指纹（IMEI/IDFA 硬件黑名单识别）** **与 ** **IP 高频行为对抗** 。若发现相同设备、相同局域网环境在极短时间内连续注册多个新账号，系统自动拦截并拒绝发放消费券，从源头封死职业黑产养号薅光公司商城礼品库存的财务隐患。

6.2 财务端防恶意退货套现闭环

所有新会员首购触发的即时直推奖，在支付成功后会以秒级计入推荐人的钱包，但状态设为  **`PREVIEW/LOCKED`（锁仓冻结）** 。这笔钱在物理上存放在 `db_wallets` 的 `frozen_balance` 字段中。系统根据商城法定的“7天/14天无理由退货期”设立时间窗口。一旦新人在此期间发起无理由退款，公司退还其入会货款，同时系统自动在推荐人的冻结钱包中将这笔尚未解冻的直推奖 **原路拦截扣回** 。唯有安全度过退货期后，每周一的批处理定时任务才会自动将其转为 `PAID` 并移入可用现金账户，彻底死锁大批羊毛党利用退货机制恶意套取直推奖现金的商业高危红线。

---

这份白皮书大纲和规范正文在**业务逻辑解耦**、**高性能存储路径压缩**、**数据库行锁高并发伪代码**以及**多商务中心（BC-2）初始业绩清零的风控防线**上已经完全合闭。

为了更好地配合您接下来的工作进度，请问您需要我为您：

* 将整套数据表 DDL 进一步丰富，产出一份包含基础重消统计、职衔记录及优惠券模版的**完整系统数据库表结构设计说明书**？
* 还是帮您设计一套在前端 APP/网页端，用户在查看多商务中心时，**“左右区未对碰 PV 看板”与“流失管理奖动态倒计时警告”的视觉交互逻辑与交互台词原型设计**？


第 6 章：系统防黑防作弊与风控体系

6.1 注册端防机器刷单薅羊毛

**由于系统引入了“注册即送首单满减券”的破冰让利机制，技术团队在注册接口层必须前置接入** **设备指纹（IMEI/IDFA 硬件黑名单识别）** **与 ** **IP 高频行为对抗** 。若发现相同设备、相同局域网环境在极短时间内连续注册多个新账号，系统自动拦截并拒绝发放消费券，从源头封死职业黑产养号薅光公司商城礼品库存的财务隐患。

6.2 财务端防恶意退货套现闭环

所有新会员首购触发的即时直推奖，在支付成功后会以秒级计入推荐人的钱包，但状态设为  **`PREVIEW/LOCKED`（锁仓冻结）** 。这笔钱在物理上存放在 `db_wallets` 的 `frozen_balance` 字段中。系统根据商城法定的“7天/14天无理由退货期”设立时间窗口。一旦新人在此期间发起无理由退款，公司退还其入会货款，同时系统自动在推荐人的冻结钱包中将这笔尚未解冻的直推奖 **原路拦截扣回** 。唯有安全度过退货期后，每周一的批处理定时任务才会自动将其转为 `PAID` 并移入可用现金账户，彻底死锁大批羊毛党利用退货机制恶意套取直推奖现金的商业高危红线。

---

🌊 第 7 章：自然流量散客公池动态加权分发机制

7.1 业务背景与“孤儿节点”死锁

分销生态必须确保“人人有上线，线线可追溯”。当没有携带任何推荐人编码（Sponsor Code）或推广链接的散客自行通过官网域名进入系统注册时，如果系统允许其留空提交，在财务上会导致 **直推奖无处拨发（财务悬空）** ，在组织架构上会导致 **管理奖路径断裂（无法紧缩）** 。为了技术上的绝对闭环，同时最大化压榨自然流价值，系统切入“流量活水公池分发机制”。

7.2 合格活跃合伙人公池（Active Pool）筛选阈值

系统绝对禁止将官方引流的新人随机指派给躺平、死码或仅作为消费者的非活跃账号。能够有资格接收系统自动分发的 Partner，其对应的 `user_id` 在触发考核的这一秒，必须在底层满足以下三重刚性门槛：

1. **全局活性状态** **：**`db_members` 表中的 `user_role` 必须为 `'PARTNER'`，且全局状态为 `ACTIVE`（未被连续重消未达标冻结）。
2. **当期个人重消刚性指标** **：在 **`db_member_performance` 中，该用户 **当前月份的个人独立消费总额必须 $\ge 100$ PV** **。**
3. **双轨开局活跃指标** **：该合伙人名下的首个主商务中心（BC-1），其在业绩平衡表中的 **`total_active_direct_left` 与 `total_active_direct_right`  **必须同时 $\ge 1$** **。即左区和右区此时此刻必须各自拥有至少 1 名由其本人亲自直推且当月活跃的合伙人，证明其具备带队辅导新人的物理开局能力。**

7.3 职衔业绩加权随机抽签算法

**为了高度激发前线团队向最高阶管理层晋升的斗志，分销公池不采用绝对平均的“大锅饭轮询制”，而是采用** **“管理职衔加权轮盘赌算法”** **。**

在执行抽签时，高职衔的合伙人（例如总裁级）在算法随机数乘积中将获得更高的权重加乘，从而在统计学上拥有更高几率免费获得系统赠送的直推人脉及后续对应的团队业绩。

💻 核心分发引擎选择 SQL（MySQL 高性能版）

`sql -- 🎲 【动态分发引擎】从活跃公池中高并发筛选并加权抽取 1 名幸运推荐人 SELECT  p.user_id, m.username, m.rank_level FROM db_member_performance p JOIN db_members m ON p.user_id = m.user_id WHERE m.user_role = 'PARTNER' AND m.is_activated = 1 -- 🛡️ 门槛1：当月个人重消必须完全达标 (>= 100 PV) AND p.monthly_personal_sales >= 100.00 -- 🛡️ 门槛2：自身主中心 BC-1 的左区和右区必须各自有亲手推荐的活跃合伙人 AND p.total_active_direct_left >= 1 AND p.total_active_direct_right >= 1 -- 🛡️ 门槛3：引入分发冷却期风控，防止单人运气爆棚连续中签（24小时内未接收过分发） AND (p.last_allocated_at IS NULL OR p.last_allocated_at <= DATE_SUB(NOW(), INTERVAL 1 DAY)) -- ⚡ 终极算法核心：基于职衔级别进行动态加权随机打散 -- rank_level 越高（普通合伙人=0, 经理=1, 钻石=2, 总裁=3），随机乘积上限越高，中签几率呈级数放大 ORDER BY (RAND() * (m.rank_level + 1)) DESC LIMIT 1; `

7.4 绑定与安置落图

一旦上述算法在微秒级完成幸运合伙人（假设选定 ID: 888）的抓取：

1. **血缘线落地** **：系统瞬间将新散客的 **`db_members.referrer_id` 强行写入为 `888`。此后，该新会员在血缘多叉树路径（`referral_path`）上正式成为 ID: 888 用户的直接第一代（Children），大刘享有其后续首购的即时直推现金奖，以及未来产生的所有管理奖代数提成。
2. **物理树入网** **：当该散客在礼包专区完成首购支付后，系统调用第 4 章的排位引擎，自动读取 ID: 888 会员首个主商务中心（BC-1）的物理偏好设置，** **强制将其滑落安置在 ID: 888 用户 BC-1 旗下业绩较少的那一边弱团队的最边缘外侧末端** **。**

7.5 审计合规与流量风控

* **指派流水审计表（`db_lead_allocations`）** **：每一次触发散客无上线注册，系统必须单独向此审计日志表写入一条不可篡改的流水（记录：** *新客ID、中签合伙人ID、抽签时各自的业绩参数、中签时间戳* **），作为日后大咖团队质疑流量分配公平性时，管理层唯一公开、透明的阳光审计依据。**
* **分发冷却期更新** **：中签成功后，系统在数据库事务中必须同步更新 **`db_member_performance.last_allocated_at = NOW()`，将其强行移入 24 小时冷却观察期，全面保障大盘流量在全网干活精英中的普惠性与公平性。

第 6 章：系统防黑防作弊与风控体系

6.1 注册端防机器刷单薅羊毛

**由于系统引入了“注册即送首单满减券”的破冰让利机制，技术团队在注册接口层必须前置接入** **设备指纹（IMEI/IDFA 硬件黑名单识别）** **与 ** **IP 高频行为对抗** 。若发现相同设备、相同局域网环境在极短时间内连续注册多个新账号，系统自动拦截并拒绝发放消费券，从源头封死职业黑产养号薅光公司商城礼品库存的财务隐患。

6.2 财务端防恶意退货套现闭环

所有新会员首购触发的即时直推奖，在支付成功后会以秒级计入推荐人的钱包，但状态设为  **`PREVIEW/LOCKED`（锁仓冻结）** 。这笔钱在物理上存放在 `db_wallets` 的 `frozen_balance` 字段中。系统根据商城法定的“7天/14天无理由退货期”设立时间窗口。一旦新人在此期间发起无理由退款，公司退还其入会货款，同时系统自动在推荐人的冻结钱包中将这笔尚未解冻的直推奖 **原路拦截扣回** 。唯有安全度过退货期后，每周一的批处理定时任务才会自动将其转为 `PAID` 并移入可用现金账户，彻底死锁大批羊毛党利用退货机制恶意套取直推奖现金的商业高危红线。

---

🌊 第 7 章：自然流量散客公池动态加权分发机制

7.1 业务背景与“孤儿节点”死锁

分销生态必须确保“人人有上线，线线可追溯”。当没有携带任何推荐人编码（Sponsor Code）或推广链接的散客自行通过官网域名进入系统注册时，如果系统允许其留空提交，在财务上会导致 **直推奖无处拨发（财务悬空）** ，在组织架构上会导致 **管理奖路径断裂（无法紧缩）** 。为了技术上的绝对闭环，同时最大化压榨自然流价值，系统切入“流量活水公池分发机制”。

7.2 合格活跃合伙人公池（Active Pool）筛选阈值

系统绝对禁止将官方引流的新人随机指派给躺平、死码或仅作为消费者的非活跃账号。能够有资格接收系统自动分发的 Partner，其对应的 `user_id` 在触发考核的这一秒，必须在底层满足以下三重刚性门槛：

1. **全局活性状态** **：**`db_members` 表中的 `user_role` 必须为 `'PARTNER'`，且全局状态为 `ACTIVE`（未被连续重消未达标冻结）。
2. **当期个人重消刚性指标** **：在 **`db_member_performance` 中，该用户 **当前月份的个人独立消费总额必须 $\ge 100$ PV** **。**
3. **双轨开局活跃指标** **：该合伙人名下的首个主商务中心（BC-1），其在业绩平衡表中的 **`total_active_direct_left` 与 `total_active_direct_right`  **必须同时 $\ge 1$** **。即左区和右区此时此刻必须各自拥有至少 1 名由其本人亲自直推且当月活跃的合伙人，证明其具备带队辅导新人的物理开局能力。**

7.3 职衔业绩加权随机抽签算法

**为了高度激发前线团队向最高阶管理层晋升的斗志，分销公池不采用绝对平均的“大锅饭轮询制”，而是采用** **“管理职衔加权轮盘赌算法”** **。**

在执行抽签时，高职衔的合伙人（例如总裁级）在算法随机数乘积中将获得更高的权重加乘，从而在统计学上拥有更高几率免费获得系统赠送的直推人脉及后续对应的团队业绩。

💻 核心分发引擎选择 SQL（MySQL 高性能版）

`sql -- 🎲 【动态分发引擎】从活跃公池中高并发筛选并加权抽取 1 名幸运推荐人 SELECT  p.user_id, m.username, m.rank_level FROM db_member_performance p JOIN db_members m ON p.user_id = m.user_id WHERE m.user_role = 'PARTNER' AND m.is_activated = 1 -- 🛡️ 门槛1：当月个人重消必须完全达标 (>= 100 PV) AND p.monthly_personal_sales >= 100.00 -- 🛡️ 门槛2：自身主中心 BC-1 的左区和右区必须各自有亲手推荐的活跃合伙人 AND p.total_active_direct_left >= 1 AND p.total_active_direct_right >= 1 -- 🛡️ 门槛3：引入分发冷却期风控，防止单人运气爆棚连续中签（24小时内未接收过分发） AND (p.last_allocated_at IS NULL OR p.last_allocated_at <= DATE_SUB(NOW(), INTERVAL 1 DAY)) -- ⚡ 终极算法核心：基于职衔级别进行动态加权随机打散 -- rank_level 越高（普通合伙人=0, 经理=1, 钻石=2, 总裁=3），随机乘积上限越高，中签几率呈级数放大 ORDER BY (RAND() * (m.rank_level + 1)) DESC LIMIT 1; `

7.4 绑定与安置落图

一旦上述算法在微秒级完成幸运合伙人（假设选定 ID: 888）的抓取：

1. **血缘线落地** **：系统瞬间将新散客的 **`db_members.referrer_id` 强行写入为 `888`。此后，该新会员在血缘多叉树路径（`referral_path`）上正式成为 ID: 888 用户的直接第一代（Children），大刘享有其后续首购的即时直推现金奖，以及未来产生的所有管理奖代数提成。
2. **物理树入网** **：当该散客在礼包专区完成首购支付后，系统调用第 4 章的排位引擎，自动读取 ID: 888 会员首个主商务中心（BC-1）的物理偏好设置，** **强制将其滑落安置在 ID: 888 用户 BC-1 旗下业绩较少的那一边弱团队的最边缘外侧末端** **。**

7.5 审计合规与流量风控

* **指派流水审计表（`db_lead_allocations`）** **：每一次触发散客无上线注册，系统必须单独向此审计日志表写入一条不可篡改的流水（记录：** *新客ID、中签合伙人ID、抽签时各自的业绩参数、中签时间戳* **），作为日后大咖团队质疑流量分配公平性时，管理层唯一公开、透明的阳光审计依据。**
* **分发冷却期更新** **：中签成功后，系统在数据库事务中必须同步更新 **`db_member_performance.last_allocated_at = NOW()`，将其强行移入 24 小时冷却观察期，全面保障大盘流量在全网干活精英中的普惠性与公平性。
