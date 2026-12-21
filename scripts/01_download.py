"""Download full historical universe, adjusted daily prices and audit evidence."""
import argparse
import baostock as bs
from common import *

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--audit-only', action='store_true')
    args = ap.parse_args()
    login()
    try:
        if not args.audit_only:
            cached(RAW/'calendar.parquet', 'query_trade_dates', start_date=START, end_date=END)
            cached(RAW/'industry.parquet', 'query_stock_industry')
            cached(RAW/'basic.parquet', 'query_stock_basic')
            spans = {}
            signals, trade_days = rebalance_dates(), calendar()
            for dt in signals:
                s = dt.strftime('%Y-%m-%d')
                d = cached(RAW/f'hs300_{s}.parquet', 'query_hs300_stocks', date=s)
                if not 280 <= len(d) <= 320 or d.code.duplicated().any():
                    raise ValueError(f'Invalid historical constituents {s}: {len(d)}')
                if pd.to_datetime(d.updateDate).max() > dt:
                    raise ValueError(f'Future constituents at {s}')
                d = constituents(dt)
                for code in d.code:
                    if code not in spans:
                        spans[code] = [dt, dt]
                    spans[code][1] = dt
                print(f'constituents {s}: {len(d)}', flush=True)
            audit()
            for i, code in enumerate(sorted(spans), 1):
                first, last = spans[code]
                # Calendar quarter-end can fall on a nontrading day. Use the actual
                # following signal and its delayed execution, never a date offset.
                end = holding_end(last, trade_days, signals)
                start = first
                if code in ['sh.600000','sh.600019','sh.600519','sz.000001','sz.000651']:
                    start, end = pd.Timestamp(START), pd.Timestamp(END)
                cached(RAW/f'{code}_adjusted.parquet', 'query_history_k_data_plus',
                       code=code, fields='date,close,tradestatus,peTTM,isST',
                       start_date=start.strftime('%Y-%m-%d'), end_date=end.strftime('%Y-%m-%d'), frequency='d', adjustflag='1')
                print(f'prices {i}/{len(spans)} {code}', flush=True)
            try:
                cached(RAW/'index.parquet', 'query_history_k_data_plus', code='sh.000300',
                       fields='date,code,close', start_date=START, end_date=END, frequency='d', adjustflag='3')
                (RAW/'index_unavailable.txt').unlink(missing_ok=True)
            except Exception as exc:
                (RAW/'index_unavailable.txt').write_text(str(exc),encoding='utf-8')
                print(f'Optional price index unavailable: {exc}',flush=True)
        if args.audit_only:
            audit()
    finally:
        bs.logout()

def audit():
    # Five financial-report histories around the 2019 annual/Q1 disclosure season.
    for code in ['sh.600000','sh.600019','sh.600519','sz.000001','sz.000651']:
        for year, quarter in [(2018,1),(2018,2),(2018,3),(2018,4),(2019,1)]:
            cached(RAW/f'profit_{code}_{year}Q{quarter}.parquet', 'query_profit_data', code=code, year=year, quarter=quarter)
        cached(RAW/f'{code}_audit_unadjusted.parquet','query_history_k_data_plus',
               code=code, fields='date,code,close,peTTM', start_date='2018-01-01', end_date='2019-05-10', frequency='d', adjustflag='3')
    for code in ['sh.600000','sh.600519','sz.000651']:
        cached(RAW/f'{code}_unadjusted.parquet','query_history_k_data_plus',
               code=code, fields='date,code,close,preclose,pctChg', start_date=START, end_date=END, frequency='d', adjustflag='3')
        year = '2019' if code == 'sz.000651' else '2018'
        cached(RAW/f'dividend_{code}_{year}.parquet','query_dividend_data', code=code, year=year, yearType='operate')
        cached(RAW/f'factor_{code}.parquet','query_adjust_factor', code=code, start_date=START, end_date=END)

if __name__ == '__main__':
    main()
