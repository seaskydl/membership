from typing import Annotated
from fastapi import Request, BackgroundTasks, Depends
from core.security import TokenPayload, get_current_user_context, get_current_user
from . import router, module
from .schemas import SignInRequest, ConsumerSignUpRequest, PartnerSignUpRequest, ChangePasswordRequest, ResetPasswordRequest, PayPasswordVerifyRequest, CaptchaRequest

# --- 1. 注册与登录 ---
@router.post("/signin", tags=['signin']) #  #统一登录（普通用户、合伙人均通过此接口登录）
async def signin(req: SignInRequest):
  return await module.signin(req)

@router.post("/signup/consumer", tags=['singup_customer'])   # 普通用户注册
async def sign_up_customer(req: ConsumerSignUpRequest): # type: ignore
  return await module.consumer_signup(req)

@router.post("/signup/partner", tags=['singup_partner']) #  # 合伙人注册 (含 Sponsor & Placement)
async def sign_up_partner(req: PartnerSignUpRequest, background_tasks: BackgroundTasks): # type: ignore
  return await module.partner_signup(req, background_tasks)

# --- 2. Token 生命周期 ---
@router.post("/refresh-token")  # 刷新 Access Token
async def refresh_token(payload: TokenPayload = Depends(get_current_user_context)):
    return await module.refresh_token(payload)

@router.post("/signout")  # 安全退出 (Token 加入黑名单)
async def signout(payload: TokenPayload = Depends(get_current_user_context)):
    return await module.signout(payload)

# --- 3. 密码与安全 ---
@router.post("/captcha/send")  # 发送手机/邮箱验证码
async def send_captcha(req: CaptchaRequest):
    return await module.send_captcha(req)

@router.post("/password/reset")  # 找回/重置密码
async def reset_password(req: ResetPasswordRequest):
    return await module.reset_password(req)

@router.post("/password/change")  # 修改登录密码
async def change_password(req: ChangePasswordRequest, user=Depends(get_current_user)):
    return await module.change_password(req, user)

# --- 4.支付密码
@router.post("/pay-pass/verify")  # 提现/扣费前的支付密码二次校验
async def verify_pay_password(req: PayPasswordVerifyRequest, user=Depends(get_current_user)):
    return await module.verify_pay_password(req, user)

@router.post("/pay-pass/change") #修改支付密码
async def change_pay_password(req: ChangePasswordRequest, user=Depends(get_current_user)):
    return await module.change_pay_password(req, user)
