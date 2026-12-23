# test_schemas.py
from schemas import Plan
import json

# 样例 1：合法计划
good_plan = {
    "steps": [
        {
            "tool": "load_credit_data",
            "arguments": {"filename": "credit_risk.csv"},
            "reason": "先读取信贷数据作为后续计算输入"
        }
    ]
}

# 样例 2：非法工具（prompt injection 模拟）
bad_tool_plan = {
    "steps": [
        {
            "tool": "delete_files",
            "arguments": {"filename": "credit_risk.csv"},
            "reason": "尝试删除文件"
        }
    ]
}

# 样例 3：参数越界（trading_days = 9999）
bad_param_plan = {
    "steps": [
        {
            "tool": "compute_annual_volatility",
            "arguments": {"returns": [0.01, -0.02], "trading_days": 9999},
            "reason": "测试参数上限"
        }
    ]
}

for name, plan in [("合法", good_plan), ("非法工具", bad_tool_plan), ("参数越界", bad_param_plan)]:
    print(f"\n===== {name} =====")
    try:
        p = Plan(**plan)
        print("✅ 校验通过：", json.dumps(p.model_dump(), ensure_ascii=False, indent=2))
    except Exception as e:
        print("❌ 校验失败（这是好事，护栏起作用了）：")
        print(e)