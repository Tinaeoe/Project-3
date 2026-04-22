"""
operations.py

本文件放“运营相关的最小逻辑”。
在简化原型里，我们只实现容量衰减（capacity degradation）。
"""

from __future__ import annotations


def apply_capacity_degradation(
    capacity_mw_by_year: list[float],
    degradation_rate: float,
) -> list[float]:
    """
    对容量序列应用逐年衰减。

    - 输入:
      - capacity_mw_by_year: 每年的名义 MW（长度应与运营年数一致；简化版可短一些）
      - degradation_rate: 每年的衰减率（例如 0.005 表示每年下降 0.5%）
    - 输出:
      - effective_capacity_mw_by_year: 衰减后的有效 MW 序列
    """
    if degradation_rate < 0:
        raise ValueError("degradation_rate 不能为负数")

    out: list[float] = []
    for t, mw in enumerate(capacity_mw_by_year):
        out.append(float(mw) * ((1.0 - degradation_rate) ** t))
    return out


def calculate_capacity_schedule(
    initial_capacity_mwh: float,
    annual_degradation_rate: float,
    operating_years: int,
) -> list[dict]:
    """
    计算容量（MWh）的年度衰减计划表（schedule）。

    这是一个“非常简化”的年度衰减模型：
    - 第 1 年期初容量 = initial_capacity_mwh
    - 每年期末容量 = 期初容量 * (1 - annual_degradation_rate)
    - 年平均容量 = (期初 + 期末) / 2

    输入:
    - initial_capacity_mwh: 初始容量（MWh），必须 >= 0
    - annual_degradation_rate: 年衰减率，例如 0.005 表示每年衰减 0.5%
    - operating_years: 运营年数，必须是正整数

    输出:
    - list[dict]，每一年一个 dict，包含：
      - operating_year
      - beginning_capacity_mwh
      - ending_capacity_mwh
      - average_capacity_mwh
    """
    if operating_years <= 0:
        raise ValueError("operating_years 必须是正整数")
    if initial_capacity_mwh < 0:
        raise ValueError("initial_capacity_mwh 不能为负数")
    if annual_degradation_rate < 0:
        raise ValueError("annual_degradation_rate 不能为负数")
    if annual_degradation_rate >= 1:
        raise ValueError("annual_degradation_rate 必须小于 1（例如 0.005）")

    schedule: list[dict] = []

    beginning = float(initial_capacity_mwh)
    for i in range(operating_years):
        operating_year = i + 1

        ending = beginning * (1.0 - float(annual_degradation_rate))
        average = (beginning + ending) / 2.0

        schedule.append(
            {
                "operating_year": operating_year,
                "beginning_capacity_mwh": beginning,
                "ending_capacity_mwh": ending,
                "average_capacity_mwh": average,
            }
        )

        # 下一年的期初 = 本年的期末
        beginning = ending

    return schedule

