# executor.py
import json
import traceback
from datetime import datetime
from schemas import Plan
from tools import TOOL_REGISTRY
from validate_plan import validate_plan_file


MAX_STEPS = 5


def summarize(obj, max_len=80):
    s = str(obj)
    return s[:max_len] + "..." if len(s) > max_len else s


def execute_plan(plan_path, audit_path="audit.jsonl"):
    result = validate_plan_file(plan_path)
    if not result["valid"]:
        print(f"❌ {plan_path} 校验失败，拒绝执行：")
        for err in result["errors"]:
            print(f"   - {err}")
        return

    plan = result["plan"]
    print(f"✅ {plan_path} 校验通过，开始执行 {len(plan.steps)} 步...\n")

    if len(plan.steps) > MAX_STEPS:
        print(f"❌ 步数 {len(plan.steps)} 超过运行时上限 {MAX_STEPS}，拒绝执行")
        return

    context = {}

    with open(audit_path, "a", encoding="utf-8") as audit:
        for i, step in enumerate(plan.steps):
            record = {
                "timestamp": datetime.now().isoformat(),
                "step_idx": i,
                "tool": step.tool,
                "reason": step.reason,
                "arguments_summary": summarize(step.arguments.model_dump()),
                "status": "success",
                "result_summary": "",
                "error": None,
            }

            try:
                args = step.arguments.model_dump()

                if args.pop("use_previous_result", False):
                    if step.tool == "compute_annual_volatility":
                        args = {
                            "returns": context.get("last_returns", []),
                            "trading_days": args.get("trading_days", 252),
                        }
                    elif step.tool == "compute_max_drawdown":
                        args = {
                            "prices": context.get("last_prices", []),
                        }

                func = TOOL_REGISTRY[step.tool]
                raw_result = func(**args)

                if step.tool == "load_credit_data":
                    df = raw_result
                    price_col = None
                    for col in df.columns:
                        if col.lower() in ["close", "price", "adj_close", "nav"]:
                            price_col = col
                            break
                    if price_col is None:
                        raise ValueError(f"找不到价格列，当前列名: {list(df.columns)}")
                    context["last_prices"] = df[price_col].tolist()
                    context["last_returns"] = df[price_col].pct_change().dropna().tolist()
                    print(f"步骤 {i}: 加载数据 {df.shape[0]} 行 × {df.shape[1]} 列，价格列: {price_col}")
                    record["result_summary"] = f"DataFrame {df.shape}, price_col={price_col}"

                elif step.tool == "compute_annual_volatility":
                    context["last_volatility"] = raw_result
                    print(f"步骤 {i}: 年化波动率 = {raw_result:.4f}")
                    record["result_summary"] = f"vol={raw_result:.4f}"

                elif step.tool == "compute_max_drawdown":
                    context["last_drawdown"] = raw_result
                    print(f"步骤 {i}: 最大回撤 = {raw_result['max_drawdown']:.4f}")
                    record["result_summary"] = f"max_dd={raw_result['max_drawdown']:.4f}"

            except Exception as e:
                record["status"] = "error"
                record["error"] = f"{type(e).__name__}: {e}"
                print(f"步骤 {i}: ❌ 错误 - {e}")
                traceback.print_exc()

            audit.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"\n审计日志已写入 {audit_path}")


if __name__ == "__main__":
    execute_plan("plan_manual.json")