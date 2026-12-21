"""Shared paths and serial BaoStock requests; never substitute synthetic data."""
from pathlib import Path
import json
import time
import socket
import pandas as pd
import baostock as bs
import baostock.common.contants as bs_constants

# Avoid legacy SDK pagination bugs (the complete ten-year data fit in one page).
bs_constants.BAOSTOCK_PER_PAGE_COUNT = 100000

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data/raw'
OUT = ROOT / 'data/processed'
START, END = '2016-12-01', '2026-10-31'
for p in (RAW, OUT):
    p.mkdir(parents=True, exist_ok=True)
reference = ROOT / 'config/constituent_corrections.csv'
if reference.exists() and not (RAW/'constituent_corrections.csv').exists():
    (RAW/'constituent_corrections.csv').write_bytes(reference.read_bytes())

def read(path):
    return pd.read_parquet(path)

def query(method, **kwargs):
    for attempt in range(3):
        try:
            r = getattr(bs, method)(**kwargs)
            if r.error_code != '0':
                raise RuntimeError(f'{r.error_code}: {r.error_msg}')
            rows = []
            while r.next():
                rows.append(r.get_row_data())
            df = pd.DataFrame(rows, columns=r.fields)
            if r.error_code != '0':
                raise RuntimeError(f'pagination: {r.error_msg}')
            return df
        except Exception:
            if attempt == 2:
                raise
            time.sleep(3 * (attempt + 1))
            bs.logout()
            login()

def login():
    socket.setdefaulttimeout(45)
    r = bs.login()
    if r.error_code != '0':
        raise ConnectionError(r.error_msg)

def cached(path, method, **kwargs):
    if path.exists():
        adequate = True
        if method == 'query_history_k_data_plus':
            entries = [json.loads(line) for line in (RAW/'requests.jsonl').read_text().splitlines()]
            history = [entry['args'] for entry in entries if entry['file'] == str(path.relative_to(ROOT))]
            if not history:
                raise ValueError(f'Cache without request provenance: {path}')
            old = history[-1]
            adequate = (old['start_date'] <= kwargs['start_date'] and old['end_date'] >= kwargs['end_date']
                        and old['adjustflag'] == kwargs['adjustflag'] and old['frequency'] == kwargs['frequency']
                        and set(kwargs['fields'].split(',')) <= set(old['fields'].split(',')))
        if adequate:
            return read(path)
    df = query(method, **kwargs)
    if df.empty:
        raise ValueError(f'Empty response: {method} {kwargs}')
    tmp = path.with_suffix('.tmp.parquet')
    df.to_parquet(tmp, index=False)
    tmp.replace(path)
    with (RAW / 'requests.jsonl').open('a') as f:
        f.write(json.dumps(dict(time=pd.Timestamp.now(tz='Asia/Shanghai').isoformat(),
                               method=method, args=kwargs, rows=len(df), file=str(path.relative_to(ROOT))), ensure_ascii=False)+'\n')
    return df

def calendar():
    d = read(RAW / 'calendar.parquet')
    return pd.DatetimeIndex(pd.to_datetime(d.loc[d.is_trading_day.eq('1'), 'calendar_date']))

def rebalance_dates():
    d = calendar()
    return d.to_series().groupby(d.to_period('Q')).max().loc[lambda x: x.dt.month.isin([3,6,9,12]) & (x < pd.Timestamp('2026-10-01'))].tolist()

def holding_end(last_signal, trade_days, signals):
    """Last possible liquidation date, respecting weekends and exchange holidays."""
    later = [dt for dt in signals if dt > last_signal]
    return trade_days[trade_days > min(later)][0] if later else trade_days[-1]

def numeric(df, cols):
    df = df.copy()
    for c in cols:
        df[c] = pd.to_numeric(df[c], errors='coerce')
    return df

def constituents(dt):
    """Preserve raw snapshots and apply only documented, already-effective announcements."""
    s = pd.Timestamp(dt).strftime('%Y-%m-%d')
    raw = read(RAW/f'hs300_{s}.parquet')
    fixes = pd.read_csv(ROOT/'config/constituent_corrections.csv')
    fixes = fixes.loc[fixes.rebal_date.eq(s)]
    if fixes.empty:
        return raw
    assert (pd.to_datetime(fixes.effective_date) <= pd.Timestamp(dt)).all()
    assert (pd.to_datetime(fixes.evidence_date) <= pd.Timestamp(dt)).all()
    additions = set(fixes.loc[fixes.action.eq('add'),'code'])
    removals = set(fixes.loc[fixes.action.eq('remove'),'code'])
    existing = set(raw.code)
    if additions <= existing and not removals & existing:
        return raw  # Upstream may eventually repair its snapshots.
    assert removals <= existing and not additions & existing, f'Mixed snapshot requires review: {s}'
    # Names are presentation metadata only; the actual stock list is the dated announcement above.
    names = pd.concat([read(p)[['code','code_name']] for p in sorted(RAW.glob('hs300_*.parquet'))]).drop_duplicates('code').set_index('code').code_name
    extra = pd.DataFrame({'code':sorted(additions)})
    extra['code_name'] = extra.code.map(names)
    extra['updateDate'] = fixes.effective_date.max()
    result = pd.concat([raw.loc[~raw.code.isin(removals)],extra],ignore_index=True).sort_values('code')
    assert len(result) == 300 and not result.code.duplicated().any()
    return result
