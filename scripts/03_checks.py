"""Numerical quality report with explicit unresolved issues, no silent passes."""
import json
import hashlib
import numpy as np
from common import *

def financial_audit():
    rows = []
    for code in ['sh.600000','sh.600019','sh.600519','sz.000001','sz.000651']:
        ps = list(RAW.glob(f'profit_{code}_*.parquet'))
        if not ps:
            continue
        profit = numeric(pd.concat([read(p) for p in ps]), ['epsTTM'])
        profit['pubDate'] = pd.to_datetime(profit.pubDate)
        profit['statDate'] = pd.to_datetime(profit.statDate)
        bars = numeric(read(RAW/f'{code}_audit_unadjusted.parquet'), ['close','peTTM'])
        adjusted = numeric(read(RAW/f'{code}_adjusted.parquet'), ['peTTM'])
        for dt in ['2019-03-29','2019-04-30']:
            known = profit.loc[profit.pubDate.le(pd.Timestamp(dt))].sort_values(['statDate','pubDate'])
            bar = bars.loc[bars.date.eq(dt)]
            if known.empty or bar.empty:
                continue
            p, b = known.iloc[-1], bar.iloc[0]
            ep = p.epsTTM/b.close
            vendor = 1/b.peTTM
            adjusted_pe = adjusted.loc[adjusted.date.eq(dt),'peTTM'].iloc[0]
            rows.append(dict(code=code,date=dt,pubDate=str(p.pubDate.date()),statDate=str(p.statDate.date()),
                             epsTTM=p.epsTTM,close=b.close,ep_asof=ep,ep_vendor=vendor,
                             pe_adjustment_relative_difference=abs(adjusted_pe-b.peTTM)/abs(b.peTTM),
                             relative_difference=abs(ep-vendor)/abs(ep) if ep else np.nan))
    df = pd.DataFrame(rows)
    df.to_csv(OUT/'financial_audit.csv', index=False)
    return df

def return_audit():
    rows = []
    for code in ['sh.600000','sh.600519','sz.000651']:
        year = '2019' if code == 'sz.000651' else '2018'
        div = read(RAW/f'dividend_{code}_{year}.parquet')
        raw = numeric(read(RAW/f'{code}_unadjusted.parquet'), ['close','preclose','pctChg'])
        adj = numeric(read(RAW/f'{code}_adjusted.parquet'), ['close'])
        raw['date'], adj['date'] = pd.to_datetime(raw.date),pd.to_datetime(adj.date)
        # Prefer a cash-only ex-dividend month, so hand calculation is interpretable.
        events = div.loc[pd.to_numeric(div.dividCashPsBeforeTax, errors='coerce').gt(0)]
        for _, event in events.iterrows():
            ex = pd.Timestamp(event.dividOperateDate)
            period = ex.to_period('M')
            before = raw.loc[raw.date.dt.to_period('M').eq(period-1)].iloc[-1]
            after = raw.loc[raw.date.dt.to_period('M').eq(period)].iloc[-1]
            a0 = adj.loc[adj.date.eq(before.date), 'close'].iloc[0]
            a1 = adj.loc[adj.date.eq(after.date), 'close'].iloc[0]
            dividend = float(event.dividCashPsBeforeTax)
            stock = sum(float(event[c] or 0) for c in ['dividStocksPs','dividReserveToStockPs'])
            month_bars = raw.loc[raw.date.dt.to_period('M').eq(period)]
            # pctChg uses exchange ex-rights reference preclose, unlike cash payout return.
            chain = float((month_bars.close/month_bars.preclose).prod()-1)
            rows.append(dict(code=code,month=str(period),ex_date=str(ex.date()),
                             raw_start=before.close,raw_end=after.close,cash_per_share=dividend,
                             stock_per_share=stock,adjusted_return=a1/a0-1,
                             cash_hand_return=(after.close*(1+stock)+dividend)/before.close-1,
                             exchange_chain_return=chain,
                             adjustment_chain_error=a1/a0-1-chain))
            break
    df = pd.DataFrame(rows)
    df.to_csv(OUT/'return_audit.csv', index=False)
    return df

def mdtable(df):
    # No optional tabulate dependency.
    values = df.copy().astype(str)
    return '| '+' | '.join(values.columns)+' |\n| '+' | '.join(['---']*len(values.columns))+' |\n'+ '\n'.join('| '+' | '.join(row)+' |' for row in values.to_numpy())

def main():
    d = pd.read_csv(OUT/'excess_returns.csv')
    h = pd.read_csv(OUT/'holdings.csv')
    u = pd.read_csv(OUT/'universe_checks.csv')
    t = pd.read_csv(OUT/'trades.csv')
    execution = pd.read_csv(OUT/'execution_checks.csv')
    coverage = pd.read_csv(OUT/'price_coverage.csv')
    expected = pd.period_range('2017-01','2026-10',freq='M').astype(str).tolist()
    assert d.month.tolist() == expected, 'Month coverage failed'
    assert d.drop(columns='index_ret').notna().all().all(), 'Missing main result'
    assert np.isfinite(d.drop(columns='index_ret').select_dtypes('number')).all().all(), 'Nonfinite main return'
    assert np.allclose(d.excess_ret, d.port_ret-d.bench_ret)
    assert np.allclose(d.excess_ret_net, d.port_ret_net-d.bench_ret)
    assert h.groupby('rebal_date').size().eq(30).all()
    assert h.groupby('rebal_date').weight.sum().sub(1).abs().max()<1e-10
    assert (pd.to_datetime(t.execution_date).iloc[1:].to_numpy()>pd.to_datetime(t.signal_date).iloc[1:].to_numpy()).all()
    for s,g in h.groupby('rebal_date'):
        assert set(g.code) <= set(constituents(s).code)
    f, r = financial_audit(), return_audit()
    acf = pd.DataFrame({'lag':range(1,13),'autocorrelation':[d.excess_ret.autocorr(k) for k in range(1,13)]})
    acf.to_csv(OUT/'autocorrelation.csv', index=False)
    roll = (1+d.port_ret).rolling(12).apply(np.prod,raw=True) - (1+d.bench_ret).rolling(12).apply(np.prod,raw=True)
    pd.DataFrame({'month':d.month,'rolling_12m_excess':roll}).to_csv(OUT/'rolling_12m.csv', index=False)
    stats = dict(months=len(d),monthly_excess_mean=d.excess_ret.mean(),monthly_excess_std=d.excess_ret.std(ddof=1),
                 skewness=d.excess_ret.skew(),excess_kurtosis=d.excess_ret.kurt(),
                 pearson_kurtosis=d.excess_ret.kurt()+3,rolling_12m_mean=roll.mean(),rolling_12m_std=roll.std(),
                 index_valid_months=int(d.index_ret.notna().sum()),
                 benchmark_index_correlation=d.bench_ret.corr(d.index_ret))
    for c in ['port_ret','port_ret_net','bench_ret','index_ret']:
        stats[c+'_annualized'] = float((1+d[c]).prod()**(12/len(d))-1) if d[c].notna().all() else None
    stats = {k:None if isinstance(v,float) and not np.isfinite(v) else v for k,v in stats.items()}
    (OUT/'summary.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    # Deterministic public-announcement sample; all four names can be checked independently.
    members = set(read(RAW/'hs300_2016-12-30.parquet').code)
    announcement = pd.DataFrame([dict(code=c,expected_member=e,actual_member=c in members)
                                 for c,e in [('sz.002797',True),('sh.600297',True),('sh.600011',False),('sh.601898',False)]])
    announcement.to_csv(OUT/'constituent_announcement_audit.csv',index=False)
    fix_checks = []
    for dt, later in [('2021-06-30','2021-09-30'),('2021-12-31','2022-03-31'),('2022-12-30','2023-03-31')]:
        raw = read(RAW/f'hs300_{dt}.parquet')
        fixed = constituents(dt)
        fix_checks.append(dict(rebal_date=dt,original_update=raw.updateDate.max(),
                               additions=len(set(fixed.code)-set(raw.code)),
                               removals=len(set(raw.code)-set(fixed.code)),
                               corrected_constituents=len(fixed),
                               difference_with_later_snapshot=len(set(fixed.code)^set(read(RAW/f'hs300_{later}.parquet').code))))
    fix_df = pd.DataFrame(fix_checks)
    fix_df.to_csv(OUT/'constituent_correction_audit.csv',index=False)
    price_rows = sum(len(read(p)) for p in RAW.glob('*_adjusted.parquet'))
    inventory = []
    for path in sorted(RAW.glob('*.parquet')):
        raw = read(path)
        inventory.append(dict(file=path.name,rows=len(raw),bytes=path.stat().st_size,
                              sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    pd.DataFrame(inventory).to_csv(OUT/'raw_inventory.csv',index=False)
    failed_ep = int(f.relative_difference.gt(.1).sum()) if len(f) else -1
    report = f'''# 数据与策略核查

## 覆盖与持仓
- 原始股票文件 {len(list(RAW.glob('*_adjusted.parquet')))} 个，日线 {price_rows:,} 行。
- 持有期覆盖核查 {int(coverage.coverage_ok.sum())}/{len(coverage)}：请求起止范围覆盖完整持有期，存续股票的实际末日数据覆盖退出执行日；退市股票按最后价处理。
- 月份 {len(d)} 个：{d.month.iloc[0]} 至 {d.month.iloc[-1]}；主列缺失 {int(d.drop(columns='index_ret').isna().sum().sum())} 个。
- 调仓信号 {h.rebal_date.nunique()} 期，每期持仓 {h.groupby('rebal_date').size().min()}–{h.groupby('rebal_date').size().max()} 只。
- 每期历史成分 {u.constituents.min()}–{u.constituents.max()} 只；行业缺失最多 {u.missing_industry.max()} 只，策略剔除这些股票，基准保留。
- 调仓信号使用季度末数据；除样本开始前的初始持仓外，执行均为下一交易日收盘。没有将新持仓回填到信号日之前。
- 目标持仓执行日交易状态缺失/停牌的记录 {int(execution.tradestatus.ne(1).sum())}/{len(execution)}，逐条状态见 `execution_checks.csv`；成交模型仍为指定收盘价的理论成交。

## 成分公告抽查
[上交所 2016-11-28 公告](https://www.sse.com.cn/market/sseindex/diclosure/c/c_20161128_4207421.shtml)说明 2016-12-12 第一创业、广汇汽车调入，华能国际、中煤能源调出。抽查 2016-12-30：

{mdtable(announcement)}

## 历史成分源数据的遗漏及修正
三期原始快照漏掉了已生效的定期调整，不能直接使用。按当时已公开的调整表逐只加入/剔除，并保留原始快照。修正涉及 25、28、15 对股票，原始依据与公告/生效/证据日期见 `data/raw/constituent_corrections.csv`。2021-06 调整以[上交所公告](https://www.sse.com.cn/market/sseindex/diclosure/c/c_20210528_5476672.shtml)及[当时转载的中证完整调整表](https://blog.sina.com.cn/s/blog_3f172d630102z2qx.html)核对；2021-12 采用[华泰期货 2021-12-09 报告第 3 页表 3](https://www.htfc.com/wz_upload/png_upload/20211209/163900625821236d931.pdf)；2022-12 采用[报道中保存的中证官网调整表截图](https://stock.jrj.com.cn/2022/11/26191537168991.shtml)。

后一期 Baostock 快照仅作独立交叉验证，没有直接拿未来股票池回填；修正所用调入/调出代码及生效时间均在目标调仓日之前公开。

{mdtable(fix_df)}

## 复权与分红手算
{mdtable(r.round(8))}

注意：BaoStock 使用涨跌幅复权法，后复权收益并非严格的现金分红再投资总收益。上表同时报告现金分红手算与交易所前收盘价连乘；两种口径的差异不应强行消除。
[BaoStock 官方复权说明](https://www.baostock.com/helpdocs/pdf/BaoStock复权因子简介.pdf)。策略与等权基准使用相同复权口径。

## 财务公告日抽查
只使用 pubDate 不晚于观察日的最新报告，2019-03-29 为实际季度信号日，2019-04-30 为年报/一季报密集披露日。相对 EP 差异超过 10% 的记录 {failed_ep}/{len(f)}：

{mdtable(f.round(8))}

此处是有限样本核查，不能证明供应商全部历史估值都具备 point-in-time 属性。报告修订、每股口径与股本变化也能导致差异；若抽查存在大偏差，本序列仅为供应商 PE 的探索性回测，不得声称已排除财务数据未来信息。

## 基准与描述统计
等权基准与自由流通市值加权价格指数存在权重差异，相关系数和收益差异是诊断指标，并非必须满足的恒等式。

{mdtable(pd.DataFrame(stats.items(),columns=['metric','value']))}

12 个月滚动超额 = 策略 12 个月复合收益减基准同期复合收益；并非将月度超额直接连乘。峰度同时提供超额峰度（正态为 0）与 Pearson 峰度（正态为 3）。

{mdtable(acf.round(6))}

## 适用边界
- 行业来自当前快照，存在历史分类偏差；按 industry 字段中的 J 前缀及金融行业名称识别。缺失行业被剔除可能额外偏向仍存续的股票。
- 停牌期间价格前向填充；退市后以最后价格冻结，等价于按最后价变现并持有无息现金。换股吸收合并、真实退市清算损失未精细还原。
- 基准为理论等权组合，包含停牌成分；策略的延迟执行也尚未建模涨跌停、冲击成本及执行日临时停牌的成交限制。
- 单边佣金 0.03%，卖出印花税按执行日期切换；成本 = 买入比例×佣金 + 卖出比例×（佣金+税），不能把半换手率直接乘单边费率。
- 2016-12 初始建仓成本发生在样本外；交易记录保留，未扣入 2017-01 收益。基准为毛收益，策略同时提供毛、净收益。
'''
    (OUT/'checks.md').write_text(report,encoding='utf-8')
    assert announcement.expected_member.eq(announcement.actual_member).all(), 'Constituents do not match public announcement'
    assert fix_df.difference_with_later_snapshot.eq(0).all(), 'Announcement reconstruction disagrees with cross-check snapshot'
    assert len(f) == 10 and failed_ep == 0, 'Material PE as-of discrepancy; do not treat vendor PE as verified'
    assert f.pe_adjustment_relative_difference.max() < 1e-10, 'PE differs between adjusted and unadjusted requests'
    assert len(r) == 3, 'Need three dividend return cross-checks'
    assert r.adjustment_chain_error.abs().max() < 1e-5, 'Adjusted price disagrees with exchange reference-price chain'
    print(json.dumps(stats,ensure_ascii=False,indent=2))

if __name__ == '__main__':
    main()
