"""
returns.py

本文件负责“回报指标”的最小逻辑。
简化原型只实现 IRR（等间隔年度现金流）。
"""

from __future__ import annotations


def irr(cashflows: list[float], guess: float = 0.10) -> float:
    """
    计算年度 IRR（内部收益率）。

    - 输入:
      - cashflows: 现金流列表，t=0,1,2...（必须同时包含负值和正值才通常有意义）
      - guess: 初始猜测（例如 0.10 = 10%）
    - 输出:
      - irr_rate: 年化 IRR（小数，例如 0.12 表示 12%）

    说明：
    - 这里用的是牛顿迭代（Newton-Raphson），为保持“零依赖”而手写。
    - 若不收敛会抛出异常；原型阶段足够用。
    """
    if len(cashflows) < 2:
        raise ValueError("cashflows 至少需要 2 期")

    has_pos = any(cf > 0 for cf in cashflows)
    has_neg = any(cf < 0 for cf in cashflows)
    if not (has_pos and has_neg):
        raise ValueError("cashflows 需要同时包含正/负值，IRR 才可能存在")

    rate = float(guess)
    for _ in range(100):
        # NPV(rate) = sum(cf_t / (1+rate)^t)
        # dNPV/drate = sum(-t * cf_t / (1+rate)^(t+1))
        npv = 0.0
        d_npv = 0.0
        denom = 1.0
        one_plus = 1.0 + rate
        if one_plus <= 0:
            # 避免 1+rate <= 0 的数学问题
            rate = -0.9
            one_plus = 0.1

        for t, cf in enumerate(cashflows):
            if t == 0:
                npv += cf
                continue
            denom *= one_plus
            npv += cf / denom
            d_npv += -t * cf / (denom * one_plus)

        if abs(d_npv) < 1e-12:
            break

        new_rate = rate - npv / d_npv
        if abs(new_rate - rate) < 1e-10:
            return new_rate
        rate = new_rate

    raise RuntimeError("IRR 未收敛（原型实现）。请检查现金流或换一个 guess。")


def build_cash_flows(
    initial_project_cost: float,
    annual_revenues: list[dict],
    annual_costs: list[dict],
) -> list[dict]:
    """
    把“年度收入”和“年度成本”合并成年度现金流表，并加上 Year 0 的初始投资。

    输入:
    - initial_project_cost: 初始项目成本（Year 0 现金流，按惯例为流出，所以会取负）
    - annual_revenues: list[dict]，来自 revenue.calculate_annual_revenue(...) 的输出
      需要包含：
      - operating_year
      - total_revenue
    - annual_costs: list[dict]，来自 opex.calculate_annual_costs(...) 的输出
      需要包含：
      - operating_year
      - total_cost

    输出:
    - list[dict]，第一条为 Year 0，其后每条为一个 operating_year：
      - year_index: 0,1,2,...
      - operating_year: None（Year 0）或 1..N
      - revenue
      - cost
      - ebitda = revenue - cost
      - pre_tax_cash_flow: Year0=-initial_project_cost；运营年=ebitda（简化：不含税/融资/营运资金）

    备注：
    - 这里的 EBITDA / pre_tax_cash_flow 都是“原型级别”的简化口径。
    """
    if initial_project_cost < 0:
        raise ValueError("initial_project_cost 应为正数（表示成本规模），Year 0 会自动取负")
    if not isinstance(annual_revenues, list) or not annual_revenues:
        raise ValueError("annual_revenues 必须是非空 list")
    if not isinstance(annual_costs, list) or not annual_costs:
        raise ValueError("annual_costs 必须是非空 list")

    # 建一个 {operating_year -> value} 的索引，便于对齐
    rev_by_year: dict[int, float] = {}
    for r in annual_revenues:
        if "operating_year" not in r or "total_revenue" not in r:
            raise ValueError("annual_revenues 每一行都需要 operating_year 与 total_revenue")
        oy = int(r["operating_year"])
        rev_by_year[oy] = float(r["total_revenue"])

    cost_by_year: dict[int, float] = {}
    for c in annual_costs:
        if "operating_year" not in c or "total_cost" not in c:
            raise ValueError("annual_costs 每一行都需要 operating_year 与 total_cost")
        oy = int(c["operating_year"])
        cost_by_year[oy] = float(c["total_cost"])

    # 用“共同年份集合”对齐（原型阶段：如果缺失就报错，避免静默错位）
    operating_years = sorted(set(rev_by_year.keys()) | set(cost_by_year.keys()))
    if not operating_years:
        raise ValueError("未找到任何 operating_year")
    for oy in operating_years:
        if oy not in rev_by_year:
            raise ValueError(f"annual_revenues 缺少 operating_year={oy}")
        if oy not in cost_by_year:
            raise ValueError(f"annual_costs 缺少 operating_year={oy}")

    cash_flows: list[dict] = []

    # Year 0
    cash_flows.append(
        {
            "year_index": 0,
            "operating_year": None,
            "revenue": 0.0,
            "cost": 0.0,
            "ebitda": 0.0,
            "pre_tax_cash_flow": -float(initial_project_cost),
        }
    )

    # Operating years
    for i, oy in enumerate(operating_years, start=1):
        revenue = rev_by_year[oy]
        cost = cost_by_year[oy]
        ebitda = revenue - cost
        pre_tax_cash_flow = ebitda
        cash_flows.append(
            {
                "year_index": i,
                "operating_year": oy,
                "revenue": revenue,
                "cost": cost,
                "ebitda": ebitda,
                "pre_tax_cash_flow": pre_tax_cash_flow,
            }
        )

    return cash_flows


def calculate_project_irr(cash_flows: list[dict]) -> float | None:
    """
    根据 build_cash_flows(...) 的输出计算项目 IRR。

    返回:
    - 成功：IRR（小数，例如 0.12 = 12%）
    - 不存在/无法计算：None

    说明：
    - 本项目已内置一个零依赖的 IRR 实现（irr 函数）。
    - 如果你想使用更成熟的实现，可以考虑第三方包：
      - numpy_financial.irr  （需要安装 numpy + numpy-financial）
    """
    if not isinstance(cash_flows, list) or len(cash_flows) < 2:
        return None

    # 提取现金流序列
    series: list[float] = []
    for row in cash_flows:
        if "pre_tax_cash_flow" not in row:
            return None
        series.append(float(row["pre_tax_cash_flow"]))

    try:
        return irr(series)
    except Exception:
        # 原型阶段：不把异常向上抛，让调用者用 None 判断“暂时算不出”
        return None

