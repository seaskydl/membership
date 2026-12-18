# 创建路由对象
from fastapi import APIRouter
router = APIRouter()
from . import views

# 路由挂载
def mount_app(app):
  global router
  app.include_router(router, prefix='/admin', tags=['Admin', '通用模块'])

