from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
#from config import settings
from apps.models import User, MemberRole, MemberStatus # 导入统一的 User 模型与 Role 枚举
from .schemas import TokenPayload
from .blacklist import BaseTokenBlacklist, LocalMemoryBlacklist, RedisBlacklist
from .utils import decode_jwt_token

# 1. 定义 OAuth2 方案，tokenUrl 指向登录接口的路径
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/signin")

# 单例实例化本地黑名单（服务启动期间存在内存中）
local_blacklist_instance = LocalMemoryBlacklist()

# 获取黑名单实例的依赖函数
def get_blacklist() -> BaseTokenBlacklist:
    # 当前阶段：使用本地内存
    return local_blacklist_instance

    # 切换到 Redis 阶段只需要改为：
    # return RedisBlacklist(redis_client=redis)

async def get_current_user_context(token: str = Depends(oauth2_scheme)) -> TokenPayload:
    """Auth 模块核心：解析 Token，获取当前上下文"""
    payload_data = decode_jwt_token(token) # 解析 JWT
    if not payload_data:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效的 Token")

    # 可选：检查 Token 是否在黑名单中
    if await get_blacklist().exists(payload_data.get("jti")):
      raise HTTPException(status_code=401, detail="用户已退出登录")

    return TokenPayload(**payload_data)


def require_auth(min_role: int = 0, required_permission: str = None):
    """Auth 模块提供的通用门禁校验工厂"""
    async def dependency(ctx: TokenPayload = Depends(get_current_user_context)):
        # 1. 校验会员等级
        if ctx.role < min_role:
            raise HTTPException(status_code=403, detail="会员等级不足，无法使用此功能")
        # 2. 校验 RBAC 权限
        if required_permission and required_permission not in ctx.permissions:
            raise HTTPException(status_code=403, detail="缺少必要的系统权限")
        return ctx
    return dependency

async def get_current_user(ctx: TokenPayload = Depends(get_current_user_context)) -> User:
    """
    核心依赖项：从 Header 中提取 JWT Token，解密并从数据库获取当前用户实例
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="凭证无效或已过期，请重新登录",
        headers={"WWW-Authenticate": "Bearer"},
    )

    # 1. 从数据库查出对应的 User 实例 (结合 Tortoise-ORM)
    user = await User.get_or_none(id=ctx.sub)

    if user is None:
        raise credentials_exception

    # 3. 检查账号状态 (如是否被冻结/退网)
    if not MemberStatus.is_active(user.status): # 为 Active 状态
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="该账号已被冻结或禁用"
        )

    return user

async def require_member_level(min_role: int, min_rank: int = 0):
    """会员等级校验器"""
    async def dependency(user: User = Depends(get_current_user)):
        if user.role < min_role or user.rank_level < min_rank:
            raise HTTPException(status_code=403, detail="会员等级不足，无法访问该权益")
        return user
    return dependency

async def require_permission(required_permission: str):
    """权限校验器"""
    async def dependency(ctx: TokenPayload = Depends(get_current_user_context)):
        if required_permission not in ctx.permissions:
            raise HTTPException(status_code=403, detail="缺少必要的系统权限")
        return ctx
    return dependency

async def require_role_or_permission(min_role: int, required_permission: str):
    """组合校验器：满足会员等级或拥有指定权限即可访问"""
    async def dependency(ctx: TokenPayload = Depends(get_current_user_context)):
        if ctx.role < min_role and required_permission not in ctx.permissions:
            raise HTTPException(status_code=403, detail="会员等级不足，且缺少必要的系统权限")
        return ctx
    return dependency

async def require_role_and_permission(min_role: int, required_permission: str):
    """组合校验器：必须满足会员等级且拥有指定权限才能访问"""
    async def dependency(ctx: TokenPayload = Depends(get_current_user_context)):
        if ctx.role < min_role or required_permission not in ctx.permissions:
            raise HTTPException(status_code=403, detail="会员等级不足或缺少必要的系统权限")
        return ctx
    return dependency

#只允许“合伙人级别”访问的依赖项
async def get_current_partner(current_user: User = Depends(get_current_user)) -> User:
    """仅限基础/高级/领袖合伙人访问"""
    if current_user.role < MemberRole.BASIC:  # role < 1 说明是普通消费者
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="当前功能仅限合伙人使用"
        )
    return current_user

#可配置的动态身份校验工厂函数
def require_min_role(min_role: MemberRole):
    """通用工厂函数：指定最低允许访问的合伙人级别"""
    async def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role < min_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"您的会员等级不足，需要级别: {min_role.name}"
            )
        return current_user
    return role_checker

