from .Base36Codec import Base36Codec
from .DirectionCodec import DirectionCodec

__all__ = ["Base36Codec", "DirectionCodec"]

'''
from utils.codec import Base36Codec

# 1. 假设从数据库加锁查到的父节点历史路径是 "A,U"
parent_path_b36 = "A,U"
parent_db_id = 120      # 父节点的 10 进制主键 ID

# 2. 将父节点 ID 瞬间转换为 36 进制 ➔ "3C"
parent_hex36 = Base36Codec.encode(parent_db_id)

# 3. 顺水推舟拼接出新人的绝对路径 ➔ "A,U,3C"
new_node_path_b36 = f"{parent_path_b36},{parent_hex36}"

# 4. 直接把 "A,U,3C" 写入新人的 placement_path_b36 字段中



'''