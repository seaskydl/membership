from fastapi import HTTPException
from nanoid import generate
from apps.models import User, MemberRole
from core.cache import cache_manager

def decode_jwt_token(token: str) -> dict:
    """解析 JWT Token，返回 payload 数据"""
    from jose import jwt, JWTError
    from config import settings

    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except JWTError:
        return None

def create_access_token(data: dict, expires_delta: int = None) -> str:
    """创建 JWT Token"""
    from jose import jwt
    from datetime import datetime, timedelta, timezone
    from config import settings

    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + timedelta(seconds=expires_delta)
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({
        "jti": generate(),  # JWT 唯一标识符
        "exp": expire,  # 过期时间
        "iat": datetime.now(timezone.utc),  # 签发时间
        })
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt

def get_password_hash(password: str) -> str:
    """生成密码哈希"""
    from pwdlib import PasswordHash
    password_hash = PasswordHash.recommended()
    return password_hash.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码是否匹配"""
    from pwdlib import PasswordHash
    password_hash = PasswordHash.recommended()
    return password_hash.verify(plain_password, hashed_password)

def generate_invite_code(user_id: int) -> str:
    """生成全局唯一的推荐码/邀请码"""
    import base64
    import hashlib

    # 使用 user_id 生成一个短码，确保唯一性
    hash_object = hashlib.sha256(str(user_id).encode())
    short_hash = base64.urlsafe_b64encode(hash_object.digest()[:6]).decode('utf-8')
    return short_hash

def generate_tree_path(parent_path: str, position: str) -> str:
    """生成双轨对碰树的路径"""
    if position not in ['L', 'R']:
        raise ValueError("Position must be 'L' or 'R'")
    return f"{parent_path}{position}/"

async def atomic_update_user_cv(user_id: int, left_cv_delta: int = 0, right_cv_delta: int = 0):
    """原子更新用户的 left_cv 和 right_cv"""
    from apps.models.user import User
    from tortoise.transactions import in_transaction

    async with in_transaction() as connection:
        user = await User.filter(id=user_id).using_db(connection).first()
        if not user:
            raise ValueError("User not found")
        user.left_cv += left_cv_delta
        user.right_cv += right_cv_delta
        await user.save(using_db=connection)

async def get_user_from_token(token: str) -> User:
    """从 JWT Token 中获取用户对象"""
    from apps.models.user import User
    payload = decode_jwt_token(token)
    if not payload or "sub" not in payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    user_id = int(payload["sub"])
    user = await User.get_or_none(id=user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

def check_user_role(user: User, required_role: MemberRole):
    """检查用户角色是否满足要求"""
    if user.role < required_role:
        raise HTTPException(status_code=403, detail="Insufficient permissions")

def check_user_permission(user: User, required_permission: str):
    """检查用户是否拥有指定权限"""
    if required_permission not in user.permissions:
        raise HTTPException(status_code=403, detail="Missing required permission")

def generate_captcha_code(length: int = 6) -> str:
    """生成随机验证码"""
    import random
    import string
    return ''.join(random.choices(string.ascii_uppercase+string.digits, k=length))

async def send_sms(mobile: str, code: str):
    """发送短信验证码"""
    # 这里可以集成第三方短信服务
    print(f"Sending SMS to {mobile}: Your verification code is {code}")

async def send_email(email: str, code: str):
    """发送邮箱验证码"""
    # 这里可以集成第三方邮件服务
    print(f"Sending Email to {email}: Your verification code is {code}")

async def cache_captcha(mobile_or_email: str, code: str, expires_in: int = 300):
    """缓存验证码，通常使用 Redis 或内存缓存"""
    # 这里可以集成 Redis 或其他缓存服务
    #print(f"Caching captcha for {mobile_or_email}: {code} (expires in {expires_in}s)")
    await cache_manager.get_or_set(mobile_or_email, query_fn=lambda: code, ttl=expires_in)

async def verify_captcha(mobile_or_email: str, code: str) -> bool:
    """验证验证码是否正确"""
    # 这里可以集成 Redis 或其他缓存服务来验证
    #print(f"Verifying captcha for {mobile_or_email}: {code}")

    await cache_manager.list()

    code_q = await cache_manager.get_or_set(mobile_or_email, query_fn=lambda: "")
    return code.lower() == code_q.lower() # 假设总是验证成功，实际应查询缓存
