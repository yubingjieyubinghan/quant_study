# schemas.py
from pydantic import BaseModel, Field, field_validator
from typing import Literal, Union


# ---------- 第一层：每个工具的参数模型 ----------

class LoadDataArgs(BaseModel):
    """工具 load_credit_data 的参数"""
    filename: str = Field(..., description="要读取的 CSV 文件名")


class VolatilityArgs(BaseModel):
    """工具 compute_annual_volatility 的参数"""
    returns: list[float] = Field(default=[], description="日收益率序列（小数形式）")
    trading_days: int = Field(default=252, ge=1, le=400, description="年化交易日数")
    use_previous_result: bool = Field(default=False, description="是否使用上一步结果注入")


class DrawdownArgs(BaseModel):
    """工具 compute_max_drawdown 的参数"""
    prices: list[float] = Field(default=[], description="净值/价格序列")
    use_previous_result: bool = Field(default=False, description="是否使用上一步结果注入")


# ---------- 第二层：Action —— 模型每次行动的"请假条" ----------

class Action(BaseModel):
    tool: Literal["load_credit_data", "compute_annual_volatility", "compute_max_drawdown"]
    arguments: Union[LoadDataArgs, VolatilityArgs, DrawdownArgs]
    reason: str = Field(..., min_length=5, description="为什么调用这个工具")

    @field_validator("tool")
    @classmethod
    def tool_must_be_whitelisted(cls, v):
        allowed = {"load_credit_data", "compute_annual_volatility", "compute_max_drawdown"}
        if v not in allowed:
            raise ValueError(f"工具 {v} 不在白名单 {allowed} 中")
        return v


# ---------- 第三层：Plan —— 完整行动计划 ----------

class Plan(BaseModel):
    steps: list[Action] = Field(..., min_length=1, max_length=5, description="行动步骤列表")