# 118 个月的回测，能证明低市盈率策略跑赢基准吗？

成员 C · [离线 HTML](report.html) · [报告源文件](report.Rmd) · [结果表](results)

在仓库根目录执行以下命令。需要 R 4.2+、ggplot2、knitr、rmarkdown 和 Pandoc。直接读取已提交的月度 CSV，无需解压日线。

    cd member_C
    Rscript run.R




> **结论**　策略扣费后累计收益 67.14%，历史成分等权基准为 28.95%。月均超额为 0.2543%，四种方法都无法在 5% 水平拒绝零或负均值。若真实月均超额为 0.25%，在拟合的 AR(3) 情形下，118 个月识别出正收益的概率仅为 6.2% 至 22.7%。

## 01　先分清累计收益与统计证据

累计收益分别由两条净值路径复利得到，描述这一次投资经历。推断对象是每月策略净收益减去同期基准毛收益的算术均值 μ。118 个月的样本标准差为 4.2045%，普通标准误约 0.3871%，观测均值只相当于 0.657 个标准误。即使累计收益差达 38.19 个百分点，月均优势仍可能被随机波动掩盖。

研究假设为 H₀：μ ≤ 0，H₁：μ > 0。若单侧 95% 下限严格大于 0，则拒绝 H₀。双侧区间用于描述不确定性，区间长度以百分点计。此处直接使用 118 个单月观测，107 个重叠年度窗口属于另一项推断问题。

<table>
 <thead>
  <tr>
   <th style="text-align:left;"> 方法 </th>
   <th style="text-align:left;"> 均值 </th>
   <th style="text-align:left;"> 双侧下端 </th>
   <th style="text-align:left;"> 双侧上端 </th>
   <th style="text-align:left;"> 单侧下限 </th>
   <th style="text-align:right;"> 长度 </th>
   <th style="text-align:left;"> 判定 </th>
  </tr>
 </thead>
<tbody>
  <tr>
   <td style="text-align:left;"> t </td>
   <td style="text-align:left;"> 0.2543% </td>
   <td style="text-align:left;"> -0.5123% </td>
   <td style="text-align:left;"> 1.0208% </td>
   <td style="text-align:left;"> -0.3875% </td>
   <td style="text-align:right;"> 1.5331 </td>
   <td style="text-align:left;"> 不拒绝 </td>
  </tr>
  <tr>
   <td style="text-align:left;"> Newey-West </td>
   <td style="text-align:left;"> 0.2543% </td>
   <td style="text-align:left;"> -0.3137% </td>
   <td style="text-align:left;"> 0.8223% </td>
   <td style="text-align:left;"> -0.2224% </td>
   <td style="text-align:right;"> 1.1360 </td>
   <td style="text-align:left;"> 不拒绝 </td>
  </tr>
  <tr>
   <td style="text-align:left;"> MBB </td>
   <td style="text-align:left;"> 0.2543% </td>
   <td style="text-align:left;"> -0.3656% </td>
   <td style="text-align:left;"> 0.6635% </td>
   <td style="text-align:left;"> -0.2901% </td>
   <td style="text-align:right;"> 1.0291 </td>
   <td style="text-align:left;"> 不拒绝 </td>
  </tr>
  <tr>
   <td style="text-align:left;"> Stationary </td>
   <td style="text-align:left;"> 0.2543% </td>
   <td style="text-align:left;"> -0.3524% </td>
   <td style="text-align:left;"> 0.8704% </td>
   <td style="text-align:left;"> -0.2616% </td>
   <td style="text-align:right;"> 1.2228 </td>
   <td style="text-align:left;"> 不拒绝 </td>
  </tr>
</tbody>
</table>

![plot of chunk forest](figures/forest-1.png)

图 1　线段为双侧 95% 区间，圆点为原样本均值，三角为单侧下限。普通 t 使用 117 个自由度，单侧 p 值约 0.256。四个三角都在零线左侧，尚不能确认长期均值为正，也无法据此断定策略无效。

**计算约定**　Newey–West 用 Bartlett 权重、4 阶滞后、自协方差分母 n 和正态分位数。移动区块法（MBB）抽取有重叠的连续 6 个月区块，末块截短。平稳 Bootstrap（Stationary）允许首尾循环，区块长度服从均值为 6 的几何分布。两者均取 9,999 次重抽均值的 2.5%、97.5% 和 5% 分位数，使用 R 默认 type 7，主表种子 20261221。初算未指定随机种子，重抽端点有小幅差异。

## 02　结论会随参数改变吗？

Newey–West 取 1、3、4、6、12 阶。两种 Bootstrap 交叉使用 3、6、9、12 个月与 999、1,999、4,999、9,999 次重抽。37 组下限均小于零。

![plot of chunk sensitivity](figures/sensitivity-1.png)

图 2　固定重抽次数为 9,999，区间长度极差依次为 Newey–West 0.3254、移动区块 0.2946、平稳法 0.0496 个百分点。按这一标准，滞后阶数影响最大。若把重抽次数也纳入，移动区块极差增至 0.3618 个百分点，超过 Newey–West。改变次数主要影响分位数的模拟误差，单个种子下的极差不能当作一般性排名。

**为什么移动区块区间偏左？** 以长度 6 为例，首月只出现在一个完整候选块里，中间月份最多出现在六个块里。这个样本首尾月份被低估权重后，计入末块截短的条件重抽均值期望只有 0.1380%，低于原均值 0.2543%。百分位区间中点约 0.1490%，还受到分布偏斜和有限重抽的影响。平稳法循环抽样使各位置边际等权。

**为什么区间反而变窄？** 前三阶样本自相关约为 −0.122、−0.110、−0.167。均值方差取决于各月方差和跨月协方差之和，负协方差会抵消部分波动。Newey–West 在这里得到更小的长期方差估计，正相关占优时则可能相反。较窄也可能伴随覆盖不足，需结合模拟判断。

## 03　四项稳健性检查

<table>
 <thead>
  <tr>
   <th style="text-align:left;"> 情形 </th>
   <th style="text-align:left;"> 月均 </th>
   <th style="text-align:left;"> t 下限 </th>
   <th style="text-align:left;"> NW 下限 </th>
   <th style="text-align:left;"> MBB 下限 </th>
   <th style="text-align:left;"> 平稳法下限 </th>
  </tr>
 </thead>
<tbody>
  <tr>
   <td style="text-align:left;"> 延迟净收益 </td>
   <td style="text-align:left;"> 0.2543% </td>
   <td style="text-align:left;"> -0.3875% </td>
   <td style="text-align:left;"> -0.2224% </td>
   <td style="text-align:left;"> -0.2901% </td>
   <td style="text-align:left;"> -0.2616% </td>
  </tr>
  <tr>
   <td style="text-align:left;"> 延迟毛收益 </td>
   <td style="text-align:left;"> 0.2652% </td>
   <td style="text-align:left;"> -0.3767% </td>
   <td style="text-align:left;"> -0.2115% </td>
   <td style="text-align:left;"> -0.2791% </td>
   <td style="text-align:left;"> -0.2507% </td>
  </tr>
  <tr>
   <td style="text-align:left;"> 同日净收益 </td>
   <td style="text-align:left;"> 0.2692% </td>
   <td style="text-align:left;"> -0.3726% </td>
   <td style="text-align:left;"> -0.2111% </td>
   <td style="text-align:left;"> -0.2820% </td>
   <td style="text-align:left;"> -0.2473% </td>
  </tr>
  <tr>
   <td style="text-align:left;"> 前59个月 </td>
   <td style="text-align:left;"> 0.0237% </td>
   <td style="text-align:left;"> -0.8134% </td>
   <td style="text-align:left;"> -0.6293% </td>
   <td style="text-align:left;"> -0.6703% </td>
   <td style="text-align:left;"> -0.7115% </td>
  </tr>
  <tr>
   <td style="text-align:left;"> 后59个月 </td>
   <td style="text-align:left;"> 0.4848% </td>
   <td style="text-align:left;"> -0.5066% </td>
   <td style="text-align:left;"> -0.2285% </td>
   <td style="text-align:left;"> -0.3612% </td>
   <td style="text-align:left;"> -0.2163% </td>
  </tr>
  <tr>
   <td style="text-align:left;"> 双端缩尾 </td>
   <td style="text-align:left;"> 0.2122% </td>
   <td style="text-align:left;"> -0.3810% </td>
   <td style="text-align:left;"> -0.2427% </td>
   <td style="text-align:left;"> -0.3084% </td>
   <td style="text-align:left;"> -0.2749% </td>
  </tr>
</tbody>
</table>

- **交易成本**　扣费使月均超额减少约 1.10 个基点，基准始终采用毛收益。
- **执行时点**　同日收盘成交的净超额略高，但依赖当日收盘估值，保留下一交易日执行为主结果。
- **样本分段**　2017 年 1 月至 2021 年 11 月与 2021 年 12 月至 2026 年 10 月各 59 个月。后段均值明显较高，两段都未显著，不能据此确认结构突变。
- **极端值**　把低于 −7.46% 和高于 8.67% 的月超额截至样本 2.5% 和 97.5% 分位点，保留时间顺序。均值降至 0.2122%，符号和检验判定不变。缩尾改变了估计对象，仅作敏感性诊断。

## 04　十年样本能识别多大的优势？

每组模拟 1,000 条序列，每条内部重抽 499 次以控制计算量。两个模型均使用真实月波动率 4.2045%。IID 为独立正态，AR(3) 用 Yule–Walker 拟合前三阶系数（−0.164、−0.155、−0.204），按理论自相关调整创新方差，预热 200 期。两者用于情景对照，均未模拟厚尾或波动聚集。

各方法下限具有位置等变性，给整条零均值序列加 μ 时，下限也增加 μ。因此同一条路径可以比较所有效应量。功效为下限大于零的比例，单格蒙特卡洛标准误最多 1.58 个百分点。

![plot of chunk sample-power](figures/sample-power-1.png)

图 3　虚线为 80% 功效。即便延长到 600 个月，真实均值为 0.25% 时，两种模型下四种方法都没有达到目标。

![plot of chunk effect-power](figures/effect-power-1.png)

图 4　固定 118 个月。横坐标为零时显示误拒率，正值时显示功效。

<table>
 <thead>
  <tr>
   <th style="text-align:left;"> 模型 </th>
   <th style="text-align:left;"> 方法 </th>
   <th style="text-align:left;"> 误拒率 </th>
   <th style="text-align:left;"> 0.25% </th>
   <th style="text-align:left;"> 0.50% </th>
   <th style="text-align:left;"> 0.75% </th>
   <th style="text-align:left;"> 1.00% </th>
  </tr>
 </thead>
<tbody>
  <tr>
   <td style="text-align:left;"> AR3 </td>
   <td style="text-align:left;"> MBB </td>
   <td style="text-align:left;"> 3.5% </td>
   <td style="text-align:left;"> 22.6% </td>
   <td style="text-align:left;"> 57.2% </td>
   <td style="text-align:left;"> 86.5% </td>
   <td style="text-align:left;"> 98.8% </td>
  </tr>
  <tr>
   <td style="text-align:left;"> AR3 </td>
   <td style="text-align:left;"> Newey-West </td>
   <td style="text-align:left;"> 3.0% </td>
   <td style="text-align:left;"> 19.9% </td>
   <td style="text-align:left;"> 55.1% </td>
   <td style="text-align:left;"> 85.8% </td>
   <td style="text-align:left;"> 98.1% </td>
  </tr>
  <tr>
   <td style="text-align:left;"> AR3 </td>
   <td style="text-align:left;"> Stationary </td>
   <td style="text-align:left;"> 3.9% </td>
   <td style="text-align:left;"> 22.7% </td>
   <td style="text-align:left;"> 58.2% </td>
   <td style="text-align:left;"> 87.1% </td>
   <td style="text-align:left;"> 98.5% </td>
  </tr>
  <tr>
   <td style="text-align:left;"> AR3 </td>
   <td style="text-align:left;"> t </td>
   <td style="text-align:left;"> 0.5% </td>
   <td style="text-align:left;"> 6.2% </td>
   <td style="text-align:left;"> 28.9% </td>
   <td style="text-align:left;"> 66.3% </td>
   <td style="text-align:left;"> 92.0% </td>
  </tr>
  <tr>
   <td style="text-align:left;"> IID </td>
   <td style="text-align:left;"> MBB </td>
   <td style="text-align:left;"> 7.0% </td>
   <td style="text-align:left;"> 18.1% </td>
   <td style="text-align:left;"> 41.0% </td>
   <td style="text-align:left;"> 65.6% </td>
   <td style="text-align:left;"> 85.2% </td>
  </tr>
  <tr>
   <td style="text-align:left;"> IID </td>
   <td style="text-align:left;"> Newey-West </td>
   <td style="text-align:left;"> 5.9% </td>
   <td style="text-align:left;"> 19.2% </td>
   <td style="text-align:left;"> 41.0% </td>
   <td style="text-align:left;"> 65.6% </td>
   <td style="text-align:left;"> 84.5% </td>
  </tr>
  <tr>
   <td style="text-align:left;"> IID </td>
   <td style="text-align:left;"> Stationary </td>
   <td style="text-align:left;"> 7.6% </td>
   <td style="text-align:left;"> 20.7% </td>
   <td style="text-align:left;"> 43.1% </td>
   <td style="text-align:left;"> 66.9% </td>
   <td style="text-align:left;"> 86.1% </td>
  </tr>
  <tr>
   <td style="text-align:left;"> IID </td>
   <td style="text-align:left;"> t </td>
   <td style="text-align:left;"> 5.2% </td>
   <td style="text-align:left;"> 17.2% </td>
   <td style="text-align:left;"> 39.2% </td>
   <td style="text-align:left;"> 62.5% </td>
   <td style="text-align:left;"> 83.3% </td>
  </tr>
</tbody>
</table>

在 AR(3) 下，普通 t 的误拒率仅 0.5%，非常保守。IID 下平稳法误拒率达 7.6%，高于名义 5%。方法间拒绝率差异部分来自检验松紧，不能直接把最高功效解释为最佳方法。

### 首次达到 80% 功效的样本月数

<table>
 <thead>
  <tr>
   <th style="text-align:left;"> 模型 </th>
   <th style="text-align:left;"> 方法 </th>
   <th style="text-align:left;"> 0.25% </th>
   <th style="text-align:right;"> 0.50% </th>
   <th style="text-align:right;"> 0.75% </th>
   <th style="text-align:right;"> 1.00% </th>
  </tr>
 </thead>
<tbody>
  <tr>
   <td style="text-align:left;"> AR3 </td>
   <td style="text-align:left;"> MBB </td>
   <td style="text-align:left;"> 未达到 </td>
   <td style="text-align:right;"> 240 </td>
   <td style="text-align:right;"> 118 </td>
   <td style="text-align:right;"> 60 </td>
  </tr>
  <tr>
   <td style="text-align:left;"> AR3 </td>
   <td style="text-align:left;"> Newey-West </td>
   <td style="text-align:left;"> 未达到 </td>
   <td style="text-align:right;"> 240 </td>
   <td style="text-align:right;"> 118 </td>
   <td style="text-align:right;"> 60 </td>
  </tr>
  <tr>
   <td style="text-align:left;"> AR3 </td>
   <td style="text-align:left;"> Stationary </td>
   <td style="text-align:left;"> 未达到 </td>
   <td style="text-align:right;"> 240 </td>
   <td style="text-align:right;"> 118 </td>
   <td style="text-align:right;"> 60 </td>
  </tr>
  <tr>
   <td style="text-align:left;"> AR3 </td>
   <td style="text-align:left;"> t </td>
   <td style="text-align:left;"> 未达到 </td>
   <td style="text-align:right;"> 360 </td>
   <td style="text-align:right;"> 240 </td>
   <td style="text-align:right;"> 118 </td>
  </tr>
  <tr>
   <td style="text-align:left;"> IID </td>
   <td style="text-align:left;"> MBB </td>
   <td style="text-align:left;"> 未达到 </td>
   <td style="text-align:right;"> 600 </td>
   <td style="text-align:right;"> 240 </td>
   <td style="text-align:right;"> 118 </td>
  </tr>
  <tr>
   <td style="text-align:left;"> IID </td>
   <td style="text-align:left;"> Newey-West </td>
   <td style="text-align:left;"> 未达到 </td>
   <td style="text-align:right;"> 600 </td>
   <td style="text-align:right;"> 240 </td>
   <td style="text-align:right;"> 118 </td>
  </tr>
  <tr>
   <td style="text-align:left;"> IID </td>
   <td style="text-align:left;"> Stationary </td>
   <td style="text-align:left;"> 未达到 </td>
   <td style="text-align:right;"> 600 </td>
   <td style="text-align:right;"> 240 </td>
   <td style="text-align:right;"> 118 </td>
  </tr>
  <tr>
   <td style="text-align:left;"> IID </td>
   <td style="text-align:left;"> t </td>
   <td style="text-align:left;"> 未达到 </td>
   <td style="text-align:right;"> 600 </td>
   <td style="text-align:right;"> 240 </td>
   <td style="text-align:right;"> 118 </td>
  </tr>
</tbody>
</table>

表中只比较 36、60、118、240、360、600 个月这六档，未达到表示所测网格全部低于 80%。在 0.50% 月均优势下，AR(3) 的三种依赖校正方法首次达标为 240 个月，IID 则为 600 个月。临界点受模拟误差和模型假设影响，不宜解读为精确最低样本量。

## 05　把置信下限用作调仓信号

从 2022 年 1 月开始，每月只用之前 60 个月计算单侧下限。下限为正才在下月采用价值组合，否则持有等权基准。共 58 次决策，不使用当月实现收益选仓。

![plot of chunk signals](figures/signals-1.png)

图 5　四条线始终低于零，最接近触发的是 Newey–West，最高下限仍为 −0.223%。因此四条动态净值曲线与基准完全重合。

<table>
 <thead>
  <tr>
   <th style="text-align:left;"> 方案 </th>
   <th style="text-align:right;"> 价值月数 </th>
   <th style="text-align:right;"> 切换次数 </th>
   <th style="text-align:left;"> 累计 </th>
   <th style="text-align:left;"> 年化 </th>
   <th style="text-align:left;"> 年化波动 </th>
   <th style="text-align:left;"> 最大回撤 </th>
  </tr>
 </thead>
<tbody>
  <tr>
   <td style="text-align:left;"> t </td>
   <td style="text-align:right;"> 0 </td>
   <td style="text-align:right;"> 0 </td>
   <td style="text-align:left;"> -3.57% </td>
   <td style="text-align:left;"> -0.75% </td>
   <td style="text-align:left;"> 18.80% </td>
   <td style="text-align:left;"> -30.35% </td>
  </tr>
  <tr>
   <td style="text-align:left;"> Newey-West </td>
   <td style="text-align:right;"> 0 </td>
   <td style="text-align:right;"> 0 </td>
   <td style="text-align:left;"> -3.57% </td>
   <td style="text-align:left;"> -0.75% </td>
   <td style="text-align:left;"> 18.80% </td>
   <td style="text-align:left;"> -30.35% </td>
  </tr>
  <tr>
   <td style="text-align:left;"> MBB </td>
   <td style="text-align:right;"> 0 </td>
   <td style="text-align:right;"> 0 </td>
   <td style="text-align:left;"> -3.57% </td>
   <td style="text-align:left;"> -0.75% </td>
   <td style="text-align:left;"> 18.80% </td>
   <td style="text-align:left;"> -30.35% </td>
  </tr>
  <tr>
   <td style="text-align:left;"> Stationary </td>
   <td style="text-align:right;"> 0 </td>
   <td style="text-align:right;"> 0 </td>
   <td style="text-align:left;"> -3.57% </td>
   <td style="text-align:left;"> -0.75% </td>
   <td style="text-align:left;"> 18.80% </td>
   <td style="text-align:left;"> -30.35% </td>
  </tr>
  <tr>
   <td style="text-align:left;"> Value </td>
   <td style="text-align:right;"> 58 </td>
   <td style="text-align:right;"> 0 </td>
   <td style="text-align:left;"> 23.78% </td>
   <td style="text-align:left;"> 4.51% </td>
   <td style="text-align:left;"> 19.98% </td>
   <td style="text-align:left;"> -20.01% </td>
  </tr>
  <tr>
   <td style="text-align:left;"> Benchmark </td>
   <td style="text-align:right;"> 0 </td>
   <td style="text-align:right;"> 0 </td>
   <td style="text-align:left;"> -3.57% </td>
   <td style="text-align:left;"> -0.75% </td>
   <td style="text-align:left;"> 18.80% </td>
   <td style="text-align:left;"> -30.35% </td>
  </tr>
</tbody>
</table>

同期一直持有价值组合（Value）赚取 23.78%，等权基准（Benchmark）及四种动态方案均亏损 3.57%。严格门槛在短窗口下错过了这段上涨。月均值显著性检验没有直接衡量下月收益的可预测性。回测未另计组合切换摩擦，本期没有实际切换。

## 研究边界与复现

沿用成员 A 的理论成交、行业快照及退市处理假设。所有检验为逐项名义 5%，多项探索结果未经多重比较调整。核心结论限于这条样本和给定模拟机制。完整参数表、逐月决策、净值与功效标准误见 results 目录。运行 run.R 从原始月表重算全部结果。

