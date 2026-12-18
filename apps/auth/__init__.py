# 创建路由对象
from fastapi import APIRouter
router = APIRouter()
from . import views

# 路由挂载
def mount_app(app):
  global router
  app.include_router(router, prefix='/auth', tags=['Auth', '通用模块'])

'''
1. Auth (认证与鉴权模块)

核心职责：处理 Login/Register，JWT 颁发与验签，基于中间件的 API 路由鉴权。

与会员结合点：

角色/权限绑定：将 MemberRole（消费者/合伙人）或 RankLevel（星级/钻石领袖）作为自定义 Claims 写入 JWT 中。

动态中间件判定：例如针对 API /api/v1/leader/dashboard，Auth 中间件不仅校验 Token 是否有效，还校验 claims.rank_level >= 1（必须是一星领袖以上才能访问）。
'''