"""Hand-calculated regression tests for drift, timing, taxes and missing entry prices."""
import importlib.util
import unittest
import numpy as np
import pandas as pd
from pathlib import Path

spec = importlib.util.spec_from_file_location('strategy', Path(__file__).with_name('02_build_strategy.py'))
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)

class AccountingTests(unittest.TestCase):
    def test_exit_uses_following_rebalance_execution(self):
        dates=pd.to_datetime(['2016-12-30','2017-01-03','2017-03-31','2017-04-05','2017-06-30','2017-07-03'])
        signals=[dates[0],dates[2],dates[4]]
        self.assertEqual(s.holding_end(dates[0],dates,signals),pd.Timestamp('2017-04-05'))
        self.assertEqual(s.holding_end(dates[2],dates,signals),pd.Timestamp('2017-07-03'))
        self.assertEqual(s.holding_end(dates[4],dates,signals),dates[-1])

    def test_drift_execution_and_costs(self):
        dates = pd.to_datetime(['2022-12-30','2023-01-03','2023-03-31','2023-04-03','2023-04-04'])
        px = pd.DataFrame({'a':[10,20,20,30,30],'b':[10,10,10,10,20]},index=dates)
        targets = {dates[0]:['a','b'],dates[2]:['b']}
        nav,t = s.simulate(px,targets)
        self.assertAlmostEqual(nav.loc[dates[1],'nav'],1.5)
        self.assertAlmostEqual(nav.loc[dates[2],'nav'],1.5)
        # Existing a shares earn the signal-to-execution return; then switch to b.
        self.assertAlmostEqual(nav.loc[dates[3],'nav'],2.)
        self.assertAlmostEqual(nav.loc[dates[4],'nav'],4.)
        self.assertAlmostEqual(t.iloc[1].turnover,.75)
        self.assertAlmostEqual(t.iloc[1].cost,.75*(2*.0003+.001))
        self.assertAlmostEqual(nav.iloc[-1].nav_net,4*(1-.0012))

    def test_tax_cut(self):
        dates=pd.to_datetime(['2023-06-30','2023-09-28','2023-10-09'])
        px=pd.DataFrame({'a':[10,10,10],'b':[10,10,10]},index=dates)
        _,t=s.simulate(px,{dates[0]:['a'],dates[1]:['b']})
        self.assertAlmostEqual(t.iloc[1].cost,.0011)

    def test_no_backward_fill(self):
        dt=pd.Timestamp('2022-12-30')
        with self.assertRaises(ValueError):
            s.simulate(pd.DataFrame({'a':[np.nan]},index=[dt]),{dt:['a']})

if __name__=='__main__':
    unittest.main()
