# A 股低市盈率策略的超额收益与统计推断

研究样本覆盖 2017 年 1 月至 2026 年 10 月。主分析采用 [118 个月的收益表](data/processed/excess_returns.csv) 中的 `excess_ret_net`，即延迟执行的策略净收益减去历史沪深 300 成分等权基准毛收益。

| 研究环节 | 报告与代码 |
| --- | --- |
| 数据采集与组合回测 | [回测报告源文件](reports/value_strategy_report.Rmd) · [采集与回测脚本](scripts/) |
| 成员 A · 数据核查与基础诊断 | [数据说明](member%20A/数据说明与基础诊断.md) · [统计分析接口](member%20A/统计分析数据接口.md) · [Python 脚本](member%20A/scripts/04_basic_analysis.py) |
| 成员 C · 实证推断与检验功效 | [图文报告](member_C/README.md) · [离线 HTML](member_C/report.html) · [R Markdown](member_C/report.Rmd) · [实验结果](member_C/results/) |

## 成员 C 的主要结果与复现

样本月均净超额收益为 **0.2543%**。普通 t、Newey–West、移动区块与平稳 Bootstrap 的单侧 95% 下限均低于零，尚无充分证据说明总体月均超额收益为正。报告还比较了参数敏感性、四项稳健性检验、不同样本量下的功效和 60 个月滚动决策。

成员 C 的实现使用 R，读取与成员 A 相同的月表。安装 R 4.2 或更高版本、ggplot2、knitr、rmarkdown 和 Pandoc 后，从仓库根目录执行以下命令即可重算，无需解压原始日线。

```sh
cd member_C
Rscript run.R
```

## 数据采集与低估值投资策略

下文记录基准回测。表中的月度毛超额尚未扣费，统计推断以页首的净超额口径为准。

## 本次运行结果

2026-11-16 完成真实数据采集：607 只股票、769,384 行股票日线、40 期历史股票池；输出 2017-01 至 2026-10 共 118 个月，主收益列无缺失，每期选股 30 只，持仓信号共 1,200 条。

默认延后执行版本的后复权口径理论组合结果如下，均未作显著性判断：

| 指标 | 数值 |
| --- | --- |
| 策略毛收益年化 | 5.50% |
| 策略扣费收益年化 | 5.36% |
| 历史成分等权基准年化 | 2.62% |
| 沪深 300 价格指数年化 | 1.91% |
| 月度毛超额均值 | 0.2652% |
| 月度毛超额样本标准差 | 4.2061% |
| 等权基准与价格指数月收益相关系数 | 0.9445 |

已核查 3 只股票的复权收益与 5 只股票的财务公告日样本，并修复 3 期成分股遗漏。当前行业快照及理论成交的限制见下文，特别是 2019-04-01 格力停牌的执行假设。

## 策略与输出

使用 **沪深 300 低市盈率等权策略**：每季度末取当日历史沪深 300 成分，剔除金融、ST、停牌、PE 缺失或非正的股票，按 `1 / peTTM` 从高到低选 30 只，信号等权 1/30，季度中间不再平衡。若 PE 相同，按股票代码排序，保证重复运行结果一致。行业缺失的股票不进入策略，保留在基准中。

主基准是相同历史股票池的 300 只股票等权组合，不剔除金融等股票，季度中间权重随价格漂移。辅助基准是沪深 300 价格指数。策略和主基准统一使用 BaoStock 后复权价格；这是一种调整价格收益口径，不能直接等同于严格的现金分红再投资总收益。

- `data/processed/excess_returns.csv`：**默认分析文件**，118 个月，2017-01 至 2026-10；季度末形成信号，下一交易日收盘执行，执行前一天的收益仍归旧持仓。
- `data/processed/excess_returns_same_close.csv`：交接规则的同日收盘理想化版本。它假设按已知当日收盘估值在相同收盘价成交，存在可执行性问题，供与交接文档核对。
- `data/processed/excess_returns_for_R.csv`：月份与超额收益的两列表，可直接交给负责统计分析的组员。
- `holdings.csv`：40 个季度末的选股信号、PE、EP、名次、目标权重、行业；这张表的 `rebal_date` 是信号日期，实际执行日期查 `trades.csv`。
- `trades.csv`：信号日、执行日、买卖比例、换手率、成本；`benchmark_trades.csv` 为主基准的理论调仓记录。
- `daily_nav.csv`：每日毛净值和扣费净值。
- `price_coverage.csv`：逐只股票的所需持有区间、请求区间、实际起止日期与退市日期；存续股票的行情被截断时停止生成收益。
- `execution_checks.csv`：每条目标持仓在执行日的交易状态，区分理论收盘价成交与实际可成交性。
- `checks.md`：覆盖、成分公告、收益、公告日、基准和描述统计的数字化核查，以及不能忽略的限制。
- `summary.json`、`autocorrelation.csv`、`rolling_12m.csv`：后续统计分析可直接读入的数据。
- `financial_audit.csv`、`return_audit.csv`、`universe_checks.csv`、`constituent_announcement_audit.csv`：核查的逐项依据。

所有收益均以小数表示，`0.01` 表示 1%。超额收益是策略月收益减主基准月收益；它不是收益比，也不是对数收益。

辅助价格指数若接口不可用，`index_ret` 留空，原因为 `data/raw/index_unavailable.txt`；主策略与等权基准照常计算，统计报告会记录辅助指数实际覆盖月数，不把缺失当作零收益。

| 主文件列 | 含义 |
| --- | --- |
| month | 收益月份 YYYY-MM |
| port_ret | 策略毛月收益 |
| port_ret_net | 策略扣费月收益 |
| bench_ret | 历史成分等权基准毛月收益 |
| excess_ret | port_ret − bench_ret |
| excess_ret_net | port_ret_net − bench_ret |
| index_ret | 沪深 300 价格指数月收益 |
| n_hold | 月末正权重持仓数 |
| turnover | 当月调仓的半换手率；无调仓为 0 |

## 还原原始数据

仓库将原始快照打包为 `data/raw-01.zip 至 data/raw-09.zip`。下载或克隆仓库后，在项目根目录执行以下命令，即可恢复 `data/raw/`。直接分析 `data/processed/` 下的月度数据或查看 HTML 报告无需解压。

```bash
for part in data/raw-*.zip; do python3 -m zipfile -e "$part" data; done
```

## 重跑

在本目录下执行：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/01_download.py
.venv/bin/python scripts/02_build_strategy.py
.venv/bin/python scripts/02_build_strategy.py --same-close
.venv/bin/python scripts/03_checks.py
.venv/bin/python scripts/test_strategy.py
```

环境已建立在 `.venv/` 中。PyPI 包版本为 `baostock==0.9.4`，其模块内版本字符串为 `00.9.40`；二者不要混淆。

下载需要互联网；BaoStock 接口无需注册，不应多进程或并发运行。每个原始文件请求完成即写盘，下次运行自动跳过。若要更新原始快照，先移走待更新文件，再重跑；不要在回测途中替换原始数据。日历、40 期成分、所有历史成分的日线、行业、证券基本信息、指数行情以及抽查所需财务/分红/复权因子均保存在 `data/raw/`。日线覆盖每只股票第一次进入季度股票池至最后一次进入后下一季度执行日的区间，抽查股票保留全样本日线；这足以计算持有期收益，不要求下载未进入研究股票池的其他年份。`requests.jsonl` 记录实际请求参数、时间与返回行数。

代码绕开旧 SDK 的 pandas `DataFrame.append`，使用逐行读取；将单页容量设置为 100000，避免旧 SDK 的分页协议兼容问题。空响应不会伪造数据或写成有效缓存；异常最多重试三次。

## 计算约定与限制

1. **时间与未来信息**：成分按历史日期查询，并要求返回的 `updateDate` 不晚于信号日。默认延后一个交易日收盘执行，2016-12-30 的初始持仓在研究样本开始前建立。财务公告日抽查仅提供有限证据，不能证明供应商 PE 的全量历史没有事后修订；若检查有大偏差，必须把结果称为探索性回测，不能据此作无未来信息的结论。
2. **估值与价格**：信号用 API 返回的 `peTTM`；收益用 `adjustflag=1` 的后复权收盘价。不要用后复权收盘价与未复权每股收益自行计算 PE；核查专门另取不复权价格。
3. **行业**：使用当前证监会行业快照，按 `industry` 的 J 前缀及金融行业名称剔除金融。存在历史行业变更偏差；空行业明确剔除并记录数量，这可能使历史已退市股票更容易被剔除，形成额外的筛选偏差。
4. **持仓与现金**：以份额固定模拟季度内权重漂移；价格仅前向填充，不后向填充。停牌收益为零；退市按最后价冻结至下次调仓，等价于按最后价变现持有无息现金。没有逐笔还原换股合并和清算损失。
5. **成交假设**：策略在信号日排除停牌股；执行模型仍假设可按指定收盘价成交，未建模执行日临时停牌、涨跌停排队和市场冲击。本次数据中，2019-03-29 信号选中的格力电器在 2019-04-01 执行日停牌；该次仍按参考收盘价理想化调仓，见 `execution_checks.csv`。因此主文件是理论组合回测，不能视为逐笔可成交的账户收益。包含停牌成分的主基准同样是理论组合。
6. **交易成本**：半换手率为 `sum(abs(目标权重 − 调仓前漂移权重))/2`。实际成本按买卖两边分别计算：`0.0003 × (买入比例 + 卖出比例) + 卖出税率 × 卖出比例`，税率在 2023-08-28 从 0.001 变为 0.0005。扣费发生在执行当月；净值逐次乘以 `1 − 当次成本`。样本开始前初始建仓费记录在交易表，不计入 2017-01 的收益。
7. **复权收益**：[BaoStock 官方说明](https://www.baostock.com/helpdocs/pdf/BaoStock复权因子简介.pdf)明确使用涨跌幅复权法。这与现金分红到账后的持有收益不完全一致，报告不得把它误称为精确总回报。
8. **统计口径**：均值和样本标准差基于月度超额。12 个月滚动超额为两组合各自复合 12 个月收益之差。等权基准与市值加权指数相关系数低于 0.9、或年化收益差异不等于股息率，均需解释，不能为了达到阈值改数据。

## 在 R 中读取

```r
d <- read.csv("data/processed/excess_returns.csv")
stopifnot(nrow(d) == 118, !anyNA(d$excess_ret))
dates <- as.Date(paste0(d$month, "-01"))
x <- d$excess_ret
x_net <- d$excess_ret_net
```

如后续组员需要严格两列表，使用 `d[c("month", "excess_ret")]` 即可。执行日延后版本的收益月份仍是自然月，季度信号表与实际交易表需一起保留。

## 参考

- [BaoStock API 文档](https://www.baostock.com/baostock/index.php/Python_API文档)
- [BaoStock 复权因子说明](https://www.baostock.com/helpdocs/pdf/BaoStock复权因子简介.pdf)
- [上交所 2016 年第二次定期调整公告](https://www.sse.com.cn/market/sseindex/diclosure/c/c_20161128_4207421.shtml)
- [沪深 300 指数编制方案](https://oss-ch.csindex.com.cn/static/html/csindex/public/uploads/indices/detail/files/zh_CN/000300_Index_Methodology_cn.pdf)

这是课程的数据采集与策略实现案例，不根据历史收益调整持仓数、季度频率或选股阈值。

## 已发现并修正的数据源问题

BaoStock 的 `2021-06-30`、`2021-12-31`、`2022-12-30` 快照分别遗漏 25、28、15 对已完成的指数调整。直接使用会把错误的股票池带入后续季度收益。

原始快照保持不变，`config/constituent_corrections.csv` 保存 136 条加入/剔除记录及公告日期、生效日期、证据发布日期、来源，`data/raw/` 中保留同名副本。`common.constituents()` 在信号日仅应用已公开且已生效的调整。后一期接口快照用于验证重建是否一致，不参与决定当期股票池。重建环境时保留 `config/` 中的人工核查依据。

依据包括：[2021-05 上交所公告](https://www.sse.com.cn/market/sseindex/diclosure/c/c_20210528_5476672.shtml)与[当时转载的完整中证表](https://blog.sina.com.cn/s/blog_3f172d630102z2qx.html)、[华泰期货 2021-12-09 报告第 3 页表 3](https://www.htfc.com/wz_upload/png_upload/20211209/163900625821236d931.pdf)、[2022-11 报道中的中证官网截图](https://stock.jrj.com.cn/2022/11/26191537168991.shtml)。2022 年原始截图另存于 `data/raw/csi_20221125_announcement.png`。

如供应商以后修复这三期快照，代码在发现原始成分已经包含全部调入且不含调出股票时不会重复应用。修正导致股票所需行情区间变长时，下载器会根据请求记录自动补取较长区间。

## R Markdown 与 HTML 报告

- `reports/value_strategy_report.Rmd`：报告源文件，涵盖数据采集、股票池修正、策略规则、成本、回测结果和数据局限；指标和图表由 R 从已保存的 CSV 重新计算。
- `reports/value_strategy_report.html`：已生成的自包含 HTML，可直接离线打开，含目录、折叠代码、累计收益对比图和月末回撤图。
- `reports/figures/cumulative_returns.png`：策略毛收益、扣费后收益与历史成分等权基准的累计收益对比图。
- `reports/performance_metrics.csv`：报告采用的收益与风险指标。

在项目目录执行以下命令重新生成报告（需要 R、Pandoc，以及 `rmarkdown`、`knitr`、`ggplot2` 包）：

```sh
Rscript scripts/render_report.R
```

编织报告只读取现有数据，不重新下载行情。累计收益使用每个组合自身的月收益复合；最大回撤按月末净值计算。HTML 已嵌入图形和样式，文末外部资料链接需要联网访问。
