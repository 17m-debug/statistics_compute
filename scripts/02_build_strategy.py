"""Quarterly 30-stock low-PE portfolio and historical equal-weight benchmark.

Signals use quarter-end close; default execution is the NEXT trading day's close.
--same-close reproduces the handover's idealized same-close convention.
"""
import argparse
import numpy as np
from common import *

def load_market():
    frames = []
    for p in sorted(RAW.glob('*_adjusted.parquet')):
        d = numeric(read(p), ['close','peTTM','tradestatus','isST'])
        if 'code' not in d:
            d['code'] = p.name.split('_')[0]
        d['close'] = d.close.where(d.close.gt(0))
        d['date'] = pd.to_datetime(d.date)
        if d.duplicated(['date','code']).any():
            raise ValueError(f'Duplicate prices: {p}')
        frames.append(d)
    if not frames:
        raise ValueError('Run 01_download.py first')
    return pd.concat(frames, ignore_index=True)

def targets(market):
    industry = read(RAW/'industry.parquet').set_index('code').industry.replace('', pd.NA)
    # Current snapshot: industry contains a CSRC prefix and a Chinese name.
    fin = industry.str.contains('^J|金融|银行|证券|保险|资本市场|货币金融|其他金融', regex=True, na=False)
    holdings, universes, selections, diagnostics = [], {}, {}, []
    for dt in rebalance_dates():
        s = dt.strftime('%Y-%m-%d')
        u = constituents(dt).drop_duplicates('code')
        snap = market.loc[market.date.eq(dt)].merge(u[['code','code_name']], on='code', how='right')
        snap['industry'] = snap.code.map(industry)
        good = (snap.tradestatus.eq(1) & snap.isST.eq(0) & snap.peTTM.gt(0)
                & snap.close.gt(0) & snap.industry.notna() & ~snap.code.map(fin).fillna(False))
        pick = snap.loc[good].sort_values(['peTTM','code']).head(30).copy()
        if len(pick) != 30:
            raise ValueError(f'{s}: only {len(pick)} eligible stocks')
        pick['ep'], pick['rank'], pick['weight'] = 1/pick.peTTM, range(1,len(pick)+1), 1/len(pick)
        pick['rebal_date'] = s
        holdings.append(pick[['rebal_date','code','code_name','peTTM','ep','rank','weight','industry']])
        universes[dt] = u.code.tolist()
        selections[dt] = pick.code.tolist()
        diagnostics.append(dict(rebal_date=s, constituents=len(u), eligible=int(good.sum()),
                                missing_industry=int(snap.industry.isna().sum()),
                                missing_price=int(snap.close.isna().sum()), financial=int(snap.code.map(fin).fillna(False).sum())))
    pd.DataFrame(diagnostics).to_csv(OUT/'universe_checks.csv', index=False)
    return pd.concat(holdings), universes, selections

def validate_coverage(market):
    signals, trade_days = rebalance_dates(), calendar()
    spans = {}
    for dt in signals:
        for code in constituents(dt).code:
            if code not in spans:
                spans[code] = [dt, dt]
            spans[code][1] = dt
    observed = market.groupby('code').date.agg(first='min',last='max')
    basic = read(RAW/'basic.parquet').drop_duplicates('code').set_index('code')
    records = [json.loads(line) for line in (RAW/'requests.jsonl').read_text().splitlines()]
    requests = {record['file']:record['args'] for record in records}
    rows = []
    for code,(first,last) in sorted(spans.items()):
        needed_end = holding_end(last,trade_days,signals)
        args = requests[f'data/raw/{code}_adjusted.parquet']
        retirement = pd.to_datetime(basic.loc[code,'outDate'],errors='coerce') if code in basic.index else pd.NaT
        bounds_ok = pd.Timestamp(args['start_date']) <= first and pd.Timestamp(args['end_date']) >= needed_end
        tail_ok = observed.loc[code,'last'] >= needed_end or (pd.notna(retirement) and retirement <= needed_end)
        head_ok = observed.loc[code,'first'] <= first
        rows.append(dict(code=code,needed_start=str(first.date()),needed_end=str(needed_end.date()),
                         requested_start=args['start_date'],requested_end=args['end_date'],
                         actual_start=str(observed.loc[code,'first'].date()),actual_end=str(observed.loc[code,'last'].date()),
                         retirement=str(retirement.date()) if pd.notna(retirement) else '',
                         coverage_ok=bool(bounds_ok and head_ok and tail_ok)))
    df = pd.DataFrame(rows)
    df.to_csv(OUT/'price_coverage.csv',index=False)
    if not df.coverage_ok.all():
        raise ValueError(f'Insufficient holding-period coverage: {df.loc[~df.coverage_ok,"code"].tolist()}; rerun downloader')

def simulate(prices, target_map, lag=True):
    dates = prices.index
    schedule = {}
    first = min(target_map)
    for signal, codes in target_map.items():
        # Initial quarter-end position exists before the reported return sample.
        execution = signal if signal == first or not lag else dates[dates > signal][0]
        schedule[execution] = (signal, codes)
    units = pd.Series(0.0, index=prices.columns)
    gross, net, net_scale = 1., 1., 1.
    rows, trades = [], []
    for dt, px in prices.iterrows():
        if dt < first:
            continue
        if units.sum() > 0:
            gross = float((units * px.fillna(0)).sum())
        turnover = cost = 0.
        if dt in schedule:
            signal, codes = schedule[dt]
            selected_px = px.reindex(codes)
            if selected_px.isna().any() or selected_px.le(0).any():
                raise ValueError(f'Missing entry price {dt}: {selected_px[selected_px.isna() | selected_px.le(0)].index.tolist()}')
            old = units * px.fillna(0) / gross
            target = pd.Series(0., index=prices.columns)
            target.loc[codes] = 1/len(codes)
            diff = target-old
            buys, sells = float(diff.clip(lower=0).sum()), float(-diff.clip(upper=0).sum())
            turnover = (buys+sells)/2
            tax = .001 if dt < pd.Timestamp('2023-08-28') else .0005
            cost = .0003*(buys+sells) + tax*sells
            # Initial December 2016 setup is outside January 2017 return window.
            if dt != first:
                net_scale *= 1-cost
            units = target * gross / px
            units = units.fillna(0)
            trades.append(dict(signal_date=str(signal.date()),execution_date=str(dt.date()),
                               buys=buys,sells=sells,turnover=turnover,cost=cost,n_hold=len(codes)))
        net = gross * net_scale
        rows.append(dict(date=dt,nav=gross,nav_net=net,n_hold=int(units.gt(0).sum()),turnover=turnover,cost=cost))
    return pd.DataFrame(rows).set_index('date'), pd.DataFrame(trades)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--same-close', action='store_true')
    args = ap.parse_args()
    market = load_market()
    expected_codes = set().union(*(set(constituents(dt).code) for dt in rebalance_dates()))
    missing_codes = expected_codes - set(market.code)
    if missing_codes:
        raise ValueError(f'Incomplete download: {len(missing_codes)} historical constituents lack price files; run 01_download.py')
    validate_coverage(market)
    holdings, universes, selections = targets(market)
    dates = calendar()
    prices = market.pivot(index='date', columns='code',values='close').reindex(dates).ffill()
    # No backward fill. Stale post-delist prices imply liquidation to non-interest-bearing cash.
    port, trades = simulate(prices, selections, lag=not args.same_close)
    bench, bench_trades = simulate(prices, universes, lag=not args.same_close)
    monthly = port.groupby(port.index.to_period('M')).last()
    bm = bench.groupby(bench.index.to_period('M')).last()
    result = pd.DataFrame(index=monthly.index)
    result['port_ret'] = monthly.nav.pct_change(fill_method=None)
    result['port_ret_net'] = monthly.nav_net.pct_change(fill_method=None)
    result['bench_ret'] = bm.nav.pct_change(fill_method=None)
    result['excess_ret'] = result.port_ret-result.bench_ret
    result['excess_ret_net'] = result.port_ret_net-result.bench_ret
    result['index_ret'] = np.nan
    if (RAW/'index.parquet').exists():
        index = numeric(read(RAW/'index.parquet'), ['close'])
        index['date'] = pd.to_datetime(index.date)
        index_month = index.set_index('date').close.groupby(index.date.dt.to_period('M').to_numpy()).last()
        result['index_ret'] = index_month.pct_change(fill_method=None)
    result['n_hold'] = monthly.n_hold
    result['turnover'] = port.turnover.groupby(port.index.to_period('M')).sum()
    result = result.loc['2017-01':'2026-10']
    result.index.name = 'month'
    suffix = '_same_close' if args.same_close else ''
    execution = holdings.merge(trades[['signal_date','execution_date']],left_on='rebal_date',right_on='signal_date')
    execution['date'] = pd.to_datetime(execution.execution_date)
    execution = execution.merge(market[['date','code','tradestatus']],on=['date','code'],how='left')
    execution[['rebal_date','execution_date','code','tradestatus']].to_csv(OUT/f'execution_checks{suffix}.csv',index=False)
    result.to_csv(OUT/f'excess_returns{suffix}.csv', float_format='%.12g')
    result[['excess_ret']].to_csv(OUT/f'excess_returns_for_R{suffix}.csv',float_format='%.12g')
    holdings.to_csv(OUT/f'holdings{suffix}.csv', index=False)
    trades.to_csv(OUT/f'trades{suffix}.csv', index=False)
    bench_trades.to_csv(OUT/f'benchmark_trades{suffix}.csv', index=False)
    port.to_csv(OUT/f'daily_nav{suffix}.csv')
    print(f'Saved {len(result)} months to {OUT}; lag={not args.same_close}')

if __name__ == '__main__':
    main()
