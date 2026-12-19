import io
import unittest
import numpy as np
import pandas as pd
from streamlit_apps import core as C

class Models(unittest.TestCase):
    def setUp(self):
        self.prices=C.benchmark()

    def test_benchmark(self):
        self.assertEqual(self.prices.shape,(432,2))
        self.assertEqual(str(self.prices.index[-1].date()),"2025-12-01")

    def test_csv_import(self):
        d=C.read_panel(io.StringIO("Date,A,B\n2020-02,102,98\n2020-01,100,100\n2020-03,110,90\n2020-04,120,95"),positive=True)
        self.assertEqual(d.iloc[0,0],100)
        with self.assertRaises(ValueError):
            C.read_panel(io.StringIO("Date,A\n2020-01,1\n2020-01,2\n2020-03,3\n2020-04,4"),positive=True)

    def test_portfolio_weights(self):
        w,m,p=C.allocate(self.prices.iloc[:200],12,.02,1000,42)
        np.testing.assert_allclose(w.sum(axis=1),1)
        self.assertTrue((w>=0).all().all())
        self.assertLessEqual(m.iloc[0].Volatility,m.iloc[-1].Volatility)
        self.assertGreaterEqual(m.iloc[1].Sharpe,m.iloc[-1].Sharpe)

    def test_portfolio_reproducible(self):
        a=C.allocate(self.prices,12,0,100,112)
        b=C.allocate(self.prices,12,0,100,112)
        pd.testing.assert_frame_equal(a[0],b[0])

    def test_drawdown_initial_loss(self):
        r=pd.DataFrame({"Asset":[-.2,.1]})
        self.assertAlmostEqual(C.price_metrics(r,12).iloc[0]["Max drawdown"],-.2)

    def test_equity_identities(self):
        data=C.fictional_financials()
        f=C.fundamentals(data)
        np.testing.assert_allclose(f.free_cash_flow,data.cash_from_operations-data.capex)
        np.testing.assert_allclose(f.equity,data.assets-data.liabilities)

    def test_ridge_chronological_holdout(self):
        data=C.fictional_financials()
        a,mae,persist,project,coef=C.ridge_margin(data)
        self.assertGreaterEqual(len(a),4)
        self.assertTrue(np.isfinite([mae,persist,project]).all())
        changed=data.copy()
        # Only alter final target quarter. Earlier forecasts and training coefficients stay fixed.
        changed.iloc[-1,changed.columns.get_loc("operating_income")]*=1.5
        b,_,_,_,co=C.ridge_margin(changed)
        np.testing.assert_allclose(a["Ridge forecast"],b["Ridge forecast"])
        np.testing.assert_allclose(coef,co)
        self.assertNotEqual(a.Actual.iloc[-1],b.Actual.iloc[-1])

    def test_dcf_gordon(self):
        e,p,t,f=C.dcf(100,.02,.10,.02,5,100,200,25)
        self.assertAlmostEqual(e,1275)
        self.assertAlmostEqual(p,47)
        with self.assertRaises(ValueError):C.dcf(100,.02,.02,.02,5,100,200,25)

    def test_macro_arithmetic(self):
        s=C.synthetic_macro()
        m=C.macro_indicators(s)
        self.assertAlmostEqual(m.iloc[-1]["CPI YoY (%)"],100*(s.CPIAUCSL.iloc[-1]/s.CPIAUCSL.iloc[-13]-1))
        self.assertAlmostEqual(m.iloc[-1]["10y−2y spread (pp)"],s.GS10.iloc[-1]-s.GS2.iloc[-1])
        self.assertTrue(m["Stress conditions"].between(0,3).all())

    def test_macro_rejects_missing_month(self):
        with self.assertRaises(ValueError):C.macro_indicators(C.synthetic_macro().drop(C.synthetic_macro().index[30]))

    def test_backtest_signal_no_future(self):
        prices=pd.DataFrame({"A":[100,105,110,120,60,65],"B":[100,99,98,97,200,210]},index=pd.date_range("2020-01-01",periods=6,freq="MS"))
        a=C.backtest(prices,"Momentum",2,.001,3,5)
        changed=prices.copy();changed.iloc[4]=[1000,1]
        b=C.backtest(changed,"Momentum",2,.001,3,5)
        np.testing.assert_allclose(a.iloc[0][["A","B"]].astype(float),b.iloc[0][["A","B"]].astype(float))
        self.assertEqual(a.iloc[0].A,1)
        self.assertAlmostEqual(a.iloc[0].Return,.999*.5-1)

    def test_backtest_buy_hold(self):
        p=self.prices
        r=C.backtest(p,"Buy and hold",12,0,12,len(p)-1)
        self.assertAlmostEqual(r.Equity.iloc[-1],p.iloc[-1,0]/p.iloc[12,0])
        self.assertAlmostEqual(r.Turnover.iloc[1:].sum(),0)

    def test_selection_unchanged_by_holdout(self):
        p=self.prices
        a,_,_,cutoff=C.choose_rule(p,12,.001,[3,6,12],.65)
        changed=p.copy();changed.loc[changed.index>cutoff,"SP500"]*=5
        b,_,_,c=C.choose_rule(changed,12,.001,[3,6,12],.65)
        pd.testing.assert_frame_equal(a,b)

    def test_historical_tail(self):
        r=np.array([-.2,-.1,0,.01,.02,.03,.04,.05,.06,.07])
        var,es,k=C.historical_risk(r,.9)
        self.assertAlmostEqual(var,.11)
        self.assertAlmostEqual(es,.2)
        self.assertEqual(k,1)

    def test_bootstrap_seed_and_bands(self):
        a=C.simulate(self.prices,[.5,.5],12,500,.95,42,"Historical block bootstrap",3,100)
        b=C.simulate(self.prices,[.5,.5],12,500,.95,42,"Historical block bootstrap",3,100)
        np.testing.assert_allclose(a[1],b[1])
        self.assertTrue((np.diff(a[0],axis=1)>=0).all())
        self.assertTrue((a[0].iloc[0]==100).all())

    def test_lognormal_positive_terminal(self):
        x=C.simulate(self.prices,[.7,.3],20,500,.95,42,"Parametric lognormal",1,100)
        self.assertTrue(np.all(x[1]>0))
        self.assertTrue(0<=x[4]<=1)

if __name__ == "__main__":
    unittest.main()
