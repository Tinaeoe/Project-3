"""
main.py

简化原型的命令行入口：
- 读取 inputs/project3_base.json
- 跑“简化核心模型”（时间轴 + 容量衰减 + 收入 + 成本 + 现金流 + IRR）
- 把结果写到 results/latest_results.json
"""

from __future__ import annotations

import json
from pathlib import Path

from app.chat_commands import apply_update, parse_command
from engine.model import run_simplified_project3_from_json


ROOT = Path(__file__).resolve().parent
INPUT_PATH = ROOT / "inputs" / "project3_base.json"
OUTPUT_PATH = ROOT / "results" / "latest_results.json"
OUTPUT_AFTER_COMMAND_PATH = ROOT / "results" / "latest_results_after_command.json"
UPDATED_INPUT_PATH = ROOT / "results" / "inputs_after_command.json"


def _write_results(results_dict: dict) -> None:
    OUTPUT_PATH.write_text(json.dumps(results_dict, indent=2), encoding="utf-8")

def _write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _fmt_money(x: float) -> str:
    return f"{x:,.2f}"


def _fmt_irr(x) -> str:
    return "N/A" if x is None else f"{float(x):.4%}"


def main() -> None:
    # 1) 跑基准（base case）
    base_result = run_simplified_project3_from_json(INPUT_PATH)

    # 2) 打印简洁汇总（新手友好）
    project_name = str(base_result["inputs"]["project_name"])
    base_summary = base_result["summary"]

    base_total_revenue = float(base_summary["total_revenue"])
    base_total_cost = float(base_summary["total_cost"])
    base_total_ebitda = float(base_summary["total_ebitda"])
    base_project_irr = base_summary["project_irr"]  # 可能为 None

    print("=== Simplified Project3 Summary ===")
    print(f"Project name : {project_name}")
    print(f"Total revenue: {_fmt_money(base_total_revenue)}")
    print(f"Total cost   : {_fmt_money(base_total_cost)}")
    print(f"Total EBITDA : {_fmt_money(base_total_ebitda)}")
    print(f"Project IRR  : {_fmt_irr(base_project_irr)}")

    # 3) 写出完整输出（方便你调试/对齐 Excel）
    _write_results(base_result)
    print(f"\n已写出完整结果: {OUTPUT_PATH}")

    # 4) 让你在终端手动输入一条命令（只支持 set）
    print("\n现在你可以输入一条命令来更新参数，然后重新运行模型。")
    print("示例：")
    print("  set availability 0.92")
    print("  set annual_opex 5000000")
    print("  set merchant_arbitrage_price_per_kw_month 7.0")
    print("  set initial_project_cost 170000000")

    command = input("\n请输入一条命令（直接回车退出）: ").strip()
    if not command:
        print("未输入命令，已退出。")
        return

    parsed = parse_command(command)
    if not parsed.get("ok"):
        print(f"命令解析失败：{parsed.get('error')}")
        return

    updated_inputs = apply_update(base_result["inputs"], parsed)
    _write_json(UPDATED_INPUT_PATH, updated_inputs)

    after_result = run_simplified_project3_from_json(UPDATED_INPUT_PATH)
    after_summary = after_result["summary"]

    after_total_revenue = float(after_summary["total_revenue"])
    after_total_cost = float(after_summary["total_cost"])
    after_total_ebitda = float(after_summary["total_ebitda"])
    after_project_irr = after_summary["project_irr"]

    print("\n=== Command applied ===")
    print(command)
    print("\n=== Before / After comparison ===")
    print(f"Total revenue: {_fmt_money(base_total_revenue)}  ->  {_fmt_money(after_total_revenue)}")
    print(f"Total cost   : {_fmt_money(base_total_cost)}  ->  {_fmt_money(after_total_cost)}")
    print(f"Total EBITDA : {_fmt_money(base_total_ebitda)}  ->  {_fmt_money(after_total_ebitda)}")
    print(f"Project IRR  : {_fmt_irr(base_project_irr)}  ->  {_fmt_irr(after_project_irr)}")

    _write_json(OUTPUT_AFTER_COMMAND_PATH, after_result)
    print(f"\n已写出更新后结果: {OUTPUT_AFTER_COMMAND_PATH}")


if __name__ == "__main__":
    main()

