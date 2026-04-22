"""
time_axis.py

本文件负责生成“时间轴”（按年）。
简化原型只做年度模型：例如 [2026, 2027, 2028, ...]。

你在 Excel 里会看到类似的“年份横轴”（例如 2026、2027...）。
在我们的简化 Python 原型里，时间轴用一个“按年列表”来表达。
"""

from __future__ import annotations

from datetime import date

def build_years(start_year: int, operating_years: int) -> list[int]:
    """
    生成运营期年度列表。

    - 输入:
      - start_year: 运营开始年份（例如 COD 所在年）
      - operating_years: 运营年数
    - 输出:
      - years: 长度为 operating_years 的年份列表
    """
    if operating_years <= 0:
        raise ValueError("operating_years 必须是正整数")
    return [start_year + i for i in range(operating_years)]


def build_year_axis(cod_date: str, operating_years: int) -> list[dict]:
    """
    生成“按年”的运营期时间轴（更结构化的版本）。

    Requirements：
    - 输入 cod_date 形如 'YYYY-MM-DD'
    - 输出是 list[dict]，每个元素包含：
      - operating_year: 第几个运营年（从 1 开始）
      - calendar_year: 对应的自然年（取 COD 的年份 + 偏移）
      - label: 便于展示的文本标签（例如 'Op Year 1 (2026)'）

    为什么这么设计：
    - 写模型时，经常需要“第几年”与“自然年”两个概念。
    - 先把这两个都明确列出来，后续收入/成本按年计算会更清晰。
    """
    if not isinstance(cod_date, str) or not cod_date.strip():
        raise ValueError("cod_date 必须是非空字符串，格式为 YYYY-MM-DD")
    if operating_years <= 0:
        raise ValueError("operating_years 必须是正整数")

    # 解析 'YYYY-MM-DD'
    try:
        cod = date.fromisoformat(cod_date)
    except ValueError as e:
        raise ValueError("cod_date 格式错误，请使用 YYYY-MM-DD，例如 2026-09-01") from e

    start_year = cod.year

    axis: list[dict] = []
    for i in range(operating_years):
        operating_year = i + 1
        calendar_year = start_year + i
        axis.append(
            {
                "operating_year": operating_year,
                "calendar_year": calendar_year,
                "label": f"Op Year {operating_year} ({calendar_year})",
            }
        )

    return axis

