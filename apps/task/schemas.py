from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime

class TaskRunReq(BaseModel):
    """手动触发后台任务的请求参数"""
    task_name: str = Field(..., description="任务名称: matching_settlement, leader_pool, rank_check")
    params: Optional[Dict[str, Any]] = None

class TaskStatusResp(BaseModel):
    """任务执行状态响应"""
    task_id: str
    task_name: str
    status: str  # 'pending', 'running', 'success', 'failed'
    result: Optional[Dict[str, Any]] = None
    executed_at: datetime
