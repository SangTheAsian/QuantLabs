"""Shared native Streamlit components for the five research apps."""
import io
from urllib.request import Request, urlopen
import numpy as np
import pandas as pd
import streamlit as st
from . import core as C

REPO = "https://github.com/SangTheAsian/QuantLabs"
WEBSITE = "https://sangtheasian.github.io/QuantLabs/"
FREQ = {"Monthly":12, "Weekly":52, "Trading daily":252, "Quarterly":4}

def setup(title, description, icon="📈"):
    st.set_page_config(page_title=title+" | QuantLabs",page_icon=icon,layout="wide")
    st.sidebar.markdown("## QuantLabs")
    st.sidebar.caption("Python research suite · Educational models")
    st.sidebar.markdown(f"[Research website]({WEBSITE}) · [Source code]({REPO})")
    st.title(title)
    st.caption(description)
    st.info("Educational research only. No brokerage connection, real trades or personalized investment advice. Model assumptions and data limitations matter.",icon="ℹ️")

def csv_button(label, frame, name, key=None):
    st.download_button(label,frame.to_csv().encode("utf-8"),file_name=name,mime="text/csv",key=key)

def metric_row(items):
    for col,(label,value,helptext) in zip(st.columns(len(items)),items):
        col.metric(label,value,help=helptext)

def pct(x):
    return f"{x:.2%}" if np.isfinite(x) else "N/A"
def dollar(x):
    return f"${x:,.2f}" if np.isfinite(x) else "N/A"
def dec(x):
    return f"{x:.3f}" if np.isfinite(x) else "N/A"

def price_input(key="price"):
    st.sidebar.subheader("Price data")
    upload=st.sidebar.file_uploader("Upload aligned price CSV",type="csv",key=key,help="Date and 1–20 adjusted price series; no missing prices. Uploaded data are sent to this hosted Streamlit session; avoid sensitive data.")
    try:
        if upload is not None:
            data=C.read_panel(io.BytesIO(upload.getvalue()),min_rows=20,positive=True)
            name="User-uploaded price panel"
            default=2
        else:
            data=C.benchmark()
            name="Historical monthly benchmark · SP500 and gold"
            default=0
    except Exception as e:
        st.error(f"Price import: {e}"); st.stop()
    st.sidebar.caption(f"{name} · {len(data):,} rows · {data.index[0]:%Y-%m-%d} to {data.index[-1]:%Y-%m-%d}")
    selected=st.sidebar.multiselect("Asset universe",list(data.columns),default=list(data.columns)[:min(10,len(data.columns))],key=key+"assets")
    if not selected:
        st.warning("Select at least one asset.");st.stop()
    frequency=FREQ[st.sidebar.selectbox("Observations per year",list(FREQ),index=default,key=key+"freq")]
    if upload is None:
        st.caption("Built-in data: Jan 1990–Dec 2025 monthly average S&P 500 levels and World Bank gold prices (DataHub snapshot). Price-only proxies, no dividends or tradeable execution. See repository data provenance.")
    else:
        st.caption("User-imported panel. The tool assumes equally spaced observations of the chosen frequency; confirm corporate actions, gaps and data rights.")
    return data[selected], frequency

def run_guard(fn):
    try:
        fn()
    except (ValueError, np.linalg.LinAlgError) as exc:
        st.error(str(exc))

def quantlabs_pro():
    setup("QuantLabs Pro","Compare historical asset performance, research risk–return allocations and validate them on a later holdout period.")
    data,freq=price_input("pro")
    start,end=st.sidebar.select_slider("Research date range",options=list(data.index),value=(data.index[0],data.index[-1]),format_func=lambda d:d.strftime("%Y-%m-%d"))
    prices=data.loc[start:end]
    if len(prices)<20: st.warning("Choose at least 20 observations.");st.stop()
    returns=prices.pct_change().dropna()
    overview,optimizer,validation=st.tabs(["Market performance","Portfolio research","Chronological holdout"])
    with overview:
        st.subheader("Normalized price history")
        normalized=100*prices/prices.iloc[0]
        st.line_chart(normalized)
        stats=C.price_metrics(returns,freq)
        st.dataframe(stats.style.format({c:("{:.2f}" if "Sharpe" in c else "{:.2%}") for c in stats}),width='stretch')
        a,b=st.columns(2)
        with a:
            st.subheader("Return correlation")
            st.dataframe(returns.corr().style.format("{:.2f}").background_gradient(cmap="RdYlGn",vmin=-1,vmax=1),width='stretch')
        with b:
            st.subheader("Historical drawdown")
            st.line_chart((normalized/normalized.cummax()-1)*100,y_label="Drawdown (%)")
        csv_button("Download metrics",stats,"quantlabs-performance.csv","pro-metrics")
    if prices.shape[1]<2:
        with optimizer:st.info("Choose at least two assets to optimize.")
        with validation:st.info("Choose at least two assets to validate allocations.")
        return
    with optimizer:
        st.subheader("Long-only candidate portfolios")
        a,b,c=st.columns(3)
        rf=a.number_input("Annual risk-free assumption (%)",value=2.,min_value=-10.,max_value=25.)/100
        count=b.slider("Random portfolios",500,10000,3500,500)
        seed=c.number_input("Random seed",min_value=0,max_value=2147483647,value=42)
        weights,metrics,points=C.allocate(prices,freq,rf,count,seed)
        metric_row([("Lowest volatility",pct(metrics.iloc[0]["Volatility"]),"In-sample"),("Highest sampled Sharpe",dec(metrics.iloc[1]["Sharpe"]),"Annual mean less risk-free / volatility"),("Equal-weight return",pct(metrics.iloc[2]["Annual arithmetic return"]),"Historical arithmetic estimator")])
        plot=points.assign(**{"Annual volatility (%)":points.Volatility*100,"Annual return (%)":points["Annual arithmetic return"]*100})
        st.scatter_chart(plot,x="Annual volatility (%)",y="Annual return (%)",color="#52D9B2")
        st.bar_chart(weights.T*100,y_label="Portfolio allocation (%)")
        st.dataframe(weights.style.format("{:.2%}"),width='stretch')
        csv_button("Download allocation weights",weights,"quantlabs-allocations.csv","pro-alloc")
        st.caption("Sampled candidate search is not an exact optimizer; no future return assumptions or guarantees.")
    with validation:
        st.subheader("Train first, evaluate later")
        fraction=st.slider("Training share (%)",50,85,70,5)/100
        split=int((len(prices)-1)*fraction)
        if split<12 or len(prices)-split<4:
            st.info("Select a wider period or smaller training share.")
        else:
            train=prices.iloc[:split+1]; test=prices.iloc[split:]
            alloc,_,_=C.allocate(train,freq,rf,count,seed)
            held=pd.DataFrame({name:C.fixed_weights_returns(test,w.to_numpy()) for name,w in alloc.iterrows()})
            st.caption(f"Allocation estimated through {train.index[-1]:%Y-%m-%d}. Subsequent evaluation begins with the next return and ends {test.index[-1]:%Y-%m-%d}. Constant weights, periodic rebalancing, no fees.")
            st.line_chart((1+held).cumprod()*100,y_label="Growth of 100")
            st.dataframe(C.price_metrics(held,freq).style.format({c:("{:.2f}" if "Sharpe" in c else "{:.2%}") for c in C.price_metrics(held,freq)}),width='stretch')
            csv_button("Download holdout returns",held,"quantlabs-holdout.csv","pro-held")

def equity_research():
    setup("Equity Research AI","Financial statement analysis, DCF valuation and a transparent machine-learning experiment.","🏦")
    st.sidebar.subheader("Quarterly financial data")
    upload=st.sidebar.file_uploader("Upload financial CSV",type="csv",help="Use one company, consecutive quarterly observations and consistent currency units. Upload only non-sensitive financial data.")
    try:
        data=C.read_panel(io.BytesIO(upload.getvalue()),C.FUND_COLUMNS,min_rows=8) if upload else C.fictional_financials()
        q=data.index.to_period("Q")
        C.require(not q.duplicated().any() and np.all(np.diff(q.astype("int64"))==1),"Use consecutive calendar-quarter observations.")
        f=C.fundamentals(data)
    except Exception as e:
        st.error(f"Financial import: {e}");st.stop()
    st.sidebar.caption("User-uploaded financials" if upload else "Fictional teaching company · 32 quarters")
    if upload:st.caption("User-supplied statements. Check filings and period conventions; no live SEC feed.")
    else:st.warning("Demo financials are fictional and do not represent a real issuer. Figures are in hypothetical $ millions.")
    csv_button("Download example financial CSV",C.fictional_financials(),"equity-example.csv","eq-sample")
    overview,ml,valuation=st.tabs(["Financial diagnostics","Explainable ML","DCF valuation"])
    with overview:
        last=f.iloc[-1]
        metric_row([("Revenue growth YoY",pct(last.revenue_growth),"Same quarter prior year"),("Operating margin",pct(last.operating_margin),"EBIT divided by sales"),("FCF margin",pct(last.fcf_margin),"CFO minus capex divided by revenue"),("Liabilities/assets",pct(last.debt_ratio),"All liabilities, not only debt")])
        st.subheader("Revenue and free cash flow")
        st.line_chart(f[["revenue","free_cash_flow","net_income"]])
        st.subheader("Profitability")
        st.line_chart(f[["gross_margin","operating_margin","net_margin","fcf_margin"]]*100,y_label="Margin (%)")
        st.dataframe(f[["revenue","gross_profit","operating_income","net_income","free_cash_flow","assets","liabilities","roe","roa"]].tail(12).style.format("{:,.3f}"),width='stretch')
        st.caption("Free cash flow here is a simple cash from operations minus capex measure; returns use end-period balance-sheet denominators.")
        csv_button("Download diagnostics",f,"equity-diagnostics.csv","eq-diagnostics")
    with ml:
        st.subheader("Forecast next-quarter operating margin")
        st.write("A ridge regression uses the latest reported margin, gross margin, cash-flow margin, annual revenue growth and liabilities/assets. This is statistical machine learning, not a language model or a recommendation.")
        fraction=st.slider("Holdout share (%)",20,40,25,5)/100
        penalty=st.slider("Ridge regularization",0.1,20.0,1.0,0.1)
        try:
            results,mae,persist,forecast,coeff=C.ridge_margin(data,fraction,penalty)
            metric_row([("Holdout MAE",f"{mae*100:.2f} pp","Mean absolute error"),("Persistence MAE",f"{persist*100:.2f} pp","Last observed margin as benchmark"),("Illustrative next margin",pct(forecast),"Refit on observed targets; not a forecast guarantee")])
            st.line_chart(results*100,y_label="Operating margin (%)")
            st.subheader("Training-model coefficients")
            st.bar_chart(coeff,y_label="Operating-margin coefficient per standardized unit")
            st.dataframe(results.style.format("{:.2%}"),width='stretch')
            csv_button("Download holdout predictions",results,"equity-ml-holdout.csv","eq-ml")
            st.caption("Training-only feature scaling, chronological training/test targets and no future target inputs. Small, potentially revised samples are not evidence of predictive skill.")
        except ValueError as e:st.warning(str(e))
    with valuation:
        st.subheader("Discounted cash flow sensitivity")
        st.caption("Enter unlevered cash flow in $ millions and shares in millions. The default uses a hypothetical base; CFO minus capex is not necessarily unlevered FCF.")
        c1,c2,c3=st.columns(3)
        fcf=c1.number_input("Base unlevered FCF ($M)",min_value=0.,value=100.)
        growth=c2.number_input("Explicit annual growth (%)",value=8.,min_value=-90.,max_value=100.)/100
        wacc=c3.number_input("WACC (%)",value=10.,min_value=.5,max_value=50.)/100
        terminal=c1.number_input("Terminal growth (%)",value=2.5,min_value=-20.,max_value=25.)/100
        years=c2.slider("Forecast years",1,20,5)
        debt=c3.number_input("Debt ($M)",min_value=0.,value=200.)
        cash=c1.number_input("Cash ($M)",min_value=0.,value=100.)
        shares=c2.number_input("Shares (M)",min_value=.001,value=50.)
        try:
            ev,per,terminal_share,flows=C.dcf(fcf,growth,wacc,terminal,years,cash,debt,shares)
            metric_row([("Modeled enterprise value",dollar(ev)+"M","PV of cash flows"),("Modeled equity / share",dollar(per),"After cash/debt bridge"),("Terminal value share",pct(terminal_share),"Present value of terminal / EV")])
            st.bar_chart(flows,y_label="$ millions")
            wrange=wacc+np.arange(-2,3)*.01; grange=terminal+np.arange(-2,3)*.005
            values=[]
            for w in wrange:
                row=[]
                for g in grange:
                    try:row.append(C.dcf(fcf,growth,w,g,years,cash,debt,shares)[1])
                    except ValueError:row.append(np.nan)
                values.append(row)
            grid=pd.DataFrame(values,index=[pct(w) for w in wrange],columns=[pct(g) for g in grange]).rename_axis("WACC / terminal growth")
            st.dataframe(grid.style.format("${:,.2f}",na_rep="N/A").background_gradient(cmap="viridis",axis=None),width='stretch')
            csv_button("Download valuation sensitivity",grid,"equity-valuation.csv","eq-dcf")
        except ValueError as e:st.error(str(e))

@st.cache_data(ttl=3600,show_spinner=False)
def fetch_fred():
    """Public FRED CSV export, one fixed URL; network failure is handled by UI."""
    url="https://fred.stlouisfed.org/graph/fredgraph.csv?id="+",".join(C.FRED_COLUMNS)+"&cosd=1990-01-01"
    with urlopen(Request(url,headers={"User-Agent":"QuantLabs educational macro dashboard"}),timeout=20) as response:
        content=response.read(2_000_000)
    raw=pd.read_csv(io.BytesIO(content),na_values=["."])
    date=next((c for c in raw.columns if c.lower() in ("date","observation_date")),None)
    C.require(date is not None and set(C.FRED_COLUMNS).issubset(raw),"FRED response did not contain the expected series.")
    raw=raw[[date]+C.FRED_COLUMNS].dropna()
    return C.read_panel(io.StringIO(raw.to_csv(index=False)),C.FRED_COLUMNS,min_rows=25)

def macro_lens():
    setup("MacroLens","Explore major economic indicators, rate spreads and an interpretable economic-cycle condition monitor.","🌐")
    st.sidebar.subheader("Macroeconomic data")
    source=st.sidebar.radio("Source",["Fictional teaching scenario","FRED public CSV","Upload monthly CSV"])
    label=source
    try:
        if source=="FRED public CSV":
            with st.spinner("Retrieving six public FRED series…"):data=fetch_fred()
            label="FRED public data · latest common complete month"
            st.caption("FRED: BLS CPI and unemployment, Federal Reserve effective funds rate, Treasury constant-maturity yields and industrial production. Revised observations may differ from real-time historical releases.")
        elif source=="Upload monthly CSV":
            file=st.sidebar.file_uploader("FRED-style CSV",type="csv")
            if file is None:st.info("Upload a monthly CSV using the sample schema below.");csv_button("Example CSV",C.synthetic_macro(),"macro-example.csv","macro-empty");return
            data=C.read_panel(io.BytesIO(file.getvalue()),C.FRED_COLUMNS,min_rows=25)
        else:
            data=C.synthetic_macro()
            st.warning("These are generated example observations, not actual US economic history. Select FRED public CSV to request real public data or upload a file.")
        features=C.macro_indicators(data)
    except Exception as e:
        st.error(f"Could not load selected data: {e}")
        st.info("Choose the fictional teaching scenario or upload a complete FRED-style CSV.")
        csv_button("Download sample schema",C.synthetic_macro(),"macro-example.csv","macro-failure")
        return
    st.sidebar.caption(f"{label} · through {features.index[-1]:%Y-%m}")
    start,end=st.sidebar.select_slider("Observation range",options=list(features.index),value=(features.index[0],features.index[-1]),format_func=lambda x:x.strftime("%Y-%m"))
    selected=features.loc[start:end]; last=selected.iloc[-1]
    metric_row([("CPI inflation YoY",f"{last['CPI YoY (%)']:.2f}%","Selected last month"),("Unemployment",f"{last['Unemployment (%)']:.2f}%","Selected last month"),("10y − 2y spread",f"{last['10y−2y spread (pp)']:.2f} pp","Yield difference"),("Stress conditions",f"{int(last['Stress conditions'])} / 3","Descriptive conditions, no probability")])
    a,b=st.columns(2)
    with a:
        st.subheader("Growth and inflation");st.line_chart(selected[["CPI YoY (%)","Industrial production YoY (%)"]])
        st.subheader("Labor market");st.line_chart(selected[["Unemployment (%)"]])
    with b:
        st.subheader("Policy and real-rate proxy");st.line_chart(selected[["Fed funds (%)","Real policy rate proxy (pp)"]])
        st.subheader("Yield curve slope");st.line_chart(selected[["10y−2y spread (pp)"]])
    st.subheader("Cycle conditions")
    conditions=pd.DataFrame({"Curve inverted":selected["10y−2y spread (pp)"]<0,"Unemployment rising >0.2 pp in 3m":selected["Unemployment 3m change (pp)"]>.2,"Industrial production contracting":selected["Industrial production YoY (%)"]<0})
    st.dataframe(conditions.tail(18),width='stretch')
    st.bar_chart(selected[["Stress conditions"]],y_label="Count (0–3)")
    csv_button("Download indicator panel",selected,"macrolens-indicators.csv","macro-output")
    csv_button("Download example CSV schema",C.synthetic_macro(),"macro-example.csv","macro-demo")
    with st.expander("Source links and limitations"):
        for code in C.FRED_COLUMNS:st.markdown(f"[{code}](https://fred.stlouisfed.org/series/{code})")
        st.write("Indicators use monthly data and arithmetic year-over-year rates. The real-rate proxy uses current trailing inflation, not expected inflation. The count is not a calibrated recession model. Dates are observation months, not release dates; do not use revised data in a point-in-time trading backtest.")

def alpha_lab():
    setup("AlphaLab","Chronological systematic strategy experiments with turnover, costs and a held-out evaluation period.","⚗️")
    data,freq=price_input("alpha")
    if len(data)<36:st.warning("Choose a price panel with 36+ observations.");st.stop()
    st.sidebar.subheader("Experiment settings")
    fee=st.sidebar.number_input("Fee per dollar traded (bp)",0.,500.,10.)/10000
    maxlook=min(120,max(5,int(len(data)*.35)))
    candidates=sorted(set([max(2,min(x,maxlook)) for x in (3,6,12,24,36)]))
    looks=st.sidebar.multiselect("Training lookbacks (observations)",candidates,default=candidates[:min(4,len(candidates))])
    split=st.sidebar.slider("Training share (%)",50,80,65,5)/100
    if not looks:st.warning("Choose at least one signal lookback.");st.stop()
    try:
        train,test,bench,cutoff=C.choose_rule(data,freq,fee,looks,split)
    except ValueError as e:
        st.error(str(e));return
    winner=train.iloc[0]
    compare=pd.DataFrame({"Selected strategy":test.Return,"First-asset price benchmark":bench.Return})
    m=C.price_metrics(compare,freq)
    metric_row([("Selected rule",str(winner.Rule),"Selected on training Sharpe only"),("Holdout return",pct(m.iloc[0]["Total return"]),"After modeled trading fees"),("Holdout drawdown",pct(m.iloc[0]["Max drawdown"]),"Worst drop from running peak"),("Holdout Sharpe",dec(m.iloc[0]["Sharpe (zero RF)"]),"Zero risk-free, historical estimator")])
    st.caption(f"Training ends {cutoff:%Y-%m-%d}; test returns start on {test.index[0]:%Y-%m-%d}. New test portfolio begins in cash; no parameters selected using test performance.")
    performance,selection,journal=st.tabs(["Holdout performance","Training leaderboard","Signal journal"])
    with performance:
        equity=(1+compare).cumprod()
        st.line_chart(equity*100,y_label="Growth of 100")
        st.line_chart((equity/equity.cummax().clip(lower=1)-1)*100,y_label="Drawdown (%)")
        st.dataframe(m.style.format({c:("{:.2f}" if "Sharpe" in c else "{:.2%}") for c in m}),width='stretch')
        csv_button("Download holdout returns",compare,"alphalab-holdout.csv","alpha-test")
    with selection:
        st.write("The training leaderboard evaluates all strategies on the same start and end observation, then ranks in-sample Sharpe.")
        st.dataframe(train.style.format({c:("{:.2f}" if "Sharpe" in c else "{:.2%}") for c in train if c not in ["Rule","Lookback"]}),width='stretch')
        csv_button("Download training results",train,"alphalab-training.csv","alpha-train")
    with journal:
        st.dataframe(test.tail(100),width='stretch')
        csv_button("Download full signal journal",test,"alphalab-journal.csv","alpha-journal")
    st.caption("Signals are calculated at observation t and returns at t+1. Asset-weight turnover is charged at the start of each period; cash has no interest. Sample data are price proxies; ignores spreads, dividends, taxes, market impact and survivorship. Testing many models increases overfitting risk.")

def risk_engine():
    setup("RiskEngine","Historical portfolio downside, seeded terminal balance simulations, and stress-test contributions.","🛡️")
    data,freq=price_input("risk")
    st.sidebar.subheader("Portfolio weights")
    raw=np.array([st.sidebar.number_input(f"{asset} allocation units",min_value=0.,max_value=10000.,value=1.,key=f"weight{i}") for i,asset in enumerate(data.columns)])
    if raw.sum()<=0:st.warning("Set at least one positive allocation.");st.stop()
    w=raw/raw.sum()
    capital=st.sidebar.number_input("Illustrative capital ($)",min_value=100.,max_value=1e9,value=100000.)
    confidence=st.sidebar.select_slider("Loss confidence",options=[.90,.95,.975,.99],value=.95,format_func=pct)
    r=C.fixed_weights_returns(data,w)
    hv,he,k=C.historical_risk(r,confidence)
    m=C.price_metrics(r.to_frame("Portfolio"),freq).iloc[0]
    metric_row([("Annualized volatility",pct(m["Annual volatility"]),"Historical dispersion"),("Period loss VaR",pct(hv),"Signed empirical loss quantile"),("Period expected shortfall",pct(he),f"Mean worst {k} observed returns as losses"),("Worst drawdown",pct(m["Max drawdown"]),"Price return history")])
    hist,sim,stress=st.tabs(["Historical risk","Scenario simulation","Portfolio stress"])
    with hist:
        st.subheader("Normalized capital weights")
        st.bar_chart(pd.Series(w,index=data.columns,name="Capital weight")*100,y_label="Weight (%)")
        wealth=(1+r).cumprod()*capital
        st.line_chart(wealth.rename("Hypothetical value"),y_label="Portfolio value ($)")
        st.dataframe(data.pct_change().dropna().corr().style.format("{:.2f}").background_gradient(cmap="RdYlGn",vmin=-1,vmax=1),width='stretch')
        csv_button("Download historical portfolio returns",r.to_frame("Return"),"riskengine-returns.csv","risk-hist")
    with sim:
        st.subheader("Terminal balance scenarios")
        control1,control2,control3,control4=st.columns(4)
        mode=control1.selectbox("Simulation method",["Historical block bootstrap","Parametric lognormal"])
        periods=control2.slider("Horizon (observations)",1,252,60 if freq==12 else 126)
        paths=control3.select_slider("Number of paths",options=[500,1000,3000,5000,10000],value=1000)
        seed=control4.number_input("Random seed",0,2147483647,42)
        block=st.slider("Bootstrap block (observations)",1,min(60,len(r)),min(6,len(r))) if mode=="Historical block bootstrap" else 1
        try:
            bands,terminal,var,es,loss,histogram=C.simulate(data,w,periods,paths,confidence,seed,mode,block,capital)
            metric_row([("Median final value",dollar(np.median(terminal)),"Scenario median"),("Probability below initial",pct(loss),"Within simulated distribution"),("Terminal shortfall VaR",dollar(capital*var),"Signed loss from initial value"),("Terminal shortfall ES",dollar(capital*es),"Signed mean worst tail loss")])
            st.line_chart(bands,y_label="Balance ($)")
            st.bar_chart(histogram.rename("Paths"))
            csv_button("Download percentile trajectories",bands,"riskengine-percentiles.csv","risk-sim")
        except ValueError as e:st.error(str(e))
    with stress:
        st.subheader("Instantaneous asset shocks")
        shocks=np.array([st.number_input(f"{asset} simple return shock (%)",min_value=-100.,max_value=300.,value=-20. if j==0 else -5.,key=f"shock{j}")/100 for j,asset in enumerate(data.columns)])
        contribution=w*shocks
        result=pd.DataFrame({"Capital weight":w,"Return shock":shocks,"Return contribution":contribution,"Dollar impact":capital*contribution},index=data.columns)
        metric_row([("Portfolio return shock",pct(contribution.sum()),"Weighted simultaneous shock"),("P/L",dollar(capital*contribution.sum()),"Hypothetical impact"),("Ending value",dollar(capital*(1+contribution.sum())),"No taxes or rebalancing")])
        st.bar_chart(result["Dollar impact"],y_label="Scenario contribution ($)")
        st.dataframe(result.style.format({"Capital weight":"{:.2%}","Return shock":"{:.2%}","Return contribution":"{:.2%}","Dollar impact":"${:,.2f}"}),width='stretch')
        csv_button("Download stress scenario",result,"riskengine-stress.csv","risk-stress")
    st.caption("Historical VaR is a one-period sample quantile; expected shortfall averages the worst ceil((1−confidence)×n) losses. The simulation estimates past fixed-weight portfolio log-return mean/dispersion or resamples blocks. It is not a validated forecast. No inflation, contributions, fees, dividends or financing.")

