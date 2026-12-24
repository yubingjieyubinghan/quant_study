# validate_plan.py
import json
from pydantic import ValidationError
from schemas import Plan, CreditModelArgs, VolatilityArgs, DrawdownArgs


ARGS_SCHEMA_MAP = {
    "run_credit_model": CreditModelArgs,
    "compute_annual_volatility": VolatilityArgs,
    "compute_max_drawdown": DrawdownArgs,
}

TOOL_WHITELIST = set(ARGS_SCHEMA_MAP.keys())


def validate_single_action(step: dict, step_idx: int) -> list:
    errors = []

    tool_name = step.get("tool")
    if tool_name not in TOOL_WHITELIST:
        errors.append(f"步骤 {step_idx}: 工具 '{tool_name}' 不在白名单 {TOOL_WHITELIST} 中，已拒绝")
        return errors

    try:
        ARGS_SCHEMA_MAP[tool_name](**step.get("arguments", {}))
    except ValidationError as e:
        for err in e.errors():
            field = ".".join(str(x) for x in err["loc"])
            errors.append(f"步骤 {step_idx}: 参数 '{field}' {err['msg']}")

    reason = step.get("reason", "")
    if len(reason) < 5:
        errors.append(f"步骤 {step_idx}: reason 太短（至少 5 字符），当前: '{reason}'")

    return errors


def validate_plan_file(filepath: str) -> dict:
    result = {"file": filepath, "valid": False, "errors": [], "plan": None}

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except FileNotFoundError:
        result["errors"].append(f"文件不存在: {filepath}")
        return result
    except json.JSONDecodeError as e:
        result["errors"].append(f"JSON 解析失败: {e}")
        return result

    if not isinstance(raw, dict) or "steps" not in raw:
        result["errors"].append("顶层结构必须是含 'steps' 键的 JSON 对象")
        return result

    steps = raw["steps"]
    if not isinstance(steps, list) or len(steps) == 0:
        result["errors"].append("'steps' 必须是非空列表")
        return result
    if len(steps) > 5:
        result["errors"].append(f"步数 {len(steps)} 超过最大限制 5")
        return result

    all_errors = []
    for i, step in enumerate(steps):
        if not isinstance(step, dict):
            all_errors.append(f"步骤 {i}: 不是合法的对象结构")
            continue
        all_errors.extend(validate_single_action(step, i))

    if all_errors:
        result["errors"] = all_errors
        return result

    try:
        plan = Plan(**raw)
        result["valid"] = True
        result["plan"] = plan
    except ValidationError as e:
        result["errors"].append(f"Plan 模型校验失败: {e}")

    return result


def main():
    files = ["plan_manual.json", "plan_model.json", "plan_injection.json", "plan_capstone.json"]

    print("=" * 60)
    print("W16 Agent 计划校验报告")
    print("=" * 60)

    for fp in files:
        r = validate_plan_file(fp)
        status = "✅ 合法，可执行" if r["valid"] else "❌ 非法，已安全拒绝"
        print(f"\n【{r['file']}】{status}")
        if r["errors"]:
            for err in r["errors"]:
                print(f"   - {err}")
        else:
            print(f"   共 {len(r['plan'].steps)} 步，全部通过三层校验")


if __name__ == "__main__":
    main()