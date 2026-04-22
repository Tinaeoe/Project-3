"""
opex.py

本文件负责“运营成本（OPEX）”的最小逻辑。
简化原型：每年固定一笔 OPEX。
"""

from __future__ import annotations


def fixed_annual_opex(annual_opex_kusd: float, operating_years: int) -> list[float]:
    """
    生成固定年度 OPEX 序列。

    - 输入:
      - annual_opex_kusd: 每年运营成本（$000）
      - operating_years: 运营年数
    - 输出:
      - opex_kusd_by_year: 长度为 operating_years 的成本序列
    """
    if operating_years <= 0:
        raise ValueError("operating_years 必须是正整数")
    return [float(annual_opex_kusd)] * operating_years


def calculate_annual_costs(
    operating_years: int,
    annual_opex: float,
    annual_post_cod_capex: float,
) -> list[dict]:
    """
    计算“按年”的简化成本明细（OPEX + Post-COD CAPEX）。

    输入:
    - operating_years: 运营年数（正整数）
    - annual_opex: 每年运营成本（货币单位由你决定，只要全模型一致即可）
    - annual_post_cod_capex: 每年 COD 后追加资本开支（同上单位）

    输出:
    - list[dict]：每一年一条记录，包含：
      - operating_year
      - annual_opex
      - annual_post_cod_capex
      - total_cost
    """
    if operating_years <= 0:
        raise ValueError("operating_years 必须是正整数")
    if annual_opex < 0:
        raise ValueError("annual_opex 不能为负数")
    if annual_post_cod_capex < 0:
        raise ValueError("annual_post_cod_capex 不能为负数")

    out: list[dict] = []
    for i in range(operating_years):
        operating_year = i + 1
        opex = float(annual_opex)
        post_capex = float(annual_post_cod_capex)
        total = opex + post_capex
        out.append(
            {
                "operating_year": operating_year,
                "annual_opex": opex,
                "annual_post_cod_capex": post_capex,
                "total_cost": total,
            }
        )

    return out

