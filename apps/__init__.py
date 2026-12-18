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

#TODO:
def register_database(app):
  register_tortoise(
      app,
      db_url="sqlite://data/mlm.db",
      modules={"models": ["apps.models.user"]},
      generate_schemas=True,
      add_exception_handlers=True,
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
