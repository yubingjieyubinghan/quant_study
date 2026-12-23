# validate_plan.py
import json
from pydantic import ValidationError
from schemas import Plan, LoadDataArgs, VolatilityArgs, DrawdownArgs


# 工具名 -> 对应的参数模型类（显式匹配，解决 Union 报错啰嗦的问题）
ARGS_SCHEMA_MAP = {
    "load_credit_data": LoadDataArgs,
    "compute_annual_volatility": VolatilityArgs,
    "compute_max_drawdown": DrawdownArgs,
}

# 工具白名单（运行时防线，和 schemas.py 的 Literal 双保险）
TOOL_WHITELIST = set(ARGS_SCHEMA_MAP.keys())


def validate_single_action(step: dict, step_idx: int) -> list[str]:
    """
    校验单步行动，返回错误列表（空列表 = 合法）。
    三层校验：白名单 -> 结构 -> 参数范围。
    """
    errors = []

    # 第一层：白名单校验（工具名必须认识）
    tool_name = step.get("tool")
    if tool_name not in TOOL_WHITELIST:
        errors.append(
            f"步骤 {step_idx}: 工具 '{tool_name}' 不在白名单 {TOOL_WHITELIST} 中，已拒绝"
        )
        return errors  # 工具都不认识，后面不用查了

    # 第二层：结构 + 第三层：参数范围（用显式 Args 类校验）
    try:
        ARGS_SCHEMA_MAP[tool_name](**step.get("arguments", {}))
    except ValidationError as e:
        for err in e.errors():
            field = ".".join(str(x) for x in err["loc"])
            errors.append(f"步骤 {step_idx}: 参数 '{field}' {err['msg']}")

    # reason 长度检查（Pydantic 已查，这里双保险）
    reason = step.get("reason", "")
    if len(reason) < 5:
        errors.append(f"步骤 {step_idx}: reason 太短（至少 5 字符），当前: '{reason}'")

    return errors


def validate_plan_file(filepath: str) -> dict:
    """
    校验一个 plan.json 文件。
    返回 {"file": str, "valid": bool, "errors": list, "plan": Plan|None}
    """
    result = {"file": filepath, "valid": False, "errors": [], "plan": None}

    # 读取文件（文件本身不存在/不是 JSON = 安全失败）
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except FileNotFoundError:
        result["errors"].append(f"文件不存在: {filepath}")
        return result
    except json.JSONDecodeError as e:
        result["errors"].append(f"JSON 解析失败: {e}")
        return result

    # 顶层结构必须是 {"steps": [...]}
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

    # 逐步校验（任何一步出错，整体拒绝）
    all_errors = []
    for i, step in enumerate(steps):
        if not isinstance(step, dict):
            all_errors.append(f"步骤 {i}: 不是合法的对象结构")
            continue
        all_errors.extend(validate_single_action(step, i))

    if all_errors:
        result["errors"] = all_errors
        return result

    # 全部通过，用 Plan 模型做最终确认（规范化数据）
    try:
        plan = Plan(**raw)
        result["valid"] = True
        result["plan"] = plan
    except ValidationError as e:
        result["errors"].append(f"Plan 模型校验失败: {e}")

    return result


def main():
    files = ["plan_manual.json", "plan_model.json", "plan_injection.json"]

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