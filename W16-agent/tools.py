# tools.py
import pandas as pd
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score


def run_credit_model(filename: str) -> dict:
    """
    Capstone 核心函数：W15 无泄漏逻辑回归 Pipeline + 5折交叉验证
    对应 marimo Cell 2+3+4 的完整流程
    """
    # Cell 1: 读数据
    df_raw = pd.read_csv(filename)
    X = df_raw.drop(columns=['customer_id', 'default'])
    y = df_raw['default']
    
    # Cell 2: 分层切分
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    # Cell 3: Pipeline（与 W15 完全一致）
    num_cols = X_train.select_dtypes('number').columns.tolist()
    cat_cols = X_train.select_dtypes(include=['object', 'str']).columns.tolist()
    
    preprocess = ColumnTransformer([
        ('num', Pipeline([
            ('impute', SimpleImputer(strategy='median')),
            ('scale', StandardScaler()),
        ]), num_cols),
        ('cat', Pipeline([
            ('impute', SimpleImputer(strategy='most_frequent')),
            ('encode', OneHotEncoder(handle_unknown='ignore')),
        ]), cat_cols),
    ])
    
    model = Pipeline([
        ('prep', preprocess),
        ('clf', LogisticRegression(max_iter=1000, random_state=42)),
    ])
    
    # Cell 4: 5折交叉验证（在训练集上）
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_roc = cross_val_score(model, X_train, y_train, cv=cv, scoring='roc_auc')
    cv_pr = cross_val_score(model, X_train, y_train, cv=cv, scoring='average_precision')
    
    return {
        "cv_roc_mean": float(cv_roc.mean()),
        "cv_roc_std": float(cv_roc.std()),
        "cv_pr_mean": float(cv_pr.mean()),
        "cv_pr_std": float(cv_pr.std()),
        "n_train": len(X_train),
        "n_test": len(X_test),
    }


def compute_annual_volatility(returns: list[float], trading_days: int = 252) -> float:
    """由日收益率序列计算年化波动率"""
    arr = np.array(returns, dtype=float)
    if len(arr) < 2:
        raise ValueError("收益率序列至少需要 2 个数据点")
    daily_std = arr.std(ddof=1)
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


# 白名单注册表：更新为 Capstone 工具
TOOL_REGISTRY = {
    "run_credit_model": run_credit_model,
    "compute_annual_volatility": compute_annual_volatility,
    "compute_max_drawdown": compute_max_drawdown,
}