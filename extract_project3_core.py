from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, Optional

from openpyxl import load_workbook


MODEL_PATH = r"f:\IGC\Project_3\IGC Financial Model 01Feb2026.xlsm"


@dataclass(frozen=True)
class CellPick:
    sheet: str
    addr: str
    code_name: str
    label: str
    meaning: str
    kind: str  # "input" | "calculated"


def _load_wb():
    return load_workbook(
        MODEL_PATH,
        data_only=False,
        keep_vba=True,
        read_only=True,
    )


def _scan_formula_refs(ws, max_row: int, max_col: int, sheet_names: set[str]) -> set[str]:
    refs: set[str] = set()
    for row in ws.iter_rows(min_row=1, max_row=max_row, min_col=1, max_col=max_col):
        for c in row:
            v = c.value
            if not (isinstance(v, str) and v.startswith("=")):
                continue
            for sn in sheet_names:
                if sn not in v:
                    continue
                # Capture tokens like 'Sheet Name'!$A$1 or Sheet!A1
                for m in re.finditer(
                    rf"'?{re.escape(sn)}'?!\$?[A-Z]{{1,3}}\$?\d+",
                    v,
                ):
                    refs.add(m.group(0))
    return refs


def main() -> None:
    wb = _load_wb()

    # Project3 appears to be the 3rd project column in General Assumptions (E=1, F=2, G=3).
    # We'll use column G for Project3.
    picks: list[CellPick] = [
        CellPick(
            sheet="General Assumptions",
            addr="G9",
            code_name="project_name",
            label="项目名称（Project Name）",
            meaning="项目的名称/标识（用于展示与选择）",
            kind="input",
        ),
        CellPick(
            sheet="General Assumptions",
            addr="G10",
            code_name="include_project",
            label="是否纳入预测（Include Project in Forecast?）",
            meaning="1 表示把该项目纳入模型计算；0 表示不算",
            kind="input",
        ),
        CellPick(
            sheet="General Assumptions",
            addr="G16",
            code_name="fntp_date",
            label="开工令/正式开工（FNTP）日期",
            meaning="通常作为施工期起点（后续会推导完工/COD）",
            kind="input",
        ),
        CellPick(
            sheet="General Assumptions",
            addr="G17",
            code_name="construction_months",
            label="施工期长度（从 FNTP 起，月）",
            meaning="施工需要多少个月，用于推导建设结束日期",
            kind="input",
        ),
        CellPick(
            sheet="General Assumptions",
            addr="G21",
            code_name="cod_date",
            label="商业运营开始日（COD）",
            meaning="运营现金流开始的日期（Excel 里由 FNTP/施工期推导）",
            kind="calculated",
        ),
        CellPick(
            sheet="General Assumptions",
            addr="G22",
            code_name="operating_years",
            label="运营年限（Operating Length, years）",
            meaning="运营多少期/多少年后停止计算运营现金流",
            kind="input",
        ),
        CellPick(
            sheet="General Assumptions",
            addr="G124",
            code_name="developer_fee_kusd",
            label="开发费（Developer Fee, $000）",
            meaning="项目间接成本的一部分（简化版可并入 CAPEX）",
            kind="input",
        ),
        CellPick(
            sheet="General Assumptions",
            addr="G122",
            code_name="direct_costs_total_kusd",
            label="直接成本合计（Direct Costs total, $000）",
            meaning="把一堆直接成本行汇总后的总额（用于 CAPEX）",
            kind="calculated",
        ),
        CellPick(
            sheet="Time Based Assumptions",
            addr="C13",
            code_name="market_scenario_id",
            label="市场情景编号（Selected Scenario Number）",
            meaning="决定后续年份的 MW/收入等时间序列走哪一套曲线",
            kind="input",
        ),
        CellPick(
            sheet="Time Based Assumptions",
            addr="D16:R16",
            code_name="mw_by_year",
            label="装机规模（MW，按年序列）",
            meaning="给定情景下，每年的 MW（简化版可先用常数或首年值）",
            kind="calculated",
        ),
        CellPick(
            sheet="Time Based Assumptions",
            addr="D18:R18",
            code_name="net_energy_arbitrage_rev_kusd_by_year",
            label="净电价套利收入（$000/年，按年序列）",
            meaning="给定情景下的年度收入曲线（简化版可作为核心收入输入）",
            kind="calculated",
        ),
    ]

    # Print picks with raw cell formula/value (for traceability).
    for p in picks:
        ws = wb[p.sheet]
        if ":" in p.addr:
            v = f"[range] {p.addr}"
        else:
            v = ws[p.addr].value
        print(
            f"{p.code_name}\t{p.label}\t{p.sheet}\t{p.addr}\t{p.kind}\t{p.meaning}\tvalue/formula={v!r}"
        )

    # Additionally: show what Project3 directly references from GA/TBA (not used in the shortlist, but useful).
    ws_p3 = wb["Project3"]
    refs = _scan_formula_refs(
        ws_p3,
        max_row=451,
        max_col=90,
        sheet_names={"General Assumptions", "Time Based Assumptions"},
    )
    print("\nProject3 formula direct refs (sample):")
    for r in sorted(refs)[:80]:
        print(r)


if __name__ == "__main__":
    main()

