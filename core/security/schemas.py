from typing import List
from pydantic import BaseModel

# Token 载荷 Pydantic 模型
class TokenPayload(BaseModel):
    sub: int
    role: int          # MemberRole (0: 消费者, 1: 基础, 2: 高级, 3: 领袖)
    rank_level: int    # 领袖职级 (1星~7钻)
    permissions: List[str]  # 细粒度 RBAC 权限
    jti: str
    exp: int
    iat: int