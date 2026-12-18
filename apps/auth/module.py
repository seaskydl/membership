from fastapi import Depends, HTTPException, BackgroundTasks
from tortoise.transactions import in_transaction
from core.security import TokenPayload
from apps.models import User, MemberRole
from core.security.utils import create_access_token, get_password_hash, verify_password, generate_captcha_code, send_sms, send_email, cache_captcha, verify_captcha
from core.security import get_blacklist
from core.hashidsvc import id_service
from apps.task.module import notify_sponsor_new_referral
from config import settings

from .schemas import ConsumerSignUpRequest, PartnerSignUpRequest, SignInRequest, ResetPasswordRequest, ChangePasswordRequest, PayPasswordVerifyRequest, CaptchaRequest, AuthType, PositionEnum

#TODO:
async def find_available_parent_node(sponsor_id):
    parent_id = 1
    position = PositionEnum.LEFT
    return parent_id, position

#TODO: consider with partner_signup
async def consumer_signup(req: ConsumerSignUpRequest):
    try:
        """普通消费者注册入口"""
        if not await verify_captcha(req.mobile, req.code):
            raise HTTPException(status_code=400, detail="验证码错误")

        async with in_transaction():
            if await User.filter(username=req.account).exists():
                raise HTTPException(status_code=400, detail="该帐号已被注册")

            elif await User.filter(mobile=req.mobile).exists():
                raise HTTPException(status_code=400, detail="该手机号号已被注册")

            sponsor_id = None
            parent_id = None
            position = None  # 'L' (Left) 或 'R' (Right)

            # 1. 解码直接拿到 sponsor_id
            if req.sponsor_code:
                sponsor_id = id_service.decode(req.sponsor_code)

            # 2. 如果存在推荐人，通过 2叉树算法计算实际挂载的 parent_id 和位置
            if sponsor_id:
                sponsor_node = await User.get_or_none(sponsor_id)
                if sponsor_node:
                    # 内部调用 2叉树寻找可用空位的算法
                    parent_id, position = await find_available_parent_node(sponsor_id)
                else:
                    #TODO: 如果 sponsor_id 无效，是否允许注册？这里暂时抛出异常
                    sponsor_id = None  # 无效推荐人

            new_user = User(
                username=req.account,
                password_hash=get_password_hash(req.password),
                pay_password_hash=None if req.pay_password is None else get_password_hash(req.pay_password),
                mobile=req.mobile,
                role=MemberRole.CONSUMER,
                nickname=req.nickname,
                avatar=req.avatar,
                sponsor_id=sponsor_id, # 逻辑推荐人 (解码直接给)
                parent_id=parent_id,   # 物理父节点 (算法计算得出)
                position=position      # 挂在 parent 的左侧还是右侧
            )

            await new_user.save()

            access_token = create_access_token(
                data={
                    "sub": str(new_user.id),
                    "role": new_user.role.value,
                    "rank_level": new_user.rank_level,
                    "permissions": [] #TODO:
                }
            )

            return {
                "code": 200,
                "msg": "OK",
                "access_token": access_token,
                "token_type": "bearer",
                "user_id": new_user.id,
                "role": new_user.role
            }
    except Exception as e:
        return {
            "code": 400,
            "msg": str(e)
        }

async def partner_signup(req: PartnerSignUpRequest, background_tasks: BackgroundTasks):
    """合伙人注册入口"""
    try:
        if req.sponsor_code is None:
            raise HTTPException(status_code=404, detail="推荐人邀请码不能为空")

        if not await verify_captcha(req.mobile, req.code):
            raise HTTPException(status_code=400, detail="验证码错误")

        async with in_transaction():
            # 1. 基础校验：检查手机号/账号是否已存在
            if await User.filter(username=req.account).exists():
                raise HTTPException(status_code=400, detail="该帐号已被注册")

            elif await User.filter(mobile=req.mobile).exists():
                raise HTTPException(status_code=400, detail="该手机号号已被注册")

            # 2. 校验推荐人 (Sponsor) 是否有效
            sponsor = await User.get_or_none(invite_code=req.sponsor_code)
            if not sponsor:
                raise HTTPException(status_code=404, detail="推荐人邀请码无效")

            # 3. 确定放置位置 (Parent & Position)
            parent_id = req.parent_id or sponsor.id

            # 4. 创建账号 & 计算路径字符串 (Path Enumeration)
            # tree_path 记录直系关系链，如 "1/5/12/"
            new_partner = User(
                username=req.account,
                password_hash=get_password_hash(req.password),
                pay_password_hash=None if req.pay_password is None else get_password_hash(req.pay_password),
                mobile=req.mobile,
                role=MemberRole.BASIC,  # 初始赋予基础合伙人身份（或等待支付后激活）
                nickname=req.nickname,
                avatar=req.avatar,
                sponsor=sponsor,
                parent_id=parent_id,
                position=req.position,
                tree_path=f"{sponsor.tree_path}{sponsor.id}/"
            )
            await new_partner.save()

            # 5. 生成 JWT Token
            access_token = create_access_token(
                data={
                    "sub": str(new_partner.id),
                    "role": new_partner.role.value,
                    "rank_level": new_partner.rank_level,
                    "permissions": [] #TODO:
                }
            )

            # 6. (选填) 触发异步任务：如通知推荐人、预创建资产钱包等
            background_tasks.add_task(notify_sponsor_new_referral, sponsor.id, new_partner.id)

        return {
            "code": 200,
            "msg": "OK",
            "access_token": access_token,
            "token_type": "bearer",
            "user_id": new_partner.id,
            "role": new_partner.role
            }
    except Exception as e:
        return {
            "code": 400,
            "msg": str(e)
        }

async def signin(req: SignInRequest):
    """通用登录：根据账号密码登录，并在 Token 中返回其当前身份与领袖级别"""
    try:
        user = await User.get_or_none(username=req.account)
        if not user or not verify_password(req.password, user.password_hash):
            raise HTTPException(status_code=400, detail="账号或密码错误")

        if not user.is_active:
            raise HTTPException(status_code=403, detail="账号已被冻结")

        # 在 JWT Payload 中塞入角色的关键信息，供其他模块做无鉴权查询
        access_token = create_access_token(
            data={
                "sub": str(user.id),
                "role": user.role.value,       # 0:消费者, 1:基础, 2:高级, 3:领袖
                "rank_level": user.rank_level, # 管理职级 (0~7)
                "permissions": [] #TODO:
            }
        )

        return {
            "code": 200,
            "msg": "OK",
            "access_token": access_token,
            "token_type": "bearer",
            "role": user.role,
            "rank_level": user.rank_level
        }
    except Exception as e:
        return {
            "code": 400,
            "msg": str(e)
        }

async def refresh_token(payload: TokenPayload):
    """刷新 Access Token"""

    payload_data = payload.model_dump()  # 如果是 pydantic v2，v1 使用 .dict()

    # 生成新的 Access Token
    new_token = create_access_token(data=payload_data)

    return {
        "code": 200,
        "msg": "OK",
        "access_token": new_token,
        "token_type": "bearer"
    }

async def signout(payload: TokenPayload):
    """安全退出：将当前 Access Token 加入黑名单"""
    if not payload:
        raise HTTPException(status_code=401, detail="缺少用户信息")

    # 1. 将 Token 加入黑名单 (可使用 Redis 或数据库存储)
    await get_blacklist().add(payload.jti, payload.exp)

    return {"message": "已安全退出"}

#TODO: consider useing a notification service to send the captcha code asynchronously
async def send_captcha(req: CaptchaRequest):
    """发送手机/邮箱验证码"""
    # 1. 生成验证码
    captcha_code = generate_captcha_code()

    # 2. 发送验证码 (可使用第三方服务)
    if req.type == "sms":
        await send_sms(req.destination, captcha_code)
    elif req.type == "email":
        await send_email(req.destination, captcha_code)
    else:
        raise HTTPException(status_code=400, detail="不支持的验证码类型")

    # 3. 将验证码存储到缓存中 (如 Redis)，设置过期时间
    await cache_captcha(req.destination, captcha_code)

    return {"message": "验证码已发送"}

async def reset_password(req: ResetPasswordRequest):
    try:
        """找回/重置密码"""
        # 1. 验证验证码
        if not await verify_captcha(req.destination, req.code):
            raise HTTPException(status_code=400, detail="验证码错误或已过期")

        # 2. 查找用户
        user = await User.get_or_none(username=req.account)
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")

        if req.destination not in (user.mobile, user.email):
            raise HTTPException(status_code=404, detail="用户名/手机/邮箱错误")

        # 3. 更新密码
        user.password_hash = get_password_hash(req.password)
        await user.save()

        return {"message": "密码已重置成功"}
    except Exception as e:
        print(e)
        return {"message": "密码已重置失败"}

async def change_password(req: ChangePasswordRequest, user):
    """修改登录密码"""
    # 1. 验证旧密码
    if not verify_password(req.credential, user.password_hash):
        raise HTTPException(status_code=400, detail="旧密码错误")

    # 2. 更新为新密码
    user.password_hash = get_password_hash(req.password)
    await user.save()

    return {"message": "密码已修改成功"}

async def verify_pay_password(req: PayPasswordVerifyRequest, user: User):
    """提现/扣费前的支付密码二次校验"""
    if not user.pay_password_hash:
        raise HTTPException(status_code=400, detail="未设置支付密码")

    if not verify_password(req.password, user.pay_password_hash):
        raise HTTPException(status_code=400, detail="支付密码错误")

    return {"message": "支付密码验证通过"}

async def change_pay_password(req: ChangePasswordRequest, user):
    """修改登录密码"""
    # 1. 验证登录密码
    if req.auth_type == AuthType.SIGNIN:
        if not verify_password(req.credential, user.password_hash):
            raise HTTPException(status_code=400, detail="登录密码错误")
    elif req.auth_type == AuthType.OLD:
        if not verify_password(req.credential, user.pay_password_hash):
            raise HTTPException(status_code=400, detail="支付密码错误")
    else:
        raise HTTPException(status_code=400, detail="不支持的的验证类型")

    if req.credential == req.password:
        raise HTTPException(status_code=400, detail="支付密码不能与验证密码相同")

    # 2. 更新为新密码
    user.pay_password_hash = get_password_hash(req.password)
    await user.save()

    return {"message": "支付密码已修改成功"}
