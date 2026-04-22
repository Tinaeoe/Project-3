"""
chat_commands.py

这个文件预留给“聊天式命令”的入口（例如你未来想在聊天里输入：
- /run project3
- /show inputs
然后由程序执行对应动作）

当前简化原型只提供一个最小的命令分发骨架，main.py 暂时不依赖它。
"""

from __future__ import annotations

from typing import Any


def parse_command(command: str) -> dict[str, Any]:
    """
    解析“简化版命令”。

    目前只支持：
      set <field> <value>

    例子：
    - set availability 0.92
    - set annual_opex 5000000
    - set revenue_swap_price 7.8

    返回一个 dict，成功时包含：
    - ok: True
    - action: "set"
    - field: 字段名
    - value: 解析后的值（通常是 float / int / str）

    失败时包含：
    - ok: False
    - error: 错误信息
    """
    if not isinstance(command, str) or not command.strip():
        return {"ok": False, "error": "命令不能为空"}

    parts = command.strip().split()
    if len(parts) < 3:
        return {"ok": False, "error": "命令格式应为：set <field> <value>"}

    action = parts[0].lower()
    if action != "set":
        return {"ok": False, "error": "目前只支持 set 命令"}

    field = parts[1]
    # 允许 value 里有空格（虽然当前例子没有），所以把剩余部分 join 起来
    raw_value = " ".join(parts[2:]).strip()
    if not raw_value:
        return {"ok": False, "error": "缺少 value。命令格式：set <field> <value>"}

    value = _parse_scalar_value(raw_value)

    return {
        "ok": True,
        "action": "set",
        "field": field,
        "value": value,
        "raw": command,
    }


def apply_update(input_data: dict[str, Any], parsed_command: dict[str, Any]) -> dict[str, Any]:
    """
    将解析后的 set 命令应用到 input_data 上，返回“更新后的新 dict”。

    为什么返回新 dict：
    - 更安全：不会意外修改原对象（新手调试更清晰）
    """
    if not isinstance(input_data, dict):
        raise ValueError("input_data 必须是 dict")
    if not isinstance(parsed_command, dict) or not parsed_command.get("ok"):
        raise ValueError("parsed_command 必须是 parse_command(...) 的成功结果（ok=True）")
    if parsed_command.get("action") != "set":
        raise ValueError("目前只支持 action=set")

    field = parsed_command["field"]
    new_value = parsed_command["value"]

    if field not in input_data:
        raise KeyError(f"输入中不存在字段: {field!r}")

    # 轻量“类型对齐”：如果原字段是 int，而 new_value 是 float 且是整数，则转成 int
    old_value = input_data[field]
    coerced_value = _coerce_value_like(old_value, new_value)

    updated = dict(input_data)
    updated[field] = coerced_value
    return updated


def handle_command(command: str, ctx: dict[str, Any] | None = None) -> dict[str, Any]:
    """
    处理命令并返回结构化结果（方便后续接 UI 或 Chat）。
    """
    ctx = ctx or {}
    cmd = command.strip().lower()

    if cmd in {"/help", "help"}:
        return {"ok": True, "message": "可用命令：/help（后续会增加 /run 等）"}

    return {"ok": False, "error": f"未知命令: {command!r}", "ctx": ctx}


def _parse_scalar_value(raw_value: str) -> Any:
    """
    尝试把字符串解析成常见的标量：
    - 整数 / 浮点数
    - true/false
    - 否则保留为字符串
    """
    v = raw_value.strip()
    low = v.lower()
    if low in {"true", "false"}:
        return low == "true"

    # 先尝试 int，再尝试 float（避免 "5000000" 被解析成 5000000.0）
    try:
        if v.startswith("+"):
            v2 = v[1:]
        else:
            v2 = v
        # int 只接受纯整数字符串（避免 7.8 这种）
        if v2.isdigit() or (v2.startswith("-") and v2[1:].isdigit()):
            return int(v2)
    except Exception:
        pass

    try:
        return float(v)
    except Exception:
        return v


def _coerce_value_like(old_value: Any, new_value: Any) -> Any:
    """
    尽量把 new_value 的类型对齐到 old_value（只做非常基础的处理）。
    """
    # 原来是 int：允许把 5.0 变成 5
    if isinstance(old_value, int) and isinstance(new_value, float) and new_value.is_integer():
        return int(new_value)
    return new_value

