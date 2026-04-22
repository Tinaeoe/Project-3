"""
revenue.py

本文件负责“收入”相关的最小逻辑。
简化原型默认你直接提供年度收入序列（来自 Excel 的 Time Based Assumptions）。

可选：如果你希望收入随容量衰减变化，也可以用容量比例缩放收入。
"""

from __future__ import annotations


def revenue_as_given(revenue_kusd_by_year: list[float], operating_years: int) -> list[float]:
    """
    直接使用输入的年度收入序列。
    如果序列长度不足，会用最后一个值补齐到 operating_years（方便初学者快速跑通）。
    """
    if operating_years <= 0:
        raise ValueError("operating_years 必须是正整数")
    if not revenue_kusd_by_year:
        raise ValueError("revenue_kusd_by_year 不能为空")

    rev = [float(x) for x in revenue_kusd_by_year]
    if len(rev) >= operating_years:
        return rev[:operating_years]
    return rev + [rev[-1]] * (operating_years - len(rev))


def calculate_annual_revenue(
    capacity_schedule: list[dict],
    availability: float,
    merchant_arbitrage_price_per_kw_month: float,
    ancillary_price_per_kw_month: float,
    capacity_price_per_kw_month: float,
) -> list[dict]:
    """
    计算“按年”的简化收入分解。

    你给的价格单位是 $/kW-month（每 kW 每月多少钱），而我们在容量计划表里是 MWh。
    所以这里需要一个非常简单的近似，把 MWh 换算成“等效 kW”：

    - 假设电池是 4 小时系统（duration_hours = 4）
    - 则：kW ≈ (MWh * 1000) / duration_hours

    然后把月度价格换成年度收入：
    - annual_revenue = price_per_kw_month * kW * 12

    输入:
    - capacity_schedule: 来自 operations.calculate_capacity_schedule(...) 的输出
      每个元素需要包含 average_capacity_mwh 和 operating_year
    - availability: 可用率（0~1），用于把“平均容量”折算为“可用容量”
    - merchant_arbitrage_price_per_kw_month / ancillary_price_per_kw_month / capacity_price_per_kw_month:
      三类 $/kW-month 的价格

    输出:
    - list[dict]：每年一条记录，包含：
      - available_capacity_mwh
      - simple_kw_equivalent
      - merchant_revenue
      - ancillary_revenue
      - capacity_revenue
      - total_revenue
    """
    if not isinstance(capacity_schedule, list) or not capacity_schedule:
        raise ValueError("capacity_schedule 必须是非空 list")
    if availability < 0 or availability > 1:
        raise ValueError("availability 必须在 0 到 1 之间")

    prices = [
        merchant_arbitrage_price_per_kw_month,
        ancillary_price_per_kw_month,
        capacity_price_per_kw_month,
    ]
    if any(p < 0 for p in prices):
        raise ValueError("价格不能为负数（$ / kW-month）")

    duration_hours = 4.0  # 简化假设：4 小时电池
    months_per_year = 12.0

    out: list[dict] = []
    for row in capacity_schedule:
        if "average_capacity_mwh" not in row:
            raise ValueError("capacity_schedule 的每一行都需要 average_capacity_mwh")
        if "operating_year" not in row:
            raise ValueError("capacity_schedule 的每一行都需要 operating_year")

        avg_mwh = float(row["average_capacity_mwh"])
        if avg_mwh < 0:
            raise ValueError("average_capacity_mwh 不能为负数")

        # 1) 可用容量（把可用率乘上去）
        available_capacity_mwh = avg_mwh * float(availability)

        # 2) MWh -> kW 的简单换算（基于 4 小时系统）
        simple_kw_equivalent = (available_capacity_mwh * 1000.0) / duration_hours

        # 3) 三类收入（$ / 年）
        merchant_revenue = float(merchant_arbitrage_price_per_kw_month) * simple_kw_equivalent * months_per_year
        ancillary_revenue = float(ancillary_price_per_kw_month) * simple_kw_equivalent * months_per_year
        capacity_revenue = float(capacity_price_per_kw_month) * simple_kw_equivalent * months_per_year

        total_revenue = merchant_revenue + ancillary_revenue + capacity_revenue

        out.append(
            {
                "operating_year": int(row["operating_year"]),
                "available_capacity_mwh": available_capacity_mwh,
                "simple_kw_equivalent": simple_kw_equivalent,
                "merchant_revenue": merchant_revenue,
                "ancillary_revenue": ancillary_revenue,
                "capacity_revenue": capacity_revenue,
                "total_revenue": total_revenue,
            }
        )

    return out


def scale_revenue_by_capacity(
    base_revenue_kusd_by_year: list[float],
    nominal_capacity_mw_by_year: list[float],
    effective_capacity_mw_by_year: list[float],
    operating_years: int,
) -> list[float]:
    """
    用“有效容量/名义容量”的比例对收入做缩放，让收入随衰减下降。
    这不是完整 Excel 逻辑，只是一个简化的可解释版本。
    """
    base = revenue_as_given(base_revenue_kusd_by_year, operating_years)
    if len(nominal_capacity_mw_by_year) < operating_years:
        raise ValueError("nominal_capacity_mw_by_year 长度不足")
    if len(effective_capacity_mw_by_year) < operating_years:
        raise ValueError("effective_capacity_mw_by_year 长度不足")

    out: list[float] = []
    for t in range(operating_years):
        nom = float(nominal_capacity_mw_by_year[t])
        eff = float(effective_capacity_mw_by_year[t])
        factor = 0.0 if nom == 0 else eff / nom
        out.append(base[t] * factor)
    return out

