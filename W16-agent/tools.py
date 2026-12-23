# tools.py
import pandas as pd
import numpy as np


def load_credit_data(filename: str) -> pd.DataFrame:
    """读取信贷数据 CSV（本地只读）"""
    df = pd.read_csv(filename)
    return df


def compute_annual_volatility(returns: list[float], trading_days: int = 252) -> float:
    """由日收益率序列计算年化波动率"""
    arr = np.array(returns, dtype=float)
    if len(arr) < 2:
        raise ValueError("收益率序列至少需要 2 个数据点")
    daily_std = arr.std(ddof=1)  # 样本标准差，ddof=1
    return float(daily_std * np.sqrt(trading_days))


def compute_max_drawdown(prices: list[float]) -> dict:
    """由净值序列计算最大回撤"""
    arr = np.array(prices, dtype=float)
    if len(arr) < 2:
        raise ValueError("价格序列至少需要 2 个数据点")
    running_max = np.maximum.accumulate(arr)
    drawdown = arr / running_max - 1
    max_dd = float(drawdown.min())
    max_dd_idx = int(drawdown.argmin())
    peak_idx = int(running_max[:max_dd_idx + 1].argmax())
    return {
        "max_drawdown": max_dd,
        "peak_date_idx": peak_idx,
        "trough_date_idx": max_dd_idx,
    }


# 白名单注册表：工具名 -> 函数
TOOL_REGISTRY = {
    "load_credit_data": load_credit_data,
    "compute_annual_volatility": compute_annual_volatility,
    "compute_max_drawdown": compute_max_drawdown,
}