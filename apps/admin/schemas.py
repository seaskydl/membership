from pydantic import BaseModel, Field
#from typing import Optional, List
from decimal import Decimal

class SettlementSummaryResp(BaseModel):
    """结算汇总结果"""
    total_users_processed: int
    total_bonus_distributed: Decimal
    details: dict