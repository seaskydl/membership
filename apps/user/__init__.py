# 创建路由对象
from fastapi import APIRouter
router_user = APIRouter()
router_partner = APIRouter()
router_leader = APIRouter()
from . import views

# 路由挂载
def mount_app(app):
  global router
  app.include_router(router_user, prefix='/user', tags=['User', '通用模块'])
  app.include_router(router_partner, prefix='/partner', tags=['Partner', '通用模块'])
  app.include_router(router_leader, prefix='/leader', tags=['Leader', '通用模块'])

'''
2. User (用户与网络拓扑模块)

核心职责：管理用户基本信息、直推关系树（Sponsor Tree）与双轨放置树（Placement Tree）。

与会员结合点：

保存用户的“当前套餐级别”与“管理职级”。

维护 tree_path 路径节点，为 Point 和 Reward 模块提供快速向上查找“上级链条”的数据支持。
'''