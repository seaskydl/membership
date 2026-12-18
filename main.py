'''
from contextlib import asynccontextmanager
from fastapi import FastAPI
from tortoise.contrib.fastapi import register_tortoise
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apps.task import module as task_module

# 1. 定义 lifespan 生命周期上下文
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

#MLM 是 Multi-Level Marketing 的缩写，中文通常称为 多层级直销
app = FastAPI(title="MLM System API", lifespan=lifespan)

register_tortoise(
    app,
    db_url="sqlite://membership.db",
    modules={"models": ["models.user", "models.member_level", "models.user_level",
                        "models.points_account", "models.points_log",
                        "models.tasks", "models.user_task_log",
                        "models.referral_log", "models.rewards_catalog",
                        "models.redeem_log"]},
    generate_schemas=True,
    add_exception_handlers=True,
)

@app.get("/")
def root():
    return {"message": "Membership API running"}

'''

import uvicorn
from apps import create_app
from config import settings

def welcome():
  print(f"\r\n{'='*60}")
  print(f"  Welcome to {settings.APP_NAME} (v{settings.APP_VER})")
  print(f"      Copyright © 2023 by {settings.APP_AUTH}")
  print(f"          All Rights Reserved")
  print(f"{'='*60}\r\n")

app = create_app()

def main():
  if app is None:
    return

  welcome()

  uvicorn.run(app="main:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG, workers=settings.WORKERS)

if __name__ == '__main__':
  main()