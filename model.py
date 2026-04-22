"""
model.py

本文件把“时间轴、收入、成本、现金流、IRR”串起来，形成一个可运行的最小模型。
注意：这是简化原型，不等价于完整 Excel。
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from engine.opex import calculate_annual_costs, fixed_annual_opex
from engine.operations import apply_capacity_degradation, calculate_capacity_schedule
from engine.revenue import (
    calculate_annual_revenue,
    revenue_as_given,
    scale_revenue_by_capacity,
)
from engine.returns import build_cash_flows, calculate_project_irr, irr
from engine.time_axis import build_year_axis, build_years


@dataclass(frozen=True)
class Project3Inputs:
    project_name: str
    start_year: int
    operating_years: int
    capacity_mw_by_year: list[float]
    capacity_degradation_rate: float
    revenue_kusd_by_year: list[float]
    annual_opex_kusd: float
    capex_kusd: float
    capex_year: int
    scale_revenue_with_degradation: bool = True


@dataclass(frozen=True)
class Project3Results:
    years: list[int]
    effective_capacity_mw_by_year: list[float]
    revenue_kusd_by_year: list[float]
    opex_kusd_by_year: list[float]
    capex_kusd_by_year: list[float]
    cashflow_kusd_by_year: list[float]
    project_irr: float


def run_project3(inputs: Project3Inputs) -> Project3Results:
    years = build_years(inputs.start_year, inputs.operating_years)

    # 1) Capacity degradation (optional, but we compute it anyway)
    nominal_capacity = _pad_to_years(inputs.capacity_mw_by_year, inputs.operating_years)
    effective_capacity = apply_capacity_degradation(nominal_capacity, inputs.capacity_degradation_rate)

    # 2) Revenue
    if inputs.scale_revenue_with_degradation:
        base_rev = revenue_as_given(inputs.revenue_kusd_by_year, inputs.operating_years)
        revenue = scale_revenue_by_capacity(base_rev, nominal_capacity, effective_capacity, inputs.operating_years)
    else:
        revenue = revenue_as_given(inputs.revenue_kusd_by_year, inputs.operating_years)

    # 3) OPEX
    opex = fixed_annual_opex(inputs.annual_opex_kusd, inputs.operating_years)

    # 4) CAPEX (one-time, in capex_year)
    capex_by_year = [0.0] * inputs.operating_years
    if inputs.capex_year in years:
        idx = years.index(inputs.capex_year)
        capex_by_year[idx] = float(inputs.capex_kusd)
    else:
        # 如果 capex_year 不在运营期年份里，就把 CAPEX 放在第一个年份（让原型先跑通）
        capex_by_year[0] = float(inputs.capex_kusd)

    # 5) Cash flow
    cashflows = [revenue[t] - opex[t] - capex_by_year[t] for t in range(inputs.operating_years)]

    # 6) IRR
    project_irr = irr(cashflows)

    return Project3Results(
        years=years,
        effective_capacity_mw_by_year=effective_capacity,
        revenue_kusd_by_year=revenue,
        opex_kusd_by_year=opex,
        capex_kusd_by_year=capex_by_year,
        cashflow_kusd_by_year=cashflows,
        project_irr=project_irr,
    )


def run_simplified_project3_from_json(input_path: str | Path) -> dict[str, Any]:
    """
    从 JSON 输入文件运行“简化版 Project3 核心模型”。

    你要求的调用顺序是：
    - build_year_axis
    - calculate_capacity_schedule
    - calculate_annual_revenue
    - calculate_annual_costs
    - build_cash_flows
    - calculate_project_irr

    返回一个包含明细与汇总的字典，方便直接写成 JSON。
    """
    p = Path(input_path)
    if not p.exists():
        raise FileNotFoundError(f"找不到输入文件: {p}")

    inputs: dict[str, Any] = json.loads(p.read_text(encoding="utf-8"))

    # 基础字段校验（只做“必要且简单”的检查）
    required_keys = [
        "project_name",
        "cod_date",
        "operating_years",
        "availability",
        "initial_capacity_mwh",
        "annual_degradation_rate",
        "merchant_arbitrage_price_per_kw_month",
        "ancillary_price_per_kw_month",
        "capacity_price_per_kw_month",
        "annual_opex",
        "annual_post_cod_capex",
        "initial_project_cost",
    ]
    missing = [k for k in required_keys if k not in inputs]
    if missing:
        raise ValueError(f"输入 JSON 缺少字段: {missing}")

    operating_years = int(inputs["operating_years"])

    # 1) time axis
    year_axis = build_year_axis(str(inputs["cod_date"]), operating_years)

    # 2) capacity degradation schedule (MWh)
    capacity_schedule = calculate_capacity_schedule(
        initial_capacity_mwh=float(inputs["initial_capacity_mwh"]),
        annual_degradation_rate=float(inputs["annual_degradation_rate"]),
        operating_years=operating_years,
    )

    # 3) annual revenues (3 buckets)
    annual_revenues = calculate_annual_revenue(
        capacity_schedule=capacity_schedule,
        availability=float(inputs["availability"]),
        merchant_arbitrage_price_per_kw_month=float(inputs["merchant_arbitrage_price_per_kw_month"]),
        ancillary_price_per_kw_month=float(inputs["ancillary_price_per_kw_month"]),
        capacity_price_per_kw_month=float(inputs["capacity_price_per_kw_month"]),
    )

    # 4) annual costs
    annual_costs = calculate_annual_costs(
        operating_years=operating_years,
        annual_opex=float(inputs["annual_opex"]),
        annual_post_cod_capex=float(inputs["annual_post_cod_capex"]),
    )

    # 5) cash flows (Year 0 + operating years)
    cash_flows = build_cash_flows(
        initial_project_cost=float(inputs["initial_project_cost"]),
        annual_revenues=annual_revenues,
        annual_costs=annual_costs,
    )

    # 6) IRR
    project_irr = calculate_project_irr(cash_flows)

    total_revenue = sum(float(r["total_revenue"]) for r in annual_revenues)
    total_cost = sum(float(c["total_cost"]) for c in annual_costs)
    total_ebitda = sum(float(cf["ebitda"]) for cf in cash_flows if cf["year_index"] != 0)

    summary = {
        "total_revenue": total_revenue,
        "total_cost": total_cost,
        "total_ebitda": total_ebitda,
        "project_irr": project_irr,
    }

    return {
        "inputs": inputs,
        "year_axis": year_axis,
        "capacity_schedule": capacity_schedule,
        "annual_revenues": annual_revenues,
        "annual_costs": annual_costs,
        "cash_flows": cash_flows,
        "summary": summary,
    }


def _pad_to_years(values: list[float], n: int) -> list[float]:
    if not values:
        raise ValueError("序列不能为空")
    v = [float(x) for x in values]
    if len(v) >= n:
        return v[:n]
    return v + [v[-1]] * (n - len(v))

