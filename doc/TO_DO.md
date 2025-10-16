## 金融数据仓库建设 To-Do（SMART）

> 适用范围：基于 TuShare 数据源搭建股票/财务/指数/基金主题的数据仓库，面向投研与风控。参考文档：[TuShare 文档](https://tushare.pro/document/2)

### 背景与目标（SMART）
- **S（具体）**：从零建设数据分层（ODS→DWD→DWS→ADS + DIM），打通股票基础、行情、复权、财务、指数/基金等核心主题，并形成看板/报告与因子回测最小闭环。
- **M（可度量）**：以表/任务成功率、质量校验通过率、延迟、回测指标4项为主；详见每周量化验收标准。
- **A（可实现）**：Python + TuShare SDK，配 Airflow/Prefect 调度，落地 PostgreSQL/ClickHouse/Parquet 存储与质量/血缘框架。
- **R（相关性）**：直接服务投研日报、财报季快照与三因子回测；支持风控阈值与异常监测。
- **T（时限）**：6 周内完成最小可用闭环并达标数据 SLA。

### 范围与数据分层
- 分层：`ODS(原始快照) → DWD(清洗明细) → DWS(主题汇总) → ADS(应用服务)`，配套 `DIM(公共维度)`、质量、血缘与元数据。
- 首批主题：股票基础/行情/复权、财务报表与指标、指数与基金。

### 周计划与量化验收（W0 - W5）

#### W0 准备周 — 基础设施与规范
- [ ] 建立项目骨架与分层目录：`ods_*/dwd_*/dws_*/ads_*`、`dim_*`
- [ ] 接入密钥与安全注入方案（环境变量/密钥管理服务）
- [ ] 拉取样本接口 ≥1 天：`stock_basic`、`daily`、`adj_factor`、`fina_indicator`
- [ ] 建库建表（占位/DDL）：`ods_*`、`dwd_*`、`dim_*`
- [ ] 质量校验 ≥5 条（空值、主键重复、交易日对齐、字段范围、接口耗时）
- [ ] 调度器雏形（本地/开发环境日批）
- 里程碑与指标：
  - 单次日行情增量成功；质量报告通过率 ≥95%

#### W1 股票基础域 — 维度与日频明细
- [ ] `dim_security`（含退市/暂停、板块、申万/中证行业映射、生效区间）
- [ ] `dim_trade_calendar`（15 年全量）
- [ ] 行情与复权 ODS→DWD 日批：历史补齐 ≥10 年、日批成功率 ≥98%
- [ ] 投研日报 V0（行业/市场涨跌分布，T+0 出数）

#### W2 财务与指标域 — 统一口径与快照
- [ ] 接入 `income/balancesheet/cashflow/fina_indicator`
- [ ] 统一报告期与披露期；计算 TTM 与 YoY
- [ ] `dws_financial_snapshot` 成型（公司-期），含 TTM/YoY 指标
- [ ] 财报季快照看板 V1（≥10 指标）

#### W3 指数与基金域 — 基准与相对收益
- [ ] 接入 `index_basic/index_daily` 与 `fund_basic/fund_nav`
- [ ] 连续性校验（交易日对齐、停牌/非交易日处理）
- [ ] `dws_index_perf_daily`、`dws_fund_nav_daily`
- [ ] 超额收益日报 V1（相对基准）

#### W4 因子与回测基础 — 三类基准因子
- [ ] 标准化动量/价值/质量三类基本因子产线化（重跑一致性 ≥99%）
- [ ] 回测接口输出：区间收益、最大回撤、胜率、夏普 4 指标
- [ ] 三因子回测可视化 V1

#### W5 质量/血缘/运维可观测性
- [ ] 质量规则库 ≥30 条，覆盖核心表 ≥90%
- [ ] 延迟 P95 < 30min、失败率 < 1%（日任务）
- [ ] 任务/表/字段血缘，错误与延迟告警生效
- [ ] 数据 SLA 看板

### 里程碑与交付物
- M1（W1）：投研日报 V0
- M2（W2）：财报快照 V1（≥10 指标）
- M3（W3）：超额收益日报 V1
- M4（W4）：三因子回测可视化 V1
- M5（W5）：质量/血缘/告警达标

### 数据域与模型清单
- DIM：`dim_security`、`dim_trade_calendar`、`dim_industry`
- ODS→DWD：`*_daily`、`*_adj_factor`、`income`、`balancesheet`、`cashflow`、`fina_indicator`、`index_daily`、`fund_nav`
- DWS：`dws_market_perf_daily`、`dws_financial_snapshot`、`dws_index_perf_daily`、`dws_fund_nav_daily`
- ADS：投研日报、财报季报告、因子回测指标 API

### 质量与治理（持续）
- 每表 ≥5 条校验；严重失败阻断下游
- 展示通过率与异常明细；记录接口耗时与延迟
- 血缘：任务/表/字段级；审计追踪 ID 全链路

### 技术选型与运行
- 采集：TuShare SDK（速率限制、断点续传、重试/降级）
- 存储：PostgreSQL 或 ClickHouse；历史沉淀 Parquet
- 调度：Airflow 或 Prefect（本地开发可用计划任务）
- 统一口径：时间/币种/单位/行业口径版本管理

### 风险与应对
- 限频与网络：速率限制 + 重试 + 失败片段标记
- 口径差异：行业版本与财务口径生效区间建模
- 历史补数：分片回填 + 校验后标记完成
- 合规：最小必要字段；密钥不入仓

### 验收标准（汇总）
- 成功率：核心日批 ≥98%，质量通过率 ≥95%
- 延迟：P95 < 30min；失败率 < 1%
- 应用：日报/快照/回测接口按周里程碑交付

### 运行与调度示例（本地）
- Windows PowerShell（示例）
  - 创建虚拟环境：
    - `python -m venv .venv`
    - `.\.venv\Scripts\Activate.ps1`
  - 安装依赖（示意）：
    - `pip install tushare pandas sqlalchemy clickhouse-driver prefect`
  - 运行日批任务（示意）：
    - `python tools\run_daily_job.py -t daily -d 2025-01-02`
- *nix Shell（示例）
  - `python3 -m venv .venv`
  - `source .venv/bin/activate`
  - `pip install tushare pandas sqlalchemy clickhouse-driver prefect`
  - `python tools/run_daily_job.py -t daily -d 2025-01-02`

### 变更记录
- v0.1（本次）：创建 SMART 计划与 6 周 To-Do、验收指标与里程碑。
