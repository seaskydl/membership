from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field
from apps.models import PositionEnum
# 1. 通用登录请求
class SignInRequest(BaseModel):
    account: str = Field(..., description="手机号 / 邮箱 / 用户名")
    password: str

# 2. 普通用户注册
class ConsumerSignUpRequest(BaseModel):
    account: str
    mobile: str
    password: str
    code: str  # 验证码
    pay_password: Optional[str] = Field(None, description="别名")
    nickname: Optional[str] = Field(None, description="别名")
    avatar: Optional[str] = Field(None, description="头像")
    sponsor_code: Optional[str] = Field(None, description="直推人邀请码 / ID")

# 3. 合伙人注册 (包含网络拓扑参数)
class PartnerSignUpRequest(BaseModel):
    account: str
    mobile: str
    password: str
    code: str  # 验证码
    pay_password: Optional[str] = Field(None, description="别名")

    nickname: Optional[str] = Field(None, description="别名")
    avatar: Optional[str] = Field(None, description="头像")

    # 合伙人核心链条参数
    sponsor_code: str = Field(..., description="直推人邀请码 / ID")
    parent_id: Optional[int] = Field(None, description="放置节点父级ID(若不填则默认放在推荐人名下)")
    position: Optional[PositionEnum] = Field(None, description="放置在父节点的左区还是右区 (L/R)")
    package_id: Optional[int] = Field(None, description="预选购套套餐ID")

# 4. 合伙人升级套餐请求
class PartnerUpgradeRequest(BaseModel):
    package_id: int = Field(..., description="升级套餐ID")
    sponsor_code: Optional[str] = Field(None, description="直推人邀请码 / ID (若不填则默认使用当前推荐人)")
    parent_id: Optional[int] = Field(None, description="放置节点父级ID(若不填则默认放在推荐人名下)")
    position: Optional[PositionEnum] = Field(None, description="放置在父节点的左区还是右区 (L/R)")

# 5. 支付密码验证请求
class PayPasswordVerifyRequest(BaseModel):
    password: str = Field(..., description="支付密码")

# 6. 密码重置请求
class ResetPasswordRequest(BaseModel):
    account: str = Field(..., description="手机号 / 邮箱 / 用户名")
    destination: str = Field(..., description="手机号或邮箱")
    code: str = Field(..., description="验证码")
    password: str = Field(..., description="新密码")

# 7. 密码修改请求
class AuthType(str, Enum):
    SIGNIN = "signin"
    OLD = "old"

class ChangePasswordRequest(BaseModel):
    credential: str = Field(..., description="验证密码") #
    password: str = Field(..., description="新密码")
    auth_type: Optional[str] = Field(default=AuthType.SIGNIN, description="验证类型")

# 8. 验证码发送请求
class CaptchaRequest(BaseModel):
    type: str = Field(None, description="验证码类型 (sms / email)")
    destination: str = Field(None, description="验证码类型 (sms / email)")
    purpose: str = Field(..., description="验证码用途 (signup / reset / change / pay)")



