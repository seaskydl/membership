from . import router, module
from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException
from decimal import Decimal
from apps.models import User, MemberRole
from core.security import require_min_role
from apps.task.schemas import TaskRunReq, TaskStatusResp

# ==========================================
# 管理员 / 运维手动触发任务接口
# ==========================================

@router.post("/run-matching")
async def trigger_matching_task(
    background_tasks: BackgroundTasks,
    admin: User = Depends(require_min_role(MemberRole.LEADER))
):
    """
    手动触发全网对碰结算（放入 FastAPI BackgroundTasks 异步执行，不阻塞 HTTP 响应）
    """
    background_tasks.add_task(module.run_daily_matching_task)
    return {"status": "queued", "message": "对碰结算任务已放入后台队列异步执行"}


@router.post("/run-monthly-check")
async def trigger_monthly_check(
    background_tasks: BackgroundTasks,
    admin: User = Depends(require_min_role(MemberRole.LEADER))
):
    """
    手动触发月度领袖保级资格考核
    """
    background_tasks.add_task(module.run_monthly_leader_qualify_check)
    return {"status": "queued", "message": "领袖考核任务已放入后台队列异步执行"}


@router.post("/run-leader-pool")
async def trigger_leader_pool(
    pool_amount: Decimal,
    background_tasks: BackgroundTasks,
    admin: User = Depends(require_min_role(MemberRole.LEADER))
):
    """
    手动触发全球分红池发放
    """
    background_tasks.add_task(module.run_global_pool_settlement_task, pool_amount)
    return {"status": "queued", "message": f"分红池发放任务（{pool_amount} 美元）已放入后台队列"}

'''
fake_tasks = [
    {"id": 1, "name": "每日签到", "points": 10},
    {"id": 2, "name": "分享给好友", "points": 20},
]

@router.get("/")
def list_tasks():
    return fake_tasks

@router.post("/{task_id}/complete")
def complete_task(task_id: int, user=Depends(get_current_user)):
    task = next((t for t in fake_tasks if t["id"] == task_id), None)
    if not task:
        return {"error": "Task not found"}

    user.points += task["points"]
    user.growth_value += 5

    return {
        "task": task["name"],
        "points_rewarded": task["points"],
        "new_points": user.points,
        "new_growth": user.growth_value
    }

'''