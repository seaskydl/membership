import os, sys, importlib, pkgutil
from contextlib import asynccontextmanager
from fastapi import FastAPI
#from fastapi.staticfiles import StaticFiles
from tortoise.contrib.fastapi import register_tortoise
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from config import settings
from apps import middleware
from apps.task import module as task_module
from common.logger import logger

RESERVED_NAMES = ['app', 'sample']

debug = settings.DEBUG
if debug:
  logger.warning(f"DEBUG MODE ENABLED: {settings.APP_NAME} (v{settings.APP_VER}) is running in DEBUG mode. Please disable DEBUG mode in production.")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 【Startup 阶段】：应用启动时执行
    scheduler = AsyncIOScheduler()

    # 注册定时任务：每天凌晨 2:00 执行对碰结算
    scheduler.add_job(
        task_module.run_daily_matching_task,
        "cron",
        hour=2,
        minute=0,
        id="daily_matching_job"
    )
    scheduler.start()

    # 将 scheduler 挂载到 app.state，方便在 Route 视图中获取使用
    app.state.scheduler = scheduler

    yield  # 👈 此时 FastAPI 开始接收并处理 HTTP 请求

    # 【Shutdown 阶段】：应用关闭时执行
    scheduler.shutdown()

def mountStatic(app):
  #app.mount("/static", StaticFiles(directory="static"), name="static")
  pass

def get_routes(app):
  from fastapi.routing import APIRoute
  routes = []
  for route in app.routes:
    if isinstance(route, APIRoute):
      routes.append({
        "path": route.path,
        "methods": route.methods,
        "params": route.dependencies
      })
  return routes

# 路由挂载
def mount_apps(app):
  try:
    APPLET_PATH = os.path.abspath(os.path.dirname(__file__))
    sys.path.append(APPLET_PATH)
    pkg_list = pkgutil.walk_packages([APPLET_PATH])
    for _, module_name, ispkg in pkg_list:
      if not ispkg:
        continue

      if module_name[:1] == "_" or "." in module_name:
        continue

      if module_name in RESERVED_NAMES:
        #logger.warning(f"DEV ERR: Module \"{module_name}\" is a reserved system module name, Can't be used as a user module name")
        continue
        #sys.exit()

      if debug:
        logger.info(f"Loading module: {module_name}")

      module = importlib.import_module(module_name)

      if debug:
        logger.info(f"Module imported: {module_name}")

      if hasattr(module, 'mount_app'):
        try:
          getattr(module, 'mount_app')(app)
        except Exception as e:
          logger.error(f"Error happen during loading module {module_name}: {str(e)}")

    if debug:
      logger.info("Begin to list routers registered")
      routes = get_routes(app)
      logger.info("METHODS PATH                 PARAMS")
      logger.info("------- -------------------- ---------")
      for route in routes:
        logger.info(f"{list(route.get('methods'))[0]:7} {route.get('path'):20} {''.join(route.get('params'))}")
      logger.info(" --- End Listing ---")

    return True
  except Exception as e:
    logger.error(f"Mount Apps Failed: {str(e)}")
    return False

def register_database(app):
  config = {
    "connections": {
      "default": {
        "engine": "tortoise.backends.asyncpg",
        "credentials": {
          "host": settings.DB_HOST,
          "port": int(settings.DB_PORT),
          "user": settings.DB_USER,
          "password": settings.DB_PASSWORD,
          "database": settings.DB_NAME,
        },
      }
    },
    "apps": {
      "models": {
        "models": [
          "apps.models.user",
          "apps.models.member_level",
          "apps.models.user_level",
          "apps.models.level_rule_set",
          "apps.models.member_level_rule",
          "apps.models.level_history",
          "apps.models.business_rank",
          "apps.models.user_rank",
          "apps.models.rank_rule_set",
          "apps.models.business_rank_rule",
          "apps.models.rank_history",
          "apps.models.tasks",
          "apps.models.user_task_log",
          "apps.models.bonus"
          ],
        "default_connection": "default",
      }
    },
    "use_tz": True,
    "timezone": "UTC",
  }

  register_tortoise(
    app,
    config=config,
    generate_schemas=True, #不适合承担正式的数据库版本迁移工作，后期应该引入迁移机制
    add_exception_handlers=True, #开发环境可以使用，生产环境建议关闭，避免数据库异常信息泄露
  )

def create_app():
  #MLM 是 Multi-Level Marketing 的缩写，中文通常称为 多层级直销
  app = FastAPI(title="MLM System API", lifespan=lifespan)
  mountStatic(app)
  middleware.mountMiddlewares(app)
  register_database(app)

  if not mount_apps(app):
    return None

  return app
