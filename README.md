## Project3 简化 Python 原型（从 Excel 迁移的第一步）

本目录是一个**最小可运行**的 Python 核心模型脚手架，用来先跑通：

- 时间轴（按年，基于 `cod_date`）
- 年度容量表（MWh 衰减）
- 年度收入（拆成与 Excel 同名的三桶：arbitrage / ancillary / capacity 的**简化**算法）
- 年度成本（OPEX + 年度 Post-COD CAPEX 的**简化**口径）
- 现金流 + IRR

它**不是**完整 Excel 模型，也不会复刻所有细节。目标是先把**核心数据流**跑通，再逐步替换/细化每个模块。

### 入口与交互式命令

运行 `main.py` 会：

- 先读取 `inputs/project3_base.json` 跑一遍 **base case** 并打印汇总
- 然后提示你在终端输入**一条** `set` 命令（可留空直接退出）
- 若你输入了命令，会把更新后的输入保存到 `results/inputs_after_command.json` 并再跑一遍
- 打印 before/after 对比（`total_revenue` / `total_cost` / `total_ebitda` / `project_irr`）

运行方式（在项目根目录 `f:\IGC\Project_3`）：

```bash
python main.py
```

`set` 命令示例（由 `app/chat_commands.py` 解析，目前**只支持** `set`）：

- `set availability 0.92`
- `set annual_opex 5000000`
- `set merchant_arbitrage_price_per_kw_month 7.0`
- `set initial_project_cost 170000000`

### 目录结构

- `inputs/project3_base.json`：简化核心模型输入
- `engine/`：核心计算
  - `time_axis.py`：年度时间轴（`build_year_axis` 等）
  - `operations.py`：容量表（MWh 衰减，每年期初/期末/平均）
  - `revenue.py`：年度收入三桶的简化实现（注意有“MWh → kW 等效”的近似，并在代码里写清楚）
  - `opex.py`：年度成本表（OPEX + Post-COD CAPEX 合并到 `total_cost`）
  - `returns.py`：现金流 + IRR
  - `model.py`：`run_simplified_project3_from_json(...)` 串联各模块
- `app/chat_commands.py`：解析/应用 `set` 命令
- `main.py`：运行入口
- `results/`：运行输出
  - `latest_results.json`：base case 的完整结果（会覆盖）
  - `latest_results_after_command.json`：如果你输入了命令，会保存第二次运行的完整结果（会覆盖）
  - `inputs_after_command.json`：如果你输入了命令，会保存更新后的输入（会覆盖）
- `extract_project3_core.py`：从 Excel 抽取/打印关键单元格（辅助用，**不是**运行模型必需）
- `requirements.txt`：当前实现仅使用标准库（无第三方依赖）

### 输入文件字段（`inputs/project3_base.json`）

当前 `engine/model.py` 会要求至少包含这些键（与代码校验一致）：

- `project_name`
- `cod_date`（`YYYY-MM-DD`）
- `operating_years`
- `availability`
- `initial_capacity_mwh`
- `annual_degradation_rate`
- `revenue_swap_price`（**当前收入模块尚未使用**；先保留字段以便后续接 Excel/定价逻辑）
- `merchant_arbitrage_price_per_kw_month`
- `ancillary_price_per_kw_month`
- `capacity_price_per_kw_month`
- `annual_opex`
- `annual_post_cod_capex`
- `initial_project_cost`（会出现在 Year0 的初始投资为负的现金流中）

> 注：`engine/model.py` 里还保留了早期的 `Project3Inputs` / `run_project3` 原型函数（为兼容历史），`main.py` 当前走 `run_simplified_project3_from_json(...)` 这条新链路。

### 与 Excel 的对应关系（高层面）

- `cod_date` + `operating_years`：类似 Excel 的 COD/运营期 → 年序列时间轴
- 容量衰减 + 分桶价格：用最小近似替代 `Project3` 收入区块中的 **net energy arbitrage / ancillary / capacity** 的复杂细节
- `initial_project_cost` + 运营期现金流 + IRR：对应 Project3/Returns 的“看回报”思路，但不含税/融资/工作资本等
