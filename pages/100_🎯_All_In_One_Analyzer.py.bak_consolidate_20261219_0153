"""101_Everything_Analyzer — ALL indicators including NaN."""
import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import sqlite3
import os
import glob
import inspect
from datetime import datetime
from curl_cffi import requests as curl_requests

st.set_page_config(page_title="All-In-One Stock Analyzer", page_icon="🎯", layout="wide")
st.title("🎯 All-In-One Stock Analyzer")
st.caption("Satu input ticker → SEMUA indikator (370+ TA, 62 CDL, 74 Screener, Fundamental, Bandarmology, Sentiment, Risk, Context, Pivot) + Total Score")

DB = "/home/server/idx-super-app/stock_data.db"
DATA_DIR = "/home/server/idx-super-app/data"

col1, col2, col3 = st.columns([3, 1, 1])
ticker = col1.text_input("Kode Saham (tanpa .JK):", value="BBCA", key="ev3_tk").upper()
show_nan = col2.checkbox("Tampilkan NaN", value=True, key="ev3_nan")
analyze = col3.button("🚀 Analisis Semua", type="primary", width="stretch")

if not analyze and "ev3_last_tk" not in st.session_state:
    st.info("👆 Masukkan kode saham lalu klik **Analisis Semua**")
    st.stop()

if analyze:
    st.session_state.ev3_last_tk = ticker
else:
    ticker = st.session_state.get("ev3_last_tk", ticker)

tk_jk = f"{ticker}.JK"

# ===== CACHE HELPERS =====
@st.cache_data(ttl=600, show_spinner=False)
def fetch_prices(tk):
    try:
        s = curl_requests.Session(impersonate="chrome110")
        df = yf.Ticker(tk, session=s).history(period="1y", auto_adjust=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.dropna(subset=["Close"])
        if df is not None and len(df) > 0:
            return df
    except Exception:
        pass
    try:
        s = curl_requests.Session(impersonate="chrome110")
        df = yf.download(tk, period="1y", progress=False, auto_adjust=False, session=s)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.dropna(subset=["Close"])
        if df is not None and len(df) > 0:
            return df
    except Exception:
        pass
    try:
        df = yf.download(tk, period="1y", progress=False, auto_adjust=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.dropna(subset=["Close"])
        if df is not None and len(df) > 0:
            return df
    except Exception:
        pass
    return pd.DataFrame()

@st.cache_data(ttl=600, show_spinner=False)
def fetch_info(tk):
    try:
        info_ = yf.Ticker(tk).info
        return info_ if isinstance(info_, dict) else {}
    except Exception:
        return {}

@st.cache_data(ttl=600, show_spinner=False)
def fetch_news(tk):
    try:
        return yf.Ticker(tk).news or []
    except Exception:
        return []

@st.cache_data(ttl=600, show_spinner=False)
def fetch_db_latest(tk):
    try:
        conn = sqlite3.connect(DB)
        df = pd.read_sql("SELECT * FROM uploaded_prices WHERE ticker = ? ORDER BY date DESC LIMIT 1", conn, params=(tk,))
        conn.close()
        return df.iloc[0].to_dict() if not df.empty else {}
    except Exception:
        return {}

@st.cache_data(ttl=600, show_spinner=False)
def load_master_table():
    try:
        files = sorted(glob.glob(os.path.join(DATA_DIR, "*.xlsx")))
        if not files:
            return {}
        latest = files[-1]
        xls = pd.ExcelFile(latest)
        for sheet in xls.sheet_names:
            try:
                df = pd.read_excel(latest, sheet_name=sheet)
                cols_lower = [str(c).lower() for c in df.columns]
                if any('ticker' in c or 'stockcode' in c or 'kode' in c for c in cols_lower):
                    df.columns = [str(c).strip().lower().replace(" ", "").replace("_", "") for c in df.columns]
                    tcol = next((c for c in df.columns if c in ['stockcode', 'kode', 'code', 'ticker', 'kodesaham']), None)
                    if tcol:
                        return {str(r[tcol]).strip().upper(): r.to_dict()
                                for _, r in df.iterrows() if pd.notna(r[tcol])}
            except Exception:
                continue
    except Exception:
        pass
    return {}

# ===== FULL TA CATALOG =====
FALLBACK_CATS = {
    "Momentum": ["rsi", "macd", "stoch", "stochrsi", "cci", "willr", "roc", "mom", "tsi", "cmo", "bop", "kst", "trix", "dpo", "ppo", "apo", "ao", "coppock", "vosc", "pgo", "inertia", "kdj", "rsx", "brar", "cti", "er", "qqe", "smi", "slope"],
    "Overlap": ["sma", "ema", "wma", "hma", "dema", "tema", "trima", "t3", "kama", "alma", "vwma", "vwap", "vidya", "zlma", "mcgd", "ichimoku", "supertrend", "psar", "rma", "linreg"],
    "Volatility": ["bbands", "atr", "natr", "kc", "donchian", "true_range", "pdist", "massi", "chandelier_exit", "hwc", "ui", "thermo"],
    "Volume": ["obv", "ad", "adosc", "cmf", "mfi", "eom", "efi", "kvo", "pvt", "pvr", "pvi", "nvi"],
    "Trend": ["adx", "aroon", "chop", "dcs", "decay", "decreasing", "dmi", "increasing", "long_run", "qstick", "short_run", "tsignals", "vortex", "vhf", "xsignals", "amat"],
    "Statistics": ["entropy", "kurtosis", "mad", "median", "quantile", "skew", "stdev", "variance", "zscore"],
    "Cycles": ["ebsw", "htk", "reflect", "sine"],
}

@st.cache_data(ttl=600, show_spinner=False)
def compute_all_ta_full(tk):
    try:
        import pandas_ta_classic as ta
    except ImportError:
        return {"_error": "Install: pip install pandas_ta_classic"}

    df = fetch_prices(tk)
    if df is None or df.empty:
        return {"_error": "No price data"}

    df = df.copy()
    o, h, l, c, v = df["Open"], df["High"], df["Low"], df["Close"], df["Volume"]
    results = {}
    errors = []
    called = set()

    # Try ta.Category first
    cat_dict = getattr(ta, "Category", None)
    if not (cat_dict and isinstance(cat_dict, dict)):
        cat_dict = FALLBACK_CATS

    for cat_name, inds in cat_dict.items():
        if cat_name.lower() == "candles":
            continue
        # inds can be dict (from ta.Category) or list (from FALLBACK)
        if isinstance(inds, dict):
            pairs = [(n, f) for n, f in inds.items()]
        elif isinstance(inds, list):
            pairs = [(n, getattr(ta, n, None)) for n in inds]
        else:
            continue

        for ind_name, ind_func in pairs:
            if ind_func is None or not callable(ind_func):
                continue
            try:
                sig = inspect.signature(ind_func)
                args = []
                for pname in sig.parameters:
                    if pname in ("open_", "open"):
                        args.append(o)
                    elif pname == "high":
                        args.append(h)
                    elif pname == "low":
                        args.append(l)
                    elif pname == "close":
                        args.append(c)
                    elif pname == "volume":
                        args.append(v)
                try:
                    res = ind_func(*args)
                except TypeError:
                    try:
                        res = ind_func(c)
                    except Exception:
                        continue
                except Exception:
                    continue

                if res is None:
                    continue
                if isinstance(res, (pd.DataFrame, pd.Series)) and res.empty:
                    continue

                prefix = f"{cat_name[:3].upper()}.{ind_name.upper()}"
                called.add(ind_name)

                if isinstance(res, pd.DataFrame):
                    for col in res.columns:
                        try:
                            val = res[col].iloc[-1]
                            results[f"{prefix}.{col}"] = None if pd.isna(val) else float(val)
                        except Exception:
                            results[f"{prefix}.{col}"] = None
                elif isinstance(res, pd.Series):
                    try:
                        val = res.iloc[-1]
                        results[prefix] = None if pd.isna(val) else float(val)
                    except Exception:
                        results[prefix] = None
                elif isinstance(res, (int, float, np.number)):
                    results[prefix] = float(res)
            except Exception as e:
                errors.append(f"{ind_name}: {str(e)[:40]}")

    # Add indicator name variants (RSI_14, RSI_5, etc.) by explicit call
    try:
        for ln in [5, 10, 14, 20, 30]:
            if hasattr(ta, "rsi"):
                r = ta.rsi(c, length=ln)
                if r is not None and not r.dropna().empty:
                    v_ = r.iloc[-1]
                    results[f"MOM.RSI_{ln}"] = None if pd.isna(v_) else float(v_)
        for ln in [5, 10, 20, 50, 100, 200]:
            if hasattr(ta, "sma"):
                s = ta.sma(c, length=ln)
                if s is not None and not s.dropna().empty:
                    v_ = s.iloc[-1]
                    results[f"OVL.SMA_{ln}"] = None if pd.isna(v_) else float(v_)
        for ln in [5, 10, 12, 20, 26, 50]:
            if hasattr(ta, "ema"):
                e = ta.ema(c, length=ln)
                if e is not None and not e.dropna().empty:
                    v_ = e.iloc[-1]
                    results[f"OVL.EMA_{ln}"] = None if pd.isna(v_) else float(v_)
        for ln in [10, 14, 20]:
            if hasattr(ta, "adx"):
                a = ta.adx(h, l, c, length=ln)
                if a is not None and not a.dropna().empty:
                    results[f"TRD.ADX_{ln}"] = None if pd.isna(a.iloc[-1, 0]) else float(a.iloc[-1, 0])
        for ln in [14]:
            if hasattr(ta, "atr"):
                at = ta.atr(h, l, c, length=ln)
                if at is not None and not at.dropna().empty:
                    results[f"VOL.ATR_{ln}"] = None if pd.isna(at.iloc[-1]) else float(at.iloc[-1])
    except Exception:
        pass

    results["_errors"] = errors[:15] if errors else None
    results["_count"] = len([k for k in results if not k.startswith("_")])
    return results

@st.cache_data(ttl=600, show_spinner=False)
def compute_cdl(tk):
    try:
        import pandas_ta_classic as ta
    except ImportError:
        return {"_error": "Install pandas_ta_classic"}

    df = fetch_prices(tk)
    if df is None or df.empty:
        return {}

    results = {}
    try:
        cdl = ta.cdl_pattern(df["Open"], df["High"], df["Low"], df["Close"], name="all")
        if cdl is not None and not cdl.empty:
            for col in cdl.columns:
                try:
                    val = cdl[col].iloc[-1]
                    results[f"CDL.{col}"] = None if pd.isna(val) else float(val)
                except Exception:
                    results[f"CDL.{col}"] = None
    except Exception as e:
        results["_error"] = str(e)[:60]
    return results

@st.cache_data(ttl=600, show_spinner=False)
def compute_stat_risk(tk):
    df = fetch_prices(tk)
    if df is None or df.empty or len(df) < 30:
        return {}

    c = df["Close"]
    rets = c.pct_change().dropna()
    results = {}

    # Statistical
    try:
        results["STAT.Mean_Return"] = float(rets.mean())
        results["STAT.Median_Return"] = float(rets.median())
        results["STAT.Std_Return"] = float(rets.std())
        results["STAT.Skew"] = float(rets.skew()) if len(rets) > 3 else None
        results["STAT.Kurtosis"] = float(rets.kurtosis()) if len(rets) > 3 else None
        results["STAT.Q25_Price"] = float(c.quantile(0.25))
        results["STAT.Q50_Price"] = float(c.quantile(0.50))
        results["STAT.Q75_Price"] = float(c.quantile(0.75))
        results["STAT.Zscore_Price"] = float((c.iloc[-1] - c.mean()) / c.std()) if c.std() > 0 else None
    except Exception:
        pass

    # Risk
    try:
        ann_ret = rets.mean() * 252
        ann_vol = rets.std() * np.sqrt(252)
        rf = 0.05
        results["RISK.Annual_Return_%"] = float(ann_ret * 100)
        results["RISK.Annual_Vol_%"] = float(ann_vol * 100)
        results["RISK.Sharpe"] = float((ann_ret - rf) / ann_vol) if ann_vol > 0 else None
        downside = rets[rets < 0].std() * np.sqrt(252)
        results["RISK.Sortino"] = float((ann_ret - rf) / downside) if downside > 0 else None
        cm = c.cummax()
        dd = (c - cm) / cm
        max_dd = abs(dd.min())
        results["RISK.Max_Drawdown_%"] = float(dd.min() * 100)
        results["RISK.Calmar"] = float(ann_ret / max_dd) if max_dd > 0 else None
        try:
            var95 = np.percentile(rets, 5)
            cvar95 = rets[rets <= var95].mean()
            results["RISK.VaR_95_%"] = float(var95 * 100)
            results["RISK.CVaR_95_%"] = float(cvar95 * 100)
        except Exception:
            pass
    except Exception:
        pass

    # Beta/Alpha vs IHSG
    try:
        ihsg = yf.Ticker("^JKSE").history(period="1y", auto_adjust=False)
        if not ihsg.empty:
            ir = ihsg["Close"].pct_change().dropna()
            common = rets.index.intersection(ir.index)
            if len(common) > 30:
                sr = rets.loc[common]
                ir2 = ir.loc[common]
                cov = np.cov(sr, ir2)[0][1]
                var_i = ir2.var()
                beta = cov / var_i if var_i > 0 else None
                alpha = ((sr.mean() - beta * ir2.mean()) * 252) if beta is not None else None
                corr = sr.corr(ir2)
                te = (sr - ir2).std() * np.sqrt(252)
                er = (sr.mean() - ir2.mean()) * 252
                results["RISK.Beta_IHSG"] = float(beta) if beta is not None else None
                results["RISK.Alpha_Annual_%"] = float(alpha * 100) if alpha is not None else None
                results["RISK.Corr_IHSG"] = float(corr) if not pd.isna(corr) else None
                results["RISK.Info_Ratio"] = float(er / te) if te > 0 else None
    except Exception:
        pass

    return results

@st.cache_data(ttl=600, show_spinner=False)
def compute_pivot_sr_vwap(tk):
    df = fetch_prices(tk)
    if df is None or df.empty:
        return {}

    results = {}
    h, l, c, v = df["High"], df["Low"], df["Close"], df["Volume"]

    if len(df) >= 2:
        prev = df.iloc[-2]
        pp = (prev["High"] + prev["Low"] + prev["Close"]) / 3
        results["PIVOT.PP"] = float(pp)
        results["PIVOT.R1"] = float(2 * pp - prev["Low"])
        results["PIVOT.R2"] = float(pp + (prev["High"] - prev["Low"]))
        results["PIVOT.R3"] = float(prev["High"] + 2 * (pp - prev["Low"]))
        results["PIVOT.S1"] = float(2 * pp - prev["High"])
        results["PIVOT.S2"] = float(pp - (prev["High"] - prev["Low"]))
        results["PIVOT.S3"] = float(prev["Low"] - 2 * (prev["High"] - pp))

    for w in [20, 50, 100]:
        if len(df) >= w:
            results[f"SR.Support_{w}d"] = float(df["Low"].rolling(w).min().iloc[-1])
            results[f"SR.Resistance_{w}d"] = float(df["High"].rolling(w).max().iloc[-1])

    if len(v) > 0:
        typical = (h + l + c) / 3
        vwap = (typical * v).cumsum() / v.cumsum()
        results["CTX.VWAP"] = float(vwap.iloc[-1])
        results["CTX.Price_vs_VWAP_%"] = float((c.iloc[-1] - vwap.iloc[-1]) / vwap.iloc[-1] * 100)

    if len(v) >= 20:
        avg_v = v.rolling(20).mean().iloc[-1]
        results["CTX.RVOL_20d"] = float(v.iloc[-1] / avg_v) if avg_v > 0 else None

    return results

@st.cache_data(ttl=600, show_spinner=False)
def compute_extended_fundamental(tk, info, last_price):
    results = {}

    def g(k):
        if not isinstance(info, dict):
            return None
        v = info.get(k)
        if v is None:
            return None
        if isinstance(v, pd.Series):
            if v.empty: return None
            try: v = v.iloc[0]
            except Exception: return None
        if isinstance(v, (list, tuple)):
            if not v: return None
            v = v[0]
        if hasattr(v, "item") and not isinstance(v, (int, float, str, bool)):
            try: v = v.item()
            except (ValueError, TypeError): pass
        try:
            if pd.isna(v): return None
        except (TypeError, ValueError): pass
        try:
            if v in (None, 0, "None", "", 0.0, "nan", "N/A"): return None
        except TypeError: pass
        return v

    results["PER"] = g("trailingPE")
    results["Forward_PE"] = g("forwardPE")
    results["PEG"] = g("pegRatio")
    results["PBV"] = g("priceToBook")
    results["EV_EBITDA"] = g("enterpriseToEbitda")
    results["EV_Revenue"] = g("enterpriseToRevenue")
    results["PS_Ratio"] = g("priceToSalesTrailing12Months")
    _roe = g("returnOnEquity"); results["ROE_%"] = (_roe * 100) if _roe else None
    _roa = g("returnOnAssets"); results["ROA_%"] = (_roa * 100) if _roa else None
    _roic = g("returnOnCapital"); results["ROIC_%"] = (_roic * 100) if _roic else None
    results["EPS"] = g("trailingEps")
    results["Forward_EPS"] = g("forwardEps")
    results["Book_Value"] = g("bookValue")
    results["DER"] = g("debtToEquity")
    results["Market_Cap"] = g("marketCap")
    results["Enterprise_Value"] = g("enterpriseValue")
    _dy = g("dividendYield"); results["Div_Yield_%"] = (_dy * 100) if _dy else None
    results["Payout_Ratio"] = g("payoutRatio")
    _rg = g("revenueGrowth"); results["Revenue_Growth_%"] = (_rg * 100) if _rg else None
    _eg = g("earningsGrowth"); results["Earnings_Growth_%"] = (_eg * 100) if _eg else None
    _pm = g("profitMargins"); results["Profit_Margin_%"] = (_pm * 100) if _pm else None
    _om = g("operatingMargins"); results["Operating_Margin_%"] = (_om * 100) if _om else None
    _gm = g("grossMargins"); results["Gross_Margin_%"] = (_gm * 100) if _gm else None
    results["Current_Ratio"] = g("currentRatio")
    results["Quick_Ratio"] = g("quickRatio")
    results["FCF"] = g("freeCashflow")
    results["Operating_CF"] = g("operatingCashflow")
    results["Total_Cash"] = g("totalCash")
    results["Total_Debt"] = g("totalDebt")
    results["Total_Revenue"] = g("totalRevenue")
    results["Gross_Profit"] = g("grossProfits")
    results["EBITDA"] = g("ebitda")
    results["Net_Income"] = g("netIncomeToCommon")
    results["Beta"] = g("beta")
    results["52W_High"] = g("fiftyTwoWeekHigh")
    results["52W_Low"] = g("fiftyTwoWeekLow")
    results["50D_Avg"] = g("fiftyDayAverage")
    results["200D_Avg"] = g("twoHundredDayAverage")
    results["Shares_Outstanding"] = g("sharesOutstanding")
    results["Float_Shares"] = g("floatShares")
    _hi = g("heldPercentInsiders"); results["Held_%_Insiders"] = (_hi * 100) if _hi else None
    _hinst = g("heldPercentInstitutions"); results["Held_%_Institutions"] = (_hinst * 100) if _hinst else None
    results["Short_Ratio"] = g("shortRatio")
    results["Avg_Volume"] = g("averageVolume")
    results["Sector"] = g("sector")
    results["Industry"] = g("industry")

    eps = g("trailingEps")
    bv = g("bookValue")

    if eps and bv and eps > 0 and bv > 0:
        results["Graham_Number"] = float((22.5 * eps * bv) ** 0.5)
        if last_price and last_price > 0:
            results["Graham_MoS_%"] = float((results["Graham_Number"] - last_price) / results["Graham_Number"] * 100)

    if eps and last_price and eps > 0:
        results["Earnings_Yield_%"] = float(eps / last_price * 100)

    fcf = g("freeCashflow")
    mcap = g("marketCap")
    if fcf and mcap and mcap > 0:
        results["FCF_Yield_%"] = float(fcf / mcap * 100)

    # DCF simple
    if fcf and fcf > 0 and mcap and mcap > 0:
        growth = g("earningsGrowth") or 0.05
        growth = max(-0.10, min(0.30, growth))
        discount = 0.10
        terminal_g = 0.02

        dcf_value = 0
        for year in range(1, 6):
            projected_fcf = fcf * ((1 + growth) ** year)
            dcf_value += projected_fcf / ((1 + discount) ** year)
        terminal = (fcf * ((1 + growth) ** 5) * (1 + terminal_g)) / (discount - terminal_g)
        dcf_value += terminal / ((1 + discount) ** 5)

        shares = g("sharesOutstanding")
        if shares and shares > 0:
            fair_price = dcf_value / shares
            results["DCF_Fair_Value"] = float(fair_price)
            if last_price and fair_price > 0:
                results["DCF_MoS_%"] = float((fair_price - last_price) / fair_price * 100)

    return results

def compute_bandar(db_row):
    if not db_row:
        return {}

    def num(x):
        if x is None: return None
        try:
            if pd.isna(x): return None
        except (TypeError, ValueError): pass
        try: return float(x)
        except (TypeError, ValueError): return None

    band = {}
    fb = num(db_row.get("foreign_buy"))
    fs = num(db_row.get("foreign_sell"))
    bid = num(db_row.get("bid"))
    off = num(db_row.get("offer"))
    band["Foreign_Buy"] = fb
    band["Foreign_Sell"] = fs
    band["Foreign_Net"] = (fb - fs) if (fb is not None and fs is not None) else None
    band["Bid"] = bid
    band["Offer"] = off
    band["Bid_Volume"] = num(db_row.get("bid_volume"))
    band["Offer_Volume"] = num(db_row.get("offer_volume"))
    band["Spread_%"] = ((off - bid) / bid * 100) if (bid and off) else None
    band["Frequency"] = num(db_row.get("frequency"))
    band["Non_Regular_Volume"] = num(db_row.get("non_regular_volume"))
    band["Non_Regular_Value"] = num(db_row.get("non_regular_value"))
    band["Volume"] = num(db_row.get("volume"))
    band["Value"] = num(db_row.get("value"))
    band["DB_Date"] = db_row.get("date")
    if band["Bid_Volume"] and band["Offer_Volume"] and band["Offer_Volume"] > 0:
        band["Bid_Offer_Ratio"] = band["Bid_Volume"] / band["Offer_Volume"]
    return band

def compute_sentiment(news):
    sent = {"News_Count": len(news)}
    if news:
        pos_w = {"naik", "growth", "positive", "profit", "bullish", "up", "menguat", "rally", "surge", "gain",
                 "record", "strong", "beat", "outperform", "upgrade", "buy"}
        neg_w = {"turun", "down", "loss", "bearish", "weak", "meleset", "fall", "decline", "crash", "drop",
                 "cut", "downgrade", "sell", "risk", "concern", "miss"}
        scores = []
        for n in news[:30]:
            t = (n.get("title") or "").lower()
            if t:
                p = sum(1 for w in pos_w if w in t)
                ng = sum(1 for w in neg_w if w in t)
                scores.append(p - ng)
        if scores:
            total = sum(scores)
            sent["News_Sentiment_Score"] = total
            sent["News_Sentiment_Label"] = "Bullish" if total > 0 else ("Bearish" if total < 0 else "Neutral")
            sent["News_Positive_Count"] = sum(1 for s in scores if s > 0)
            sent["News_Negative_Count"] = sum(1 for s in scores if s < 0)
            sent["News_Neutral_Count"] = sum(1 for s in scores if s == 0)
    return sent

def evaluate_screener_extended(ticker, tk_jk, master_row, db_row, ta_data):
    df_p = fetch_prices(tk_jk)
    results = []
    if df_p is None or df_p.empty:
        return results
    df_p = df_p.dropna(subset=["Close"]).copy()
    if len(df_p) < 2:
        return results

    c = df_p["Close"]
    h = df_p["High"]
    l = df_p["Low"]
    v = df_p["Volume"]
    o = df_p["Open"]

    last = float(c.iloc[-1])
    prev_close = float(c.iloc[-2])
    last_open = float(o.iloc[-1])
    last_high = float(h.iloc[-1])
    last_low = float(l.iloc[-1])
    vol_last = float(v.iloc[-1])
    vol_avg20 = float(v.rolling(20).mean().iloc[-1]) if len(v) >= 20 else vol_last
    vol_prev = float(v.iloc[-2]) if len(v) > 1 else 0

    remarks = master_row.get("remarks", "") if master_row else ""
    freq = master_row.get("frequency") if master_row else 0
    offer = master_row.get("offer") if master_row else None
    bid = master_row.get("bid") if master_row else None
    bid_vol = master_row.get("bid_volume") if master_row else None
    off_vol = master_row.get("offer_volume") if master_row else None
    fbuy = master_row.get("foreign_buy") if master_row else None
    fsell = master_row.get("foreign_sell") if master_row else None
    nonreg = master_row.get("non_regular_volume") if master_row else None
    value = master_row.get("value") if master_row else None

    def add(no, kat, ind, status, lulus, detail=""):
        results.append({"No": no, "Kategori": kat, "Indikator": ind, "Status": status, "Lulus": lulus, "Detail": str(detail)})

    def num(x):
        if x is None: return None
        try:
            if pd.isna(x): return None
        except (TypeError, ValueError): pass
        try: return float(x)
        except (TypeError, ValueError): return None

    freq_n = num(freq)
    offer_n = num(offer)
    bid_n = num(bid)
    bid_vol_n = num(bid_vol)
    off_vol_n = num(off_vol)
    fbuy_n = num(fbuy)
    fsell_n = num(fsell)
    nonreg_n = num(nonreg)
    value_n = num(value)

    rem_str = str(remarks).upper()
    rem_bad = "X" in rem_str or "E" in rem_str
    add(3, "Data Dasar", "Remarks tidak X/E", "Veto", "❌" if rem_bad else "✅", str(remarks)[:30] if remarks else "—")

    if bid_vol_n is not None and off_vol_n is not None:
        add(20, "Data Dasar", "Bid Vol > Offer Vol", "Veto",
            "✅" if bid_vol_n > off_vol_n else "❌", f"{bid_vol_n:,.0f} vs {off_vol_n:,.0f}")
    else:
        add(20, "Data Dasar", "Bid Vol > Offer Vol", "Veto", "🔒", "Butuh data live")

    if fbuy_n is not None and fsell_n is not None:
        fnet = fbuy_n - fsell_n
        add(25, "Data Dasar", "Foreign Net Buy", "Veto", "✅" if fnet > 0 else "❌", f"Net {fnet:+,.0f}")
    else:
        add(25, "Data Dasar", "Foreign Net Buy", "Veto", "🔒", "Butuh data live")

    if bid_n and offer_n:
        spread = (offer_n - bid_n) / bid_n * 100
        add(68, "Closing", "Spread ≤ 0.5%", "Veto", "✅" if spread <= 0.5 else "❌", f"{spread:.2f}%")
    else:
        add(68, "Closing", "Spread ≤ 0.5%", "Veto", "🔒", "Butuh bid/offer")

    rsi = None
    for k, v_ in (ta_data or {}).items():
        if "RSI" in k and "14" in k and isinstance(v_, (int, float)):
            rsi = v_; break
    if rsi is None:
        for k, v_ in (ta_data or {}).items():
            if "RSI" in k and isinstance(v_, (int, float)):
                rsi = v_; break

    if rsi is not None:
        add(55, "Momentum", "RSI < 50 atau > 80 (Veto)", "Veto", "❌" if 50 <= rsi <= 80 else "✅", f"RSI {rsi:.1f}")
    else:
        add(55, "Momentum", "RSI < 50 atau > 80 (Veto)", "Veto", "🔒", "RSI tidak tersedia")

    add(34, "Broker", "Big Acc > Big Dist", "Veto", "🔒", "Butuh broker live")
    add(37, "Broker", "Bebas Broker Hama", "Veto", "🔒", "Butuh broker live")
    add(66, "Closing", "Benteng Atas 15.25", "Veto", "🔒", "Butuh data real-time")
    add(67, "Closing", "Net Flow 15m Positif", "Veto", "🔒", "Butuh data real-time")
    add(69, "Closing", "Tidak Ada Ask Raksasa", "Veto", "🔒", "Butuh orderbook")

    add(5, "Data Dasar", "Open Price > 0", "Wajib", "✅" if last_open > 0 else "❌", f"{last_open:.0f}")
    add(8, "Data Dasar", "Close ≥ 95% High", "Wajib", "✅" if last >= 0.95 * last_high else "❌", f"C:{last:.0f}/H:{last_high:.0f}")
    add(10, "Data Dasar", "Close > Open & > Prev", "Wajib",
        "✅" if (last > last_open and last > prev_close) else "❌", f"C:{last:.0f} O:{last_open:.0f} P:{prev_close:.0f}")
    change_pct = ((last - prev_close) / prev_close * 100) if prev_close else 0
    add(11, "Data Dasar", "Selisih 0-12%", "Wajib", "✅" if 0 <= change_pct <= 12 else "❌", f"{change_pct:+.2f}%")
    add(12, "Data Dasar", "Volume > Avg20 & > Kemarin", "Wajib",
        "✅" if (vol_last > vol_avg20 and vol_last > vol_prev) else "❌",
        f"{vol_last/vol_avg20:.2f}x avg" if vol_avg20 else "")

    if value_n:
        add(14, "Data Dasar", "Nilai Transaksi ≥ Rp 5 M", "Wajib",
            "✅" if value_n >= 5_000_000_000 else "❌", f"Rp {value_n/1e9:.2f}B")
    else:
        add(14, "Data Dasar", "Nilai Transaksi ≥ Rp 5 M", "Wajib", "🔒", "—")

    if offer_n and bid_n:
        add(17, "Data Dasar", "Offer ≥ Close", "Wajib", "✅" if offer_n >= last else "❌", f"Offer {offer_n:.0f} vs Close {last:.0f}")
    else:
        add(17, "Data Dasar", "Offer ≥ Close", "Wajib", "🔒", "Butuh offer")

    if nonreg_n is not None and vol_last:
        nr_pct = nonreg_n / vol_last * 100
        add(26, "Data Dasar", "Non-Reg Vol < 50%", "Wajib", "✅" if nr_pct < 50 else "❌", f"{nr_pct:.1f}%")
    else:
        add(26, "Data Dasar", "Non-Reg Vol < 50%", "Wajib", "🔒", "—")

    add(29, "Filter", "Tidak Overbought 3 Hari (<20%)", "Wajib", "⚠️", "Belum diimplementasi")

    ma20 = ma50 = ma60 = ma200 = None
    for k, v_ in (ta_data or {}).items():
        if "SMA" in k:
            if ".20" in k or "_20" in k: ma20 = v_
            if ".50" in k or "_50" in k: ma50 = v_
            if ".60" in k or "_60" in k: ma60 = v_
            if ".200" in k or "_200" in k: ma200 = v_

    if ma20 is not None:
        add(38, "Trend", "Close > MA20 & MA20 naik", "Wajib", "✅" if last > ma20 else "❌", f"C:{last:.0f} MA20:{ma20:.0f}")
    else:
        add(38, "Trend", "Close > MA20 & MA20 naik", "Wajib", "🔒", "MA20 tidak tersedia")

    if ma20 and ma60:
        add(39, "Trend", "MA5 > MA20 > MA60", "Wajib", "⚠️", f"MA20:{ma20:.0f} MA60:{ma60:.0f}")
    if ma50 and ma200:
        add(40, "Trend", "MA50 > MA200", "Wajib", "✅" if ma50 > ma200 else "❌", f"MA50:{ma50:.0f} MA200:{ma200:.0f}")
    else:
        add(40, "Trend", "MA50 > MA200", "Wajib", "🔒", "MA50/200 tidak tersedia")

    adx = None
    for k, v_ in (ta_data or {}).items():
        if "ADX" in k and ("14" in k or k.endswith("ADX")):
            adx = v_; break
    if adx is not None:
        add(42, "Trend", "ADX > 20", "Wajib/Ideal", "✅" if adx > 20 else "❌", f"ADX {adx:.1f}")
    else:
        add(42, "Trend", "ADX > 20", "Wajib/Ideal", "🔒", "—")

    if rsi is not None:
        add(54, "Momentum", "RSI 55-75", "Wajib", "✅" if 55 <= rsi <= 75 else "❌", f"RSI {rsi:.1f}")

    macd_h = None
    for k, v_ in (ta_data or {}).items():
        if "MACDh" in k or "MACD_Hist" in k:
            macd_h = v_; break
    if macd_h is not None:
        add(53, "Momentum", "MACD Bullish", "Wajib", "✅" if macd_h > 0 else "❌", f"Hist {macd_h:.4f}")
    else:
        add(53, "Momentum", "MACD Bullish", "Wajib", "🔒", "—")

    add(30, "Broker", "Top Broker Net Buy", "Wajib", "🔒", "Butuh broker live")
    add(35, "Bandarmology", "Bandar Value & Movement", "Wajib", "🔒", "Butuh broker live")
    add(36, "Bandarmology", "Bandar Volume Lonjakan", "Wajib", "🔒", "Butuh broker live")
    add(62, "Konfirmasi", "Close > VWAP", "Wajib", "⚠️", "Lihat tab Context")
    add(64, "Konteks", "Korelasi Sektor Positif", "Wajib", "🔒", "Butuh data sektor")

    add(9, "Data Dasar", "Low > Prev Close (Ideal)", "Ideal",
        "✅" if last_low > prev_close else "❌", f"L:{last_low:.0f} P:{prev_close:.0f}")
    if vol_avg20:
        add(13, "Data Dasar", "Volume < 3x Avg (Moderasi)", "Ideal",
            "✅" if vol_last < 3 * vol_avg20 else "❌", f"{vol_last/vol_avg20:.2f}x")
    if freq_n:
        add(15, "Data Dasar", "Frekuensi ≥ 500", "Ideal", "✅" if freq_n >= 500 else "❌", f"{freq_n:,.0f}")

    dc_u = None
    for k, v_ in (ta_data or {}).items():
        if "DCU" in k or ("Donchian" in k and "U" in k):
            dc_u = v_; break
    if dc_u is not None:
        add(49, "S&R", "Donchian Upper Breakout", "Ideal", "✅" if last > dc_u else "❌", f"C:{last:.0f} DCU:{dc_u:.0f}")
    else:
        add(49, "S&R", "Donchian Upper Breakout", "Ideal", "🔒", "—")

    bb_width = None
    for k, v_ in (ta_data or {}).items():
        if "BBB" in k or "BBW" in k:
            bb_width = v_; break
    if bb_width is not None:
        add(59, "Volatilitas", "Bollinger Bands Melebar", "Ideal", "✅" if bb_width > 0.05 else "❌", f"{bb_width*100:.2f}%")
    else:
        add(59, "Volatilitas", "Bollinger Bands Melebar", "Ideal", "🔒", "—")

    atr = None
    for k, v_ in (ta_data or {}).items():
        if "ATR" in k and "NATR" not in k:
            atr = v_; break
    if atr is not None:
        add(60, "Volatilitas", "ATR Meningkat", "Ideal", "⚠️", f"ATR {atr:.2f}")
    else:
        add(60, "Volatilitas", "ATR Meningkat", "Ideal", "🔒", "—")

    add(51, "Candlestick", "Candlestick Bullish Primer", "Wajib/Ideal", "⚠️", "Lihat tab Candlestick")
    add(71, "Eksekusi", "Pre-Opening Gap Up", "Final", "🔒", "Butuh data pre-open")
    add(72, "Eksekusi", "Net Flow Pre-Opening", "Final", "🔒", "Butuh data pre-open")

    return results

def render_all(data, include_nan=True, height=500):
    if not data:
        st.info("Tidak ada data.")
        return
    rows = []
    n_valid = 0
    n_nan = 0
    for k, v in data.items():
        if k.startswith("_"):
            continue
        is_nan = False
        if v is None:
            is_nan = True
        else:
            try:
                if isinstance(v, (int, float, np.number)) and pd.isna(v):
                    is_nan = True
            except (TypeError, ValueError):
                pass
            if isinstance(v, str) and v.strip().lower() in ("nan", "none", "null"):
                is_nan = True

        if is_nan:
            n_nan += 1
            if include_nan:
                rows.append({"Indicator": k, "Value": "⚠️ NaN", "Status": "NaN"})
        else:
            n_valid += 1
            if isinstance(v, (int, float, np.number)):
                val = f"{float(v):,.4f}"
            else:
                val = str(v)
            rows.append({"Indicator": k, "Value": val, "Status": "✅"})

    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, width="stretch", height=height)

    st.caption(f"✅ {n_valid} valid · ⚠️ {n_nan} NaN · Total {n_valid + n_nan}")

def compute_total_score(ta_data, fund_data, bandar_data, sentiment_data, stat_risk, screener, last_price):
    """Weighted score 0-100: Teknikal 35% + Fundamental 30% + Bandar 15% + Sentiment 10% + Screener 10%."""
    scores = {}

    # === TECHNICAL SCORE (35%) ===
    tech = 50
    rsi = None
    for k, v in (ta_data or {}).items():
        if "RSI" in k and "14" in k and isinstance(v, (int, float)) and not pd.isna(v):
            rsi = v; break
    if rsi is None:
        for k, v in (ta_data or {}).items():
            if "RSI" in k and isinstance(v, (int, float)) and not pd.isna(v):
                rsi = v; break
    if rsi is not None:
        if 40 <= rsi <= 70: tech += 15
        elif 30 <= rsi < 40: tech += 10
        elif rsi > 70: tech -= 10
        else: tech += 5

    macd_h = None
    for k, v in (ta_data or {}).items():
        kl = k.lower()
        if ("macdh" in kl or "macd_hist" in kl) and isinstance(v, (int, float)) and not pd.isna(v):
            macd_h = v; break
    if macd_h is not None:
        tech += 15 if macd_h > 0 else -10

    adx = None
    for k, v in (ta_data or {}).items():
        if "ADX" in k and isinstance(v, (int, float)) and not pd.isna(v):
            adx = v; break
    if adx is not None:
        tech += 10 if adx > 20 else -5

    ma20 = ma50 = ma200 = None
    for k, v in (ta_data or {}).items():
        if "SMA" in k and isinstance(v, (int, float)) and not pd.isna(v):
            kl = k.lower()
            if ".20." in kl or kl.endswith("_20") or kl.endswith(".20"): ma20 = v
            if ".50." in kl or kl.endswith("_50") or kl.endswith(".50"): ma50 = v
            if ".200." in kl or kl.endswith("_200") or kl.endswith(".200"): ma200 = v
    if last_price and ma20:
        tech += 10 if last_price > ma20 else -5
    if last_price and ma50:
        tech += 10 if last_price > ma50 else -5
    if last_price and ma20 and ma50 and ma200:
        if last_price > ma20 > ma50 > ma200: tech += 10
        elif last_price > ma50 > ma200: tech += 5

    scores["technical"] = max(0, min(100, tech))

    # === FUNDAMENTAL SCORE (30%) ===
    fund = 50
    def _g(k):
        v = (fund_data or {}).get(k)
        if v is None: return None
        try:
            if pd.isna(v): return None
        except (TypeError, ValueError): pass
        return v

    per = _g("PER")
    if per is not None:
        if 0 < per < 10: fund += 15
        elif per < 15: fund += 10
        elif per > 25: fund -= 10

    pbv = _g("PBV")
    if pbv is not None:
        if 0 < pbv < 1: fund += 10
        elif pbv < 2: fund += 5
        elif pbv > 3: fund -= 5

    roe = _g("ROE_%")
    if roe is not None:
        if roe > 20: fund += 15
        elif roe > 15: fund += 10
        elif roe > 10: fund += 5
        else: fund -= 5

    graham_mos = _g("Graham_MoS_%")
    if graham_mos is not None:
        if graham_mos > 30: fund += 15
        elif graham_mos > 0: fund += 5
        else: fund -= 10

    dcf_mos = _g("DCF_MoS_%")
    if dcf_mos is not None:
        if dcf_mos > 30: fund += 10
        elif dcf_mos > 0: fund += 5
        else: fund -= 10

    div_y = _g("Div_Yield_%")
    if div_y is not None and div_y > 3:
        fund += 5

    scores["fundamental"] = max(0, min(100, fund))

    # === BANDARMOLOGY SCORE (15%) ===
    band = 50
    fnet = (bandar_data or {}).get("Foreign_Net")
    if fnet is not None and not pd.isna(fnet):
        band += 20 if fnet > 0 else -15
    spread = (bandar_data or {}).get("Spread_%")
    if spread is not None and not pd.isna(spread):
        band += 15 if spread < 0.5 else -5
    bid_ratio = (bandar_data or {}).get("Bid_Offer_Ratio")
    if bid_ratio is not None and not pd.isna(bid_ratio):
        band += 10 if bid_ratio > 1 else -5
    scores["bandar"] = max(0, min(100, band))

    # === SENTIMENT SCORE (10%) ===
    sent = 50
    ss = (sentiment_data or {}).get("News_Sentiment_Score")
    if ss is not None and not pd.isna(ss):
        if ss > 2: sent += 20
        elif ss > 0: sent += 10
        elif ss < -2: sent -= 20
        elif ss < 0: sent -= 10
    scores["sentiment"] = max(0, min(100, sent))

    # === SCREENER SCORE (10%) ===
    if screener:
        veto_wajib = [r for r in screener if r.get("Status") in ("Veto", "Wajib")]
        passed_vw = sum(1 for r in veto_wajib if r.get("Lulus") == "✅")
        total_vw = sum(1 for r in veto_wajib if r.get("Lulus") in ("✅", "❌"))
        scores["screener"] = max(0, min(100, int(passed_vw / total_vw * 100))) if total_vw > 0 else 50
    else:
        scores["screener"] = 50

    weights = {"technical": 0.35, "fundamental": 0.30, "bandar": 0.15, "sentiment": 0.10, "screener": 0.10}
    scores["total"] = int(round(sum(scores[k] * weights[k] for k in weights)))
    return scores



# ===== BANDARMOLOGY STOCKBIT-STYLE HELPERS =====
import plotly.graph_objects as go
import plotly.express as px

IDX_BEI_DATA = "/home/server/idx-bei/data"

@st.cache_data(ttl=600, show_spinner=False)
def fetch_broker_summary_idxbei(ticker, start_date=None, end_date=None):
    """Baca broker summary dari idx-bei toolkit (Parquet/DuckDB)."""
    try:
        import glob as _glob
        import pyarrow.parquet as pq
    except ImportError:
        return pd.DataFrame()

    # Coba beberapa kemungkinan path
    patterns = [
        f"{IDX_BEI_DATA}/**/broker_summary*.parquet",
        f"{IDX_BEI_DATA}/**/*broker*.parquet",
        f"{IDX_BEI_DATA}/parquet/broker_summary*.parquet",
        f"{IDX_BEI_DATA}/timeseries/broker_summary/**/*.parquet",
    ]
    files = []
    for pat in patterns:
        files.extend(_glob.glob(pat, recursive=True))
    files = sorted(set(files))
    if not files:
        return pd.DataFrame()

    dfs = []
    for f in files:
        try:
            df = pq.read_table(f).to_pandas()
            dfs.append(df)
        except Exception:
            continue
    if not dfs:
        return pd.DataFrame()

    df = pd.concat(dfs, ignore_index=True)
    # Normalisasi kolom
    colmap = {}
    for c in df.columns:
        cl = str(c).lower()
        if "ticker" in cl or "code" in cl or "symbol" in cl:
            colmap[c] = "ticker"
        elif "date" in cl:
            colmap[c] = "date"
        elif "broker" in cl or "firm" in cl or "participant" in cl:
            colmap[c] = "broker"
        elif "buy" in cl and ("value" in cl or "val" in cl):
            colmap[c] = "buy_value"
        elif "sell" in cl and ("value" in cl or "val" in cl):
            colmap[c] = "sell_value"
        elif "buy" in cl and ("lot" in cl or "vol" in cl):
            colmap[c] = "buy_volume"
        elif "sell" in cl and ("lot" in cl or "vol" in cl):
            colmap[c] = "sell_volume"
    df = df.rename(columns=colmap)

    # Filter ticker
    if "ticker" in df.columns:
        df = df[df["ticker"].astype(str).str.upper() == ticker.upper()]
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df = df.dropna(subset=["date"])
        if start_date:
            df = df[df["date"] >= pd.to_datetime(start_date)]
        if end_date:
            df = df[df["date"] <= pd.to_datetime(end_date)]

    return df


@st.cache_data(ttl=600, show_spinner=False)
def fetch_broker_summary_mcp(ticker, start_date, end_date):
    """Coba ambil dari jv-idx-mcp (port 8000)."""
    try:
        import httpx
        payload = {
            "jsonrpc": "2.0", "id": 1,
            "method": "tools/call",
            "params": {
                "name": "get_broker_summary",
                "arguments": {"code": ticker, "start_date": start_date, "end_date": end_date}
            }
        }
        r = httpx.post("http://localhost:8000/mcp", json=payload, timeout=60)
        if r.status_code == 200:
            data = r.json()
            # Parse hasil MCP (bisa list of dict atau nested)
            rows = []
            if isinstance(data, dict):
                content = data.get("result", {}).get("content", [])
                if isinstance(content, list):
                    for item in content:
                        if isinstance(item, dict) and "text" in item:
                            try:
                                parsed = __import__("json").loads(item["text"])
                                if isinstance(parsed, list):
                                    rows.extend(parsed)
                                elif isinstance(parsed, dict) and "data" in parsed:
                                    rows.extend(parsed["data"])
                            except Exception:
                                pass
            return pd.DataFrame(rows)
    except Exception:
        pass
    return pd.DataFrame()


def compute_bandarmology_stockbit(df_broker, df_prices):
    """Hitung Bandar Movement, Bandar Value, Bandar Volume, Foreign Flow, Foreign Strength, Frequency Analyzer."""
    result = {}
    if df_broker is None or df_broker.empty:
        return result

    df = df_broker.copy()
    df["date"] = pd.to_datetime(df["date"])

    # Pastikan kolom buy/sell value & volume ada
    for c in ["buy_value", "sell_value", "buy_volume", "sell_volume"]:
        if c not in df.columns:
            df[c] = 0.0
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)

    # Top 3 broker per tanggal (berdasarkan buy_value + sell_value untuk ranking)
    df["total_value"] = df["buy_value"] + df["sell_value"]
    daily = []

    for dt, grp in df.groupby("date"):
        # Top 3 buyers by buy_value
        top_buy = grp.sort_values("buy_value", ascending=False).head(3)
        # Top 3 sellers by sell_value
        top_sell = grp.sort_values("sell_value", ascending=False).head(3)

        net_volume = top_buy["buy_volume"].sum() - top_sell["sell_volume"].sum()
        net_value = top_buy["buy_value"].sum() - top_sell["sell_value"].sum()

        daily.append({
            "date": dt,
            "bandar_volume_net": float(net_volume),
            "bandar_value_net": float(net_value),
            "top3_buy_volume": float(top_buy["buy_volume"].sum()),
            "top3_sell_volume": float(top_sell["sell_volume"].sum()),
            "top3_buy_value": float(top_buy["buy_value"].sum()),
            "top3_sell_value": float(top_sell["sell_value"].sum()),
        })

    ddf = pd.DataFrame(daily).sort_values("date").set_index("date")
    ddf["bandar_movement_cum"] = ddf["bandar_volume_net"].cumsum()
    ddf["bandar_value_cum"] = ddf["bandar_value_net"].cumsum()
    ddf["bandar_movement_ma10"] = ddf["bandar_movement_cum"].rolling(10).mean()
    ddf["bandar_value_ma10"] = ddf["bandar_value_cum"].rolling(10).mean()

    # Foreign flow & strength dari df_prices + DB (kalau ada)
    if df_prices is not None and not df_prices.empty:
        p = df_prices.copy()
        if "foreign_buy" in p.columns and "foreign_sell" in p.columns:
            p["foreign_net"] = p["foreign_buy"].fillna(0) - p["foreign_sell"].fillna(0)
            p["foreign_total"] = p["foreign_buy"].fillna(0) + p["foreign_sell"].fillna(0)
            if "value" in p.columns:
                p["foreign_strength_%"] = p["foreign_total"] / (2 * p["value"].replace(0, np.nan)) * 100
            p["foreign_net_cum"] = p["foreign_net"].cumsum()
            if "frequency" in p.columns:
                p["freq_ma20"] = p["frequency"].rolling(20).mean()
                p["freq_ratio"] = p["frequency"] / p["freq_ma20"]
            result["prices_with_flow"] = p
        else:
            result["prices_with_flow"] = p

    result["daily_bandar"] = ddf
    return result



# ===== 3 LIBRARY HELPERS: quant-ohlcv-feature + tulip-rs + quantstats =====
QOHLCV_PATH = "/home/server/quant-ohlcv-feature"

@st.cache_data(ttl=600, show_spinner=False)
def compute_qohlcv_curated(tk):
    """Auto-discover SEMUA indikator quant-ohlcv-feature. Coba banyak arg pattern, tidak skip."""
    import sys, os
    if QOHLCV_PATH not in sys.path:
        sys.path.insert(0, QOHLCV_PATH)

    df_p = fetch_prices(tk)
    if df_p is None or df_p.empty:
        return {"_error": "No price data"}

    p = df_p.copy()
    p.columns = [str(c).lower() for c in p.columns]
    # Kolom proxy untuk modul yang butuh field crypto (quote_volume dll)
    if "quote_volume" not in p.columns:
        p["quote_volume"] = p["close"] * p["volume"]
    if "taker_buy_quote_asset_volume" not in p.columns:
        p["taker_buy_quote_asset_volume"] = p["quote_volume"] * 0.5
    if "amount" not in p.columns:
        p["amount"] = p["close"] * p["volume"]
    if "turnover" not in p.columns:
        p["turnover"] = p["close"] * p["volume"]

    orig_cols = set(p.columns)
    folders = ["momentum_feature", "trend_feature", "volatility_feature",
               "volume_feature", "composite_feature", "price_feature"]

    # Arg pattern — urut dari yang paling umum
    arg_patterns = [
        (14,), (20,), (5,), (10,), (12,), (30,), (50,), (60,), (100,), (200,),
        (14, 2), (20, 2), (14, 3), (20, 3),
        (14, 2.0), (14, 3.0), (20, 2.0), (20, 3.0),
        (12, 26, 9), (5, 35, 5), (14, 14, 3), (14, 14, 14), (20, 2, 2),
        (14, 14), (10, 10),
        (14, 14, 14, 14),
        (),
    ]

    results = {}
    errors = []
    called = 0
    skipped = 0

    for folder in folders:
        folder_path = os.path.join(QOHLCV_PATH, folder)
        if not os.path.isdir(folder_path):
            continue

        for fname in sorted(os.listdir(folder_path)):
            if not fname.endswith(".py") or fname == "__init__.py":
                continue
            mod_name = fname[:-3]
            full_mod = f"{folder}.{mod_name}"
            out_col = f"{folder[:3].upper()}.{mod_name}"

            try:
                mod = __import__(full_mod, fromlist=["signal"])
                fn = getattr(mod, "signal", None)
                if fn is None or not callable(fn):
                    skipped += 1
                    errors.append(f"{mod_name}: no signal fn")
                    continue
            except ImportError as e:
                errors.append(f"{mod_name}: import {str(e)[:40]}")
                skipped += 1
                continue
            except Exception as e:
                errors.append(f"{mod_name}: {str(e)[:40]}")
                skipped += 1
                continue

            success = False
            last_err = None
            for args_try in arg_patterns:
                try:
                    res = fn(p.copy(), *args_try, out_col)
                    if res is not None and isinstance(res, pd.DataFrame):
                        new_cols = [c for c in res.columns if c not in orig_cols]
                        if new_cols:
                            val = res[new_cols[0]].iloc[-1]
                            results[out_col] = None if pd.isna(val) else float(val)
                            called += 1
                            success = True
                            break
                except (TypeError, IndexError) as e:
                    last_err = type(e).__name__
                    continue
                except Exception as e:
                    last_err = str(e)[:30]
                    continue

            if not success:
                skipped += 1
                errors.append(f"{mod_name}: {last_err or 'no new col'}")

    results["_errors"] = errors[:30] if errors else None
    results["_count"] = called
    results["_skipped"] = skipped
    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_tulip_cdl(tk):
    """Candlestick patterns via tulip_rs.indicators.candlestick.indicator (all patterns, per bar)."""
    try:
        import numpy as np
        import tulip_rs
    except ImportError as e:
        return {"_error": f"Install: pip install tulip-rs ({e})"}

    df_p = fetch_prices(tk)
    if df_p is None or df_p.empty or len(df_p) < 10:
        return {"_error": "Data harga kurang (< 10 bar)"}

    o = df_p["Open"].astype(float).to_numpy()
    h = df_p["High"].astype(float).to_numpy()
    l = df_p["Low"].astype(float).to_numpy()
    c = df_p["Close"].astype(float).to_numpy()

    # API resmi: tulip_rs.indicators.candlestick.indicator([open,high,low,close], [params])
    cdl_out = None
    err_msg = None
    if hasattr(tulip_rs, "indicators") and hasattr(tulip_rs.indicators, "candlestick"):
        try:
            cdl_out, _ = tulip_rs.indicators.candlestick.indicator(
                [o, h, l, c], [5.0, 1.0, 1.0]
            )
        except Exception as e:
            err_msg = f"indicators.candlestick.indicator: {e}"
    else:
        err_msg = "tulip_rs.indicators.candlestick tidak ada"

    if cdl_out is None:
        # Fallback: versi lama dengan fungsi per pattern
        return {"_error": f"{err_msg}. Cek `dir(tulip_rs)` untuk API yang tersedia."}

    # cdl_out[0] = list per-bar; tiap bar berisi list pattern yang match
    bars = list(cdl_out[0]) if len(cdl_out) > 0 else []
    if not bars:
        return {"_error": "cdl_out[0] kosong"}

    last_bar = bars[-1] if len(bars) > 0 else []

    def _extract(p):
        """Ambil (name, forecast) dari pattern match (dict atau object)."""
        if isinstance(p, dict):
            name = p.get("name") or p.get("full_name") or p.get("japanese_name") or str(p)
            fc = p.get("forecast") or p.get("type") or p.get("direction") or ""
        else:
            name = (getattr(p, "name", None) or getattr(p, "full_name", None)
                    or getattr(p, "japanese_name", None) or str(p))
            fc = (getattr(p, "forecast", None) or getattr(p, "type", None)
                  or getattr(p, "direction", None) or "")
        return str(name), str(fc)

    # Hitung kemunculan per pattern di seluruh bar
    counts = {}
    for patterns in bars:
        for p in patterns:
            name, fc = _extract(p)
            slot = counts.setdefault(name, {"bull": 0, "bear": 0, "neutral": 0})
            fcl = fc.lower()
            if "bull" in fcl or "up" in fcl or "+" in fcl:
                slot["bull"] += 1
            elif "bear" in fcl or "down" in fcl or "-" in fcl:
                slot["bear"] += 1
            else:
                slot["neutral"] += 1

    last_names = set()
    for p in last_bar:
        name, _ = _extract(p)
        last_names.add(name)

    results = {}
    for name in sorted(counts):
        ct = counts[name]
        marker = " 🟢 BAR INI" if name in last_names else ""
        results[f"TULIP.{name}"] = f"B:{ct['bull']} S:{ct['bear']} N:{ct['neutral']}{marker}"

    results["_count"] = len(counts)
    results["_last_bar"] = ", ".join(sorted(last_names)) if last_names else "(tidak ada)"
    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_quantstats(tk):
    """Risk metrics dari quantstats."""
    try:
        import quantstats as qs
    except ImportError:
        return {"_error": "Install quantstats"}

    df_p = fetch_prices(tk)
    if df_p is None or df_p.empty or len(df_p) < 30:
        return {}

    rets = df_p["Close"].pct_change().dropna()
    if rets.empty:
        return {}

    results = {}
    for name, fn, mult in [
        ("Sharpe", lambda: qs.stats.sharpe(rets), 1),
        ("Sortino", lambda: qs.stats.sortino(rets), 1),
        ("Max_Drawdown_%", lambda: qs.stats.max_drawdown(rets), 100),
        ("Volatility_%", lambda: qs.stats.volatility(rets), 100),
        ("Calmar", lambda: qs.stats.calmar(rets), 1),
        ("Omega", lambda: qs.stats.omega(rets), 1),
        ("VaR_95", lambda: qs.stats.var(rets, confidence=0.95), 100),
        ("CVaR_95", lambda: qs.stats.cvar(rets, confidence=0.95), 100),
        ("Win_Rate_%", lambda: qs.stats.win_rate(rets), 100),
        ("Avg_Win_%", lambda: qs.stats.avg_win(rets), 100),
        ("Avg_Loss_%", lambda: qs.stats.avg_loss(rets), 100),
        ("Profit_Factor", lambda: qs.stats.profit_factor(rets), 1),
        ("Profit_Ratio", lambda: qs.stats.profit_ratio(rets), 1),
        ("Tail_Ratio", lambda: qs.stats.tail_ratio(rets), 1),
        ("Skew", lambda: qs.stats.skew(rets), 1),
        ("Kurtosis", lambda: qs.stats.kurtosis(rets), 1),
        ("R2", lambda: qs.stats.r_squared(rets), 1),
        ("Information_Ratio", lambda: qs.stats.information_ratio(rets), 1),
    ]:
        try:
            results[f"QS.{name}"] = float(fn() * mult)
        except Exception:
            pass

    results["_count"] = len([k for k in results if not k.startswith("_")])
    return results



# ===== TA-LIB DIRECT + FINTA HELPERS =====
@st.cache_data(ttl=600, show_spinner=False)
def compute_talib_direct(tk):
    """Enumerate SEMUA fungsi TA-Lib via abstract.Function (~150+)."""
    try:
        import talib
        from talib import abstract
    except ImportError as e:
        return {"_error": f"Install: pip install TA-Lib ({e})"}

    df_p = fetch_prices(tk)
    if df_p is None or df_p.empty:
        return {"_error": "No price data"}

    # abstract.Function expects standard OHLCV column names (capitalize)
    df_ta = df_p.copy()
    df_ta.columns = [str(c).capitalize() for c in df_ta.columns]

    results = {}
    errors = []
    n_called = 0
    n_failed = 0

    for name in talib.get_functions():
        try:
            fn = abstract.Function(name)
            result = fn(df_ta)

            if result is None:
                n_failed += 1
                continue

            if isinstance(result, pd.Series):
                val = result.iloc[-1] if len(result) > 0 else None
                if val is not None:
                    results[f"TL.{name}"] = None if pd.isna(val) else float(val)
                    n_called += 1
            elif isinstance(result, pd.DataFrame):
                for col in result.columns:
                    try:
                        val = result[col].iloc[-1]
                        results[f"TL.{name}.{col}"] = None if pd.isna(val) else float(val)
                    except Exception:
                        pass
                n_called += 1
            elif isinstance(result, tuple):
                for i, item in enumerate(result):
                    try:
                        if hasattr(item, "iloc"):
                            val = item.iloc[-1]
                        else:
                            val = item
                        results[f"TL.{name}.{i}"] = None if val is None or pd.isna(val) else float(val)
                    except Exception:
                        pass
                n_called += 1
            elif isinstance(result, (int, float)):
                results[f"TL.{name}"] = float(result)
                n_called += 1
        except Exception as e:
            errors.append(f"{name}: {str(e)[:30]}")
            n_failed += 1

    results["_count"] = n_called
    results["_failed"] = n_failed
    results["_errors"] = errors[:20] if errors else None
    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_finta(tk):
    """80+ indikator dari finta library."""
    try:
        from finta import TA
    except ImportError as e:
        return {"_error": f"Install: pip install finta ({e})"}

    df_p = fetch_prices(tk)
    if df_p is None or df_p.empty:
        return {"_error": "No price data"}

    # finta expects lowercase columns
    df = df_p.copy()
    df.columns = [str(c).lower() for c in df.columns]

    results = {}
    errors = []
    called = 0

    # Daftar method finta (yang populer)
    methods = [
        "SMA", "EMA", "WMA", "HMA", "VWAP", "VWAP_", "TP",
        "MACD", "PPO", "ROC", "RSI", "IFT_RSI", "MOM", "CCI", "CMO",
        "STOCH", "STOCHRSI", "WILLIAMS", "ULTOSC",
        "ADX", "DMI", "SAR", "TRIX", "DPO", "KST", "TDS", "BOP",
        "BBANDS", "BBW", "ATR", "TR", "KC", "CHANDELIER",
        "OBV", "ADL", "CMF", "MFI", "VZO", "FVE", "EOM", "VOL",
        "FISH", "KAMA", "IMO", "PIVOT", "PIVOT_FIB", "DO",
        "CHAIKIN", "CFTP", "ALMA", "SMMS", "WWS", "CI", "ERI",
    ]

    for name in methods:
        fn = getattr(TA, name, None)
        if fn is None:
            continue
        try:
            result = fn(df)
            if result is None:
                continue
            if isinstance(result, pd.Series):
                val = result.iloc[-1] if len(result) > 0 else None
                if val is not None:
                    results[f"FINTA.{name}"] = None if pd.isna(val) else float(val)
                    called += 1
            elif isinstance(result, pd.DataFrame):
                for col in result.columns:
                    try:
                        val = result[col].iloc[-1]
                        results[f"FINTA.{name}.{col}"] = None if pd.isna(val) else float(val)
                    except Exception:
                        pass
                called += 1
            elif isinstance(result, (int, float)):
                results[f"FINTA.{name}"] = float(result)
                called += 1
        except Exception as e:
            errors.append(f"{name}: {str(e)[:30]}")

    results["_count"] = called
    results["_errors"] = errors[:20] if errors else None
    return results



# ===== STOCKSTATS HELPER =====
@st.cache_data(ttl=600, show_spinner=False)
def compute_stockstats(tk):
    """40+ indikator dari stockstats."""
    try:
        from stockstats import wrap
    except ImportError as e:
        return {"_error": f"Install: pip install stockstats ({e})"}

    df_p = fetch_prices(tk)
    if df_p is None or df_p.empty:
        return {"_error": "No price data"}

    df = df_p.copy()
    df.columns = [str(c).lower() for c in df.columns]
    if "volume" not in df.columns:
        df["volume"] = 0
    if "amount" not in df.columns:
        df["amount"] = df["close"] * df["volume"]

    try:
        stock = wrap(df)
    except Exception as e:
        return {"_error": f"wrap() failed: {e}"}

    indicator_cols = [
        "close", "high", "low", "open", "volume", "amount",
        "rsi", "rsi_6", "rsi_12", "rsi_24",
        "macd", "macds", "macdh",
        "kdjk", "kdjd", "kdjj", "kdjk_9_3_3", "kdjd_9_3_3", "kdjj_9_3_3",
        "cr", "wr", "wr_6", "wr_10",
        "cci", "cci_14",
        "tr", "atr", "atr_14",
        "mfi", "mfi_14",
        "vwma", "vwma_14",
        "chom", "chom_14",
        "ppo", "ppo_12_26",
        "stoch", "stoch_14",
        "stochrsi", "stochrsi_14",
        "supertrend", "supertrend_ub", "supertrend_lb",
        "boll", "boll_ub", "boll_lb",
        "boll_20_2", "boll_ub_20_2", "boll_lb_20_2",
        "roc", "roc_10", "roc_12",
        "trix", "trix_15", "trix_12",
        "adx", "adx_6", "adx_12", "adx_14",
        "aroon", "aroon_25",
        "aroon_up", "aroon_down",
        "psl", "psl_12",
        "br", "ar", "br_26", "ar_26",
        "pdi", "mdi", "dx", "dx_14",
        "force_index", "force_index_13",
        "pvt", "nvi", "obv",
        "wr_14", "mfi_15",
        "ema_12", "ema_26", "sma_12", "sma_20", "sma_50",
        "wr_6_10", "cci_12",
        "macd_12_26", "macds_12_26", "macdh_12_26",
        "macd_5_35", "macds_5_35",
        "boll_20_2_2", "sma_7", "sma_25",
    ]

    results = {}
    errors = []
    called = 0

    # Deduplicate (order preserved)
    seen = set()
    cols_to_try = []
    for c in indicator_cols:
        if c not in seen and c not in ("close", "high", "low", "open", "volume", "amount"):
            cols_to_try.append(c)
            seen.add(c)

    for col in cols_to_try:
        try:
            series = stock[col]
            if series is not None and len(series) > 0:
                val = series.iloc[-1]
                results[f"SS.{col}"] = None if pd.isna(val) else float(val)
                called += 1
        except Exception as e:
            errors.append(f"{col}: {str(e)[:30]}")

    results["_count"] = called
    results["_errors"] = errors[:20] if errors else None
    return results



# ===== AI-SAHAM (IDX PRO) HELPER =====
SAHAM_BIN = "/home/server/idx-super-app/venv/bin/saham"
AI_SAHAM_PATH = "/home/server/ai-saham"

@st.cache_data(ttl=600, show_spinner=False)
def compute_ai_saham(tk):
    """Wrapper CLI ai-saham: view, indicator snapshot, risk, screen accum."""
    import subprocess, os, shutil, json
    code = tk.replace(".JK", "").upper()
    bin_path = SAHAM_BIN if os.path.exists(SAHAM_BIN) else shutil.which("saham")
    if not bin_path:
        return {"_error": "saham CLI tidak ditemukan. Jalankan: pip install -e /home/server/ai-saham"}

    def run(args, timeout=120):
        try:
            r = subprocess.run(
                [bin_path] + args,
                cwd=AI_SAHAM_PATH if os.path.isdir(AI_SAHAM_PATH) else None,
                capture_output=True, text=True, timeout=timeout
            )
            return r.stdout or "", r.stderr or "", r.returncode
        except subprocess.TimeoutExpired:
            return "", f"timeout {timeout}s", 124
        except Exception as e:
            return "", str(e), 1

    def parse_json(text):
        text = (text or "").strip()
        if not text:
            return None
        try:
            return json.loads(text)
        except Exception:
            pass
        for ch in ("{", "["):
            i = text.find(ch)
            if i != -1:
                try:
                    return json.loads(text[i:])
                except Exception:
                    pass
        return None

    out = {"_errors": []}

    # best-effort fetch
    o, e, rc = run(["fetch", "market", code, "--days", "365"], timeout=120)
    if rc != 0:
        o2, e2, rc2 = run(["fetch", "market", code, "--days", "365", "--provider", "idx"], timeout=120)
        if rc2 != 0:
            out["_errors"].append(f"fetch market: {(e or e2)[:180]}")
    o, e, rc = run(["fetch", "broker", code, "--days", "90"], timeout=120)
    if rc != 0:
        out["_errors"].append(f"fetch broker: {e[:180]}")

    # view (12 panel text)
    view_out, view_err, view_rc = run(["view", code], timeout=150)
    if view_rc == 0 and view_out.strip():
        out["VIEW_TEXT"] = view_out
    else:
        out["_errors"].append(f"view: {(view_err or view_out)[:180]}")

    # indicator snapshot JSON
    ind_out, ind_err, ind_rc = run(["indicator", "snapshot", code, "--format", "json"], timeout=120)
    ind_json = parse_json(ind_out) if ind_rc == 0 else None
    if isinstance(ind_json, dict):
        for k, v in ind_json.items():
            if isinstance(v, (int, float, str, bool)) or v is None:
                out[f"IND.{k}"] = v
            elif isinstance(v, dict):
                for kk, vv in v.items():
                    if isinstance(vv, (int, float, str, bool)) or vv is None:
                        out[f"IND.{k}.{kk}"] = vv
            elif isinstance(v, list):
                out[f"IND.{k}_count"] = len(v)
    elif ind_json is not None:
        out["IND_RAW"] = str(ind_json)[:2000]
    else:
        out["_errors"].append(f"indicator: {(ind_err or ind_out)[:180]}")

    # risk JSON
    risk_out, risk_err, risk_rc = run(["analyze", "risk", code, "--format", "json"], timeout=120)
    risk_json = parse_json(risk_out) if risk_rc == 0 else None
    if isinstance(risk_json, dict):
        for k, v in risk_json.items():
            if isinstance(v, (int, float, str, bool)) or v is None:
                out[f"RISK.{k}"] = v
            elif isinstance(v, dict):
                for kk, vv in v.items():
                    if isinstance(vv, (int, float, str, bool)) or vv is None:
                        out[f"RISK.{k}.{kk}"] = vv
    else:
        out["_errors"].append(f"risk: {(risk_err or risk_out)[:180]}")

    # accum screener (heavy, best effort)
    acc_out, acc_err, acc_rc = run(
        ["screen", "accum", "--universe", "lq45", "--multi", "--format", "json"],
        timeout=240
    )
    acc_json = parse_json(acc_out) if acc_rc == 0 else None
    if acc_json is not None:
        out["ACCUM"] = acc_json
    else:
        out["_errors"].append(f"screen accum: {(acc_err or acc_out)[:120]}")

    return out



# ===== FIN-RATIOS (136+ ratios + scoring models) =====
@st.cache_data(ttl=600, show_spinner=False)
def compute_fin_ratios(tk, info_dict):
    """Compute 136+ financial ratios via fin_ratios, or fallback to manual from yfinance.info."""
    results = {}
    errors = []

    # ===== Attempt 1: fin_ratios library =====
    try:
        from fin_ratios import FinancialRatios
        from fin_ratios.utils import parse_data
        import yfinance as yf

        # Ambil financial statements dari yfinance
        t = yf.Ticker(tk)
        fin = t.financials
        bs = t.balance_sheet
        cf = t.cashflow

        if fin is not None and not fin.empty and bs is not None and not bs.empty:
            # fin_ratios expects financial statements in specific format
            data = {
                "income_statement": fin.to_dict(),
                "balance_sheet": bs.to_dict(),
                "cash_flow": cf.to_dict() if cf is not None else {},
            }
            # Try FinancialRatios
            try:
                ratios = FinancialRatios(data)
                results["lib_version"] = "fin_ratios"
                for method in dir(ratios):
                    if method.startswith("_") or method in ("data", "get_data"):
                        continue
                    try:
                        val = getattr(ratios, method)()
                        if isinstance(val, (int, float)) and not pd.isna(val):
                            results[f"FR.{method}"] = float(val)
                    except Exception:
                        pass
            except Exception as e:
                errors.append(f"FinancialRatios: {str(e)[:60]}")
        else:
            errors.append("yfinance financials empty")
    except ImportError:
        errors.append("fin_ratios tidak terinstal — pakai fallback manual")
    except Exception as e:
        errors.append(f"fin_ratios error: {str(e)[:60]}")

    # ===== Attempt 2: Fallback — manual ratios from yfinance.info =====
    def g(k):
        if not isinstance(info_dict, dict):
            return None
        v = info_dict.get(k)
        if v is None:
            return None
        if isinstance(v, pd.Series):
            if v.empty: return None
            try: v = v.iloc[0]
            except Exception: return None
        if isinstance(v, (list, tuple)):
            if not v: return None
            v = v[0]
        if hasattr(v, "item") and not isinstance(v, (int, float, str, bool)):
            try: v = v.item()
            except (ValueError, TypeError): pass
        try:
            if pd.isna(v): return None
        except (TypeError, ValueError): pass
        try:
            if v in (None, 0, "None", "", 0.0, "nan", "N/A"): return None
        except TypeError: pass
        return v

    # Profitability
    profit = {
        "Gross_Margin_%": g("grossMargins"),
        "Operating_Margin_%": g("operatingMargins"),
        "Profit_Margin_%": g("profitMargins"),
        "EBITDA_Margin_%": g("ebitdaMargins"),
        "ROE_%": g("returnOnEquity"),
        "ROA_%": g("returnOnAssets"),
    }
    for k, v in profit.items():
        if v is not None:
            results[f"FR.{k}"] = float(v * 100) if "margin" in k.lower() or "roe" in k.lower() or "roa" in k.lower() else float(v)

    # Liquidity
    cr = g("currentRatio")
    qr = g("quickRatio")
    if cr: results["FR.Current_Ratio"] = float(cr)
    if qr: results["FR.Quick_Ratio"] = float(qr)

    # Leverage / Solvency
    der = g("debtToEquity")
    if der: results["FR.Debt_to_Equity"] = float(der)
    td = g("totalDebt")
    ta = g("totalAssets")
    if td and ta:
        results["FR.Debt_to_Assets"] = float(td / ta * 100)

    # Valuation
    pe = g("trailingPE")
    fpe = g("forwardPE")
    ppeg = g("pegRatio")
    pbv = g("priceToBook")
    ps = g("priceToSalesTrailing12Months")
    ev_ebitda = g("enterpriseToEbitda")
    ev_rev = g("enterpriseToRevenue")
    if pe: results["FR.PE_Ratio"] = float(pe)
    if fpe: results["FR.Forward_PE"] = float(fpe)
    if ppeg: results["FR.PEG_Ratio"] = float(ppeg)
    if pbv: results["FR.PBV"] = float(pbv)
    if ps: results["FR.PS_Ratio"] = float(ps)
    if ev_ebitda: results["FR.EV_EBITDA"] = float(ev_ebitda)
    if ev_rev: results["FR.EV_Revenue"] = float(ev_rev)

    # Dividend
    dy = g("dividendYield")
    pr = g("payoutRatio")
    if dy: results["FR.Dividend_Yield_%"] = float(dy * 100)
    if pr: results["FR.Payout_Ratio"] = float(pr)

    # Efficiency
    rev = g("totalRevenue")
    if rev and ta:
        results["FR.Asset_Turnover"] = float(rev / ta)
    if rev and g("totalDebt"):
        results["FR.Revenue_to_Debt"] = float(rev / g("totalDebt"))

    # Growth
    rg = g("revenueGrowth")
    eg = g("earningsGrowth")
    if rg: results["FR.Revenue_Growth_%"] = float(rg * 100)
    if eg: results["FR.Earnings_Growth_%"] = float(eg * 100)

    # ===== Scoring models =====
    eps = g("trailingEps")
    bv = g("bookValue")
    fcf = g("freeCashflow")
    ocf = g("operatingCashflow")
    mcap = g("marketCap")
    nc = g("netIncomeToCommon")

    # Graham Number: sqrt(22.5 * EPS * BVPS)
    if eps and bv and eps > 0 and bv > 0:
        gn = (22.5 * eps * bv) ** 0.5
        results["FR.Graham_Number"] = float(gn)
        # last_price passed separately? We don't have it here — use info
        cur_price = g("currentPrice") or g("regularMarketPrice")
        if cur_price and gn > 0:
            results["FR.Graham_MoS_%"] = float((gn - cur_price) / gn * 100)

    # Altman Z-Score (approx, needs BS + IS data)
    try:
        if rev and ta and td is not None:
            working_capital = cr * (ta / 1e9) if cr else 0
            retained_earnings = results.get("FR.ROA_%", 0) * ta / 100 if results.get("FR.ROA_%") else 0
            ebit = rev * (profit.get("Operating_Margin_%") or 0) / 100 if profit.get("Operating_Margin_%") else 0
            x1 = working_capital / ta if ta else 0
            x2 = retained_earnings / ta if ta else 0
            x3 = ebit / ta if ta else 0
            x4 = mcap / td if (mcap and td) else 0
            x5 = rev / ta if ta else 0
            z = 1.2 * x1 + 1.4 * x2 + 3.3 * x3 + 0.6 * x4 + 1.0 * x5
            results["FR.Altman_Z"] = float(z)
            results["FR.Altman_Zone"] = "Safe" if z > 2.99 else ("Grey" if z > 1.81 else "Distress")
    except Exception:
        pass

    # Piotroski F-Score (approximation — 9 criteria)
    try:
        f_score = 0
        if nc and nc > 0: f_score += 1  # positive profit
        if ocf and ocf > 0: f_score += 1  # positive operating CF
        if results.get("FR.ROA_%") and results["FR.ROA_%"] > 0: f_score += 1  # positive ROA
        if ocf and nc and ocf > nc: f_score += 1  # OCF > NI (accruals)
        if der and der < 1: f_score += 1  # low leverage
        if cr and cr > 1.5: f_score += 1  # current ratio healthy
        if rg and rg > 0: f_score += 1  # revenue growth
        if eg and eg > 0: f_score += 1  # earnings growth
        if profit.get("Gross_Margin_%") and profit["Gross_Margin_%"] > 0.3: f_score += 1  # strong margin
        results["FR.Piotroski_F_Score"] = f_score
        results["FR.Piotroski_Interpretation"] = (
            "Strong (8-9)" if f_score >= 8 else
            "Good (6-7)" if f_score >= 6 else
            "Fair (4-5)" if f_score >= 4 else
            "Weak (0-3)"
        )
    except Exception:
        pass

    # FCF Yield
    if fcf and mcap and mcap > 0:
        results["FR.FCF_Yield_%"] = float(fcf / mcap * 100)
    if fcf and rev and rev > 0:
        results["FR.FCF_Margin_%"] = float(fcf / rev * 100)

    # Earnings Yield
    if eps:
        cur_price = g("currentPrice") or g("regularMarketPrice")
        if cur_price:
            results["FR.Earnings_Yield_%"] = float(eps / cur_price * 100)

    # Beneish M-Score (approximate — needs detailed financials)
    try:
        # Simplified — just indicator presence
        results["FR.Beneish_M_Note"] = "Butuh financials detail (tidak tersedia dari yfinance.info)"
    except Exception:
        pass

    results["_errors"] = errors[:15] if errors else None
    results["_count"] = len([k for k in results if not k.startswith("_")])
    return results



# ===== VALUATION EXTENDED (7 metode manual) =====
@st.cache_data(ttl=600, show_spinner=False)
def compute_valuation_extended(tk, info_dict, last_price):
    """7 metode valuasi: DCF, Gordon, Reverse DCF, ROIC/WACC, PEG, EV/EBITDA target, EPV."""
    results = {}
    errors = []

    def g(k):
        if not isinstance(info_dict, dict):
            return None
        v = info_dict.get(k)
        if v is None:
            return None
        if isinstance(v, pd.Series):
            if v.empty: return None
            try: v = v.iloc[0]
            except Exception: return None
        if isinstance(v, (list, tuple)):
            if not v: return None
            v = v[0]
        if hasattr(v, "item") and not isinstance(v, (int, float, str, bool)):
            try: v = v.item()
            except (ValueError, TypeError): pass
        try:
            if pd.isna(v): return None
        except (TypeError, ValueError): pass
        try:
            if v in (None, 0, "None", "", 0.0, "nan", "N/A"): return None
        except TypeError: pass
        return v

    eps = g("trailingEps")
    bv = g("bookValue")
    fcf = g("freeCashflow")
    ocf = g("operatingCashflow")
    mcap = g("marketCap")
    rev = g("totalRevenue")
    ebitda = g("ebitda")
    net_income = g("netIncomeToCommon")
    total_debt = g("totalDebt")
    total_cash = g("totalCash")
    shares = g("sharesOutstanding")
    div_rate = g("dividendRate")
    payout = g("payoutRatio")
    growth_rev = g("revenueGrowth")
    growth_eps = g("earningsGrowth")
    beta = g("beta")
    roe = g("returnOnEquity")
    profit_margin = g("profitMargins")
    operating_margin = g("operatingMargins")
    current_price = last_price or g("currentPrice") or g("regularMarketPrice")

    results["Current_Price"] = float(current_price) if current_price else None

    # ===== 1. DCF Fair Value (5-year projection + terminal) =====
    try:
        if fcf and fcf > 0 and shares and shares > 0:
            g_rate = (growth_eps or growth_rev or 0.08)
            g_rate = max(-0.10, min(0.30, g_rate))
            discount = 0.10
            terminal_g = 0.025

            dcf_value = 0
            for year in range(1, 6):
                proj_fcf = fcf * ((1 + g_rate) ** year)
                dcf_value += proj_fcf / ((1 + discount) ** year)

            terminal = (fcf * ((1 + g_rate) ** 5) * (1 + terminal_g)) / (discount - terminal_g)
            dcf_value += terminal / ((1 + discount) ** 5)

            fair_per_share = dcf_value / shares
            results["1_DCF_Fair_Value"] = float(fair_per_share)
            if current_price and fair_per_share > 0:
                mos = (fair_per_share - current_price) / fair_per_share * 100
                results["1_DCF_MoS_%"] = float(mos)
                results["1_DCF_Status"] = "Undervalued ✅" if mos > 15 else ("Fair" if mos > -15 else "Overvalued ❌")
            results["1_DCF_Growth_used_%"] = float(g_rate * 100)
            results["1_DCF_Discount_%"] = float(discount * 100)
            results["1_DCF_Terminal_g_%"] = float(terminal_g * 100)
    except Exception as e:
        errors.append(f"DCF: {str(e)[:50]}")

    # ===== 2. Gordon Growth Model =====
    try:
        if div_rate and div_rate > 0:
            # r = risk-free (6.5% IDX) + beta × ERP (5.5%)
            rf = 0.065
            erp = 0.055
            cost_equity = rf + (beta or 1.0) * erp
            terminal_g = min(g_rate * 0.5, 0.06) if div_rate else 0.03  # cap at 6%
            if cost_equity > terminal_g and div_rate > 0:
                gordon_price = div_rate * (1 + terminal_g) / (cost_equity - terminal_g)
                results["2_Gordon_Fair_Value"] = float(gordon_price)
                results["2_Gordon_Cost_Equity_%"] = float(cost_equity * 100)
                results["2_Gordon_Terminal_g_%"] = float(terminal_g * 100)
                if current_price and gordon_price > 0:
                    mos_g = (gordon_price - current_price) / gordon_price * 100
                    results["2_Gordon_MoS_%"] = float(mos_g)
                    results["2_Gordon_Status"] = "Undervalued ✅" if mos_g > 15 else ("Fair" if mos_g > -15 else "Overvalued ❌")
            else:
                results["2_Gordon_Note"] = "Cost of equity ≤ terminal growth — model tidak valid"
    except Exception as e:
        errors.append(f"Gordon: {str(e)[:50]}")

    # ===== 3. Reverse DCF (cari growth implied dari harga saat ini) =====
    try:
        if fcf and fcf > 0 and shares and shares > 0 and current_price:
            # Cari g yang bikin DCF = current_price
            # Binary search
            target_price = current_price
            lo, hi = -0.50, 1.50
            discount = 0.10
            terminal_g = 0.025
            best_g = None

            for _ in range(30):
                mid = (lo + hi) / 2
                pv = 0
                for year in range(1, 6):
                    proj = fcf * ((1 + mid) ** year)
                    pv += proj / ((1 + discount) ** year)
                term = (fcf * ((1 + mid) ** 5) * (1 + terminal_g)) / (discount - terminal_g)
                pv += term / ((1 + discount) ** 5)
                fair = pv / shares

                if fair > target_price:
                    hi = mid
                else:
                    lo = mid
                best_g = mid

            if best_g is not None:
                results["3_Reverse_DCF_Implied_Growth_%"] = float(best_g * 100)
                results["3_Reverse_DCF_Actual_Growth_%"] = float(g_rate * 100) if g_rate else None
                if g_rate:
                    implied_vs_actual = (best_g - g_rate) * 100
                    results["3_Reverse_DCF_Gap_%"] = float(implied_vs_actual)
                    if best_g > g_rate + 0.05:
                        results["3_Reverse_DCF_Status"] = "🔴 Market pricing in MORE growth than actual — overvalued"
                    elif best_g < g_rate - 0.05:
                        results["3_Reverse_DCF_Status"] = "🟢 Market pricing in LESS growth than actual — undervalued"
                    else:
                        results["3_Reverse_DCF_Status"] = "🟡 Market growth expectation in line with actual"
    except Exception as e:
        errors.append(f"Reverse DCF: {str(e)[:50]}")

    # ===== 4. ROIC vs WACC =====
    try:
        # ROIC = NOPAT / Invested Capital
        # NOPAT = EBIT × (1 - tax rate)
        # Invested Capital = Total Debt + Total Equity
        if rev and operating_margin and total_debt is not None:
            ebit = rev * operating_margin
            tax_rate = 0.22  # Indonesia corporate tax
            nopat = ebit * (1 - tax_rate)

            # Total equity ≈ mcap / PBV, atau dari BV × shares
            total_equity = shares * bv if (shares and bv) else (mcap or 0)
            invested_capital = (total_debt or 0) + total_equity

            if invested_capital > 0:
                roic = nopat / invested_capital
                results["4_ROIC_%"] = float(roic * 100)

                # WACC approximation
                cost_equity = 0.065 + (beta or 1.0) * 0.055
                cost_debt = 0.08  # approx IDX corporate bond rate
                weight_equity = total_equity / invested_capital if invested_capital > 0 else 0.7
                weight_debt = 1 - weight_equity
                wacc = weight_equity * cost_equity + weight_debt * cost_debt * (1 - tax_rate)
                results["4_WACC_%"] = float(wacc * 100)

                spread = (roic - wacc) * 100
                results["4_ROIC_vs_WACC_spread_%"] = float(spread)
                if spread > 5:
                    results["4_ROIC_Status"] = "🟢 Value creating — ROIC jauh di atas WACC"
                elif spread > 0:
                    results["4_ROIC_Status"] = "🟡 Value neutral — ROIC sedikit di atas WACC"
                else:
                    results["4_ROIC_Status"] = "🔴 Value destroying — ROIC di bawah WACC"
    except Exception as e:
        errors.append(f"ROIC: {str(e)[:50]}")

    # ===== 5. PEG-based Fair Value =====
    try:
        pe = g("trailingPE")
        if pe and growth_eps and growth_eps > 0:
            peg = pe / (growth_eps * 100)
            results["5_PEG_Ratio"] = float(peg)

            # Fair PE dengan PEG = 1 (undervalued threshold)
            fair_pe = growth_eps * 100  # PEG = 1 → PE = growth rate
            if eps:
                fair_peg_price = fair_pe * eps
                results["5_PEG_Fair_Value"] = float(fair_peg_price)
                if current_price and fair_peg_price > 0:
                    mos_peg = (fair_peg_price - current_price) / fair_peg_price * 100
                    results["5_PEG_MoS_%"] = float(mos_peg)
                    if peg < 1:
                        results["5_PEG_Status"] = "🟢 PEG < 1 — Undervalued"
                    elif peg < 1.5:
                        results["5_PEG_Status"] = "🟡 PEG 1-1.5 — Fair"
                    elif peg < 2:
                        results["5_PEG_Status"] = "🟠 PEG 1.5-2 — Slightly overvalued"
                    else:
                        results["5_PEG_Status"] = "🔴 PEG > 2 — Overvalued"
    except Exception as e:
        errors.append(f"PEG: {str(e)[:50]}")

    # ===== 6. EV/EBITDA-based Target =====
    try:
        if ebitda and ebitda > 0 and shares and shares > 0:
            # Sector median EV/EBITDA approx (IDX ~8x)
            sector_median_ev_ebitda = 8.0
            target_ev = ebitda * sector_median_ev_ebitda
            target_equity = target_ev - (total_debt or 0) + (total_cash or 0)
            if target_equity > 0:
                ev_target_price = target_equity / shares
                results["6_EV_EBITDA_Target_Price"] = float(ev_target_price)
                results["6_EV_EBITDA_Multiple_used"] = float(sector_median_ev_ebitda)
                if current_price and ev_target_price > 0:
                    mos_ev = (ev_target_price - current_price) / ev_target_price * 100
                    results["6_EV_EBITDA_MoS_%"] = float(mos_ev)
                    results["6_EV_EBITDA_Status"] = "Undervalued ✅" if mos_ev > 15 else ("Fair" if mos_ev > -15 else "Overvalued ❌")
    except Exception as e:
        errors.append(f"EV/EBITDA: {str(e)[:50]}")

    # ===== 7. Earnings Power Value (EPV) =====
    try:
        # EPV = (Normalized earnings × (1 + growth)) / cost of capital
        # Simplified: use current net income as normalized
        if net_income and net_income > 0 and shares and shares > 0:
            cost_capital = 0.10  # 10% required return
            normalized_earnings = net_income  # assume current as normalized
            epv_equity = normalized_earnings / cost_capital
            epv_per_share = epv_equity / shares
            results["7_EPV_Fair_Value"] = float(epv_per_share)
            if current_price and epv_per_share > 0:
                mos_epv = (epv_per_share - current_price) / epv_per_share * 100
                results["7_EPV_MoS_%"] = float(mos_epv)
                results["7_EPV_Status"] = "Undervalued ✅" if mos_epv > 15 else ("Fair" if mos_epv > -15 else "Overvalued ❌")
    except Exception as e:
        errors.append(f"EPV: {str(e)[:50]}")

    # ===== 8. Summary: 7-method average fair value =====
    fair_values = [
        results.get("1_DCF_Fair_Value"),
        results.get("2_Gordon_Fair_Value"),
        results.get("5_PEG_Fair_Value"),
        results.get("6_EV_EBITDA_Target_Price"),
        results.get("7_EPV_Fair_Value"),
    ]
    fair_values = [v for v in fair_values if v is not None and v > 0]
    if fair_values and current_price:
        avg_fair = sum(fair_values) / len(fair_values)
        min_fair = min(fair_values)
        max_fair = max(fair_values)
        mos_avg = (avg_fair - current_price) / avg_fair * 100
        results["SUMMARY_Avg_Fair_Value"] = float(avg_fair)
        results["SUMMARY_Min_Fair_Value"] = float(min_fair)
        results["SUMMARY_Max_Fair_Value"] = float(max_fair)
        results["SUMMARY_MoS_%"] = float(mos_avg)
        results["SUMMARY_Num_Methods"] = len(fair_values)
        if mos_avg > 20:
            results["SUMMARY_Verdict"] = "🟢 SIGNIFIKAN UNDERVALUED (>20% MoS)"
        elif mos_avg > 10:
            results["SUMMARY_Verdict"] = "🟢 Undervalued (10-20% MoS)"
        elif mos_avg > -10:
            results["SUMMARY_Verdict"] = "🟡 Fairly Valued (±10%)"
        elif mos_avg > -20:
            results["SUMMARY_Verdict"] = "🟠 Overvalued (10-20% premium)"
        else:
            results["SUMMARY_Verdict"] = "🔴 SIGNIFIKAN OVERVALUED (>20% premium)"

    results["_errors"] = errors[:15] if errors else None
    results["_count"] = len([k for k in results if not k.startswith("_")])
    return results


# ===== 6 NEW INDICATOR HELPERS =====
@st.cache_data(ttl=600, show_spinner=False)
def compute_chart_patterns(tk):
    from scipy.signal import find_peaks
    df = fetch_prices(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": "Data kurang (<30 bar)"}
    high = df["High"].astype(float).values
    low = df["Low"].astype(float).values
    close = df["Close"].astype(float).values
    prominence = high.std() * 0.5 if high.std() > 0 else 0
    try:
        peak_idx, _ = find_peaks(high, distance=5, prominence=prominence)
        trough_idx, _ = find_peaks(-low, distance=5, prominence=prominence)
    except Exception as e:
        return {"_error": f"find_peaks: {e}"}
    patterns = {}; detected = []
    if len(peak_idx) >= 3:
        p1,p2,p3 = peak_idx[-3],peak_idx[-2],peak_idx[-1]
        h1,h2,h3 = high[p1],high[p2],high[p3]
        if h2>h1 and h2>h3 and h2>0 and abs(h1-h3)/h2<0.1:
            patterns["Head_Shoulders_Bearish"]=True; detected.append("Head & Shoulders (Bearish)")
    if len(trough_idx) >= 3:
        t1,t2,t3 = trough_idx[-3],trough_idx[-2],trough_idx[-1]
        l1,l2,l3 = low[t1],low[t2],low[t3]
        if l2<l1 and l2<l3 and l2>0 and abs(l1-l3)/abs(l2)<0.1:
            patterns["Inverse_HS_Bullish"]=True; detected.append("Inverse Head & Shoulders (Bullish)")
    if len(peak_idx) >= 2:
        p1,p2 = peak_idx[-2],peak_idx[-1]; h1,h2 = high[p1],high[p2]; gap=p2-p1
        if h1>0 and abs(h1-h2)/h1<0.03 and 5<gap<60:
            patterns["Double_Top_Bearish"]=True; detected.append("Double Top (Bearish)")
    if len(trough_idx) >= 2:
        t1,t2 = trough_idx[-2],trough_idx[-1]; l1,l2 = low[t1],low[t2]; gap=t2-t1
        if l1>0 and abs(l1-l2)/l1<0.03 and 5<gap<60:
            patterns["Double_Bottom_Bullish"]=True; detected.append("Double Bottom (Bullish)")
    if len(peak_idx)>=3 and len(trough_idx)>=3:
        ph=[high[i] for i in peak_idx[-3:]]; pl=[low[i] for i in trough_idx[-3:]]
        try:
            sh=float(np.polyfit(range(3),ph,1)[0]); sl=float(np.polyfit(range(3),pl,1)[0])
            if sh<0 and sl>0: patterns["Triangle_Symmetric"]=True; detected.append("Triangle (Symmetric)")
            elif abs(sh)<ph[0]*0.001 and sl>0: patterns["Triangle_Ascending"]=True; detected.append("Ascending Triangle (Bullish)")
            elif sh<0 and abs(sl)<pl[0]*0.001: patterns["Triangle_Descending"]=True; detected.append("Descending Triangle (Bearish)")
            elif sh>0 and sl>0 and sh<sl: patterns["Rising_Wedge"]=True; detected.append("Rising Wedge (Bearish reversal)")
            elif sh<0 and sl<0 and sh>sl: patterns["Falling_Wedge"]=True; detected.append("Falling Wedge (Bullish reversal)")
        except Exception: pass
    if len(close)>=40:
        recent=close[-20:]; prior=close[-40:-20]
        if len(prior)>=10 and prior[0]>0:
            pt=(prior[-1]-prior[0])/prior[0]*100
            rr=(recent.max()-recent.min())/recent.mean()*100 if recent.mean()>0 else 0
            if abs(pt)>10 and rr<5:
                if pt>10: patterns["Bull_Flag"]=True; detected.append("Bull Flag")
                elif pt<-10: patterns["Bear_Flag"]=True; detected.append("Bear Flag")
    if len(close)>=60:
        cl=close[-60:-10].min(); cr=close[-60:-10].max()
        if cl>0:
            cup_rng=(cr-cl)/cl*100
            if cup_rng>15:
                h_rng=(close[-10:].max()-close[-10:].min())/close[-10].mean()*100 if close[-10].mean()>0 else 0
                if h_rng<5 and close[-1]>cr*0.9:
                    patterns["Cup_Handle"]=True; detected.append("Cup & Handle (Bullish)")
    patterns["Last_Close"]=float(close[-1])
    patterns["Num_Peaks"]=int(len(peak_idx))
    patterns["Num_Troughs"]=int(len(trough_idx))
    patterns["Detected_Patterns"]=", ".join(detected) if detected else "None"
    patterns["Detected_Count"]=len(detected)
    return patterns

@st.cache_data(ttl=600, show_spinner=False)
def compute_volume_profile(tk):
    df = fetch_prices(tk)
    if df is None or df.empty or len(df)<20: return {"_error":"Data kurang (<20 bar)"}
    df = df.tail(250).copy()
    low=df["Low"].astype(float).values; high=df["High"].astype(float).values
    close=df["Close"].astype(float).values; vol=df["Volume"].astype(float).values
    pmin,pmax = float(low.min()), float(high.max())
    if pmax<=pmin: return {"_error":"Price range invalid"}
    nb=50; bins=np.linspace(pmin,pmax,nb+1); prof=np.zeros(nb)
    for i in range(len(df)):
        cl,ch,cv = low[i],high[i],vol[i]
        if ch<=cl or cv<=0: continue
        cr = ch-cl
        for b in range(nb):
            bl,bh = bins[b],bins[b+1]
            if ch<bl or cl>bh: continue
            ov = min(ch,bh)-max(cl,bl)
            if ov>0: prof[b]+=cv*(ov/cr)
    tot = prof.sum()
    if tot<=0: return {"_error":"Volume zero"}
    poc_i = int(np.argmax(prof))
    poc_p = (bins[poc_i]+bins[poc_i+1])/2
    tgt = tot*0.70; ui=di=poc_i; cv=prof[poc_i]
    while cv<tgt and (ui<nb-1 or di>0):
        if ui<nb-1 and (di==0 or prof[ui+1]>=prof[di-1]):
            ui+=1; cv+=prof[ui]
        elif di>0: di-=1; cv+=prof[di]
        else: break
    vah=(bins[ui]+bins[ui+1])/2; val=(bins[di]+bins[di+1])/2
    hvn=[i for i in range(1,nb-1) if prof[i]>prof[i-1] and prof[i]>prof[i+1] and prof[i]>tot/nb*2]
    hvn_p=[(bins[i]+bins[i+1])/2 for i in hvn[:5]]
    cp=float(close[-1])
    vp_pos=(cp-val)/(vah-val)*100 if vah>val else 50
    return {"POC_Price":float(poc_p),"VAH_Price":float(vah),"VAL_Price":float(val),
            "Current_Price":cp,"VP_Position_%":float(vp_pos),"POC_Volume":float(prof[poc_i]),
            "Total_Volume":float(tot),
            "VP_Status":"Above VAH (breakout)" if cp>vah else "Below VAL (breakdown)" if cp<val else "Inside Value Area",
            "HVN_Count":len(hvn),"HVN_Prices":", ".join([f"{x:,.0f}" for x in hvn_p])}

@st.cache_data(ttl=600, show_spinner=False)
def compute_relative_strength(tk):
    import yfinance as yf_rs
    df = fetch_prices(tk)
    if df is None or df.empty: return {"_error":"No data"}
    try:
        ihsg = yf_rs.Ticker("^JKSE").history(period="1y", auto_adjust=False)
        if ihsg.empty: return {"_error":"IHSG unavailable"}
    except Exception as e: return {"_error":f"IHSG: {e}"}
    r={}
    for lbl,d in {"1W":5,"1M":21,"3M":63,"6M":126,"1Y":252}.items():
        if len(df)<d+1 or len(ihsg)<d+1: continue
        sr=(df["Close"].iloc[-1]-df["Close"].iloc[-d-1])/df["Close"].iloc[-d-1]*100
        ir=(ihsg["Close"].iloc[-1]-ihsg["Close"].iloc[-d-1])/ihsg["Close"].iloc[-d-1]*100
        a=sr-ir
        r[f"RS_{lbl}_Stock_%"]=float(sr); r[f"RS_{lbl}_IHSG_%"]=float(ir)
        r[f"RS_{lbl}_Alpha_%"]=float(a)
        r[f"RS_{lbl}_Outperform"]="✅ Beat IHSG" if a>0 else "❌ Underperform"
    if "RS_1Y_Alpha_%" in r:
        a=r["RS_1Y_Alpha_%"]
        r["RS_Rating_Proxy"]=f"⭐⭐⭐ STRONG (alpha {a:+.1f}%)" if a>20 else f"⭐⭐ OUTPERFORM (alpha {a:+.1f}%)" if a>0 else f"⭐ SLIGHT UNDERPERFORM (alpha {a:+.1f}%)" if a>-10 else f"❌ STRONG UNDERPERFORM (alpha {a:+.1f}%)"
    return r

@st.cache_data(ttl=1800, show_spinner=False)
def compute_market_breadth():
    try:
        conn = sqlite3.connect(DB)
        df = pd.read_sql("""SELECT ticker, date, close FROM uploaded_prices WHERE date >= (SELECT MAX(date) FROM uploaded_prices) - 60 ORDER BY ticker, date""", conn)
        conn.close()
    except Exception as e: return {"_error":f"DB: {e}"}
    if df.empty or len(df)<100: return {"_error":"DB kurang data"}
    df["date"]=pd.to_datetime(df["date"])
    a20=a50=adv=dec=tot=0
    for tk_i,grp in df.groupby("ticker"):
        if len(grp)<50: continue
        tot+=1; c=grp["close"].values
        if c[-1]>c[-20:].mean(): a20+=1
        if c[-1]>c[-50:].mean(): a50+=1
        if len(c)>=2:
            if c[-1]>c[-2]: adv+=1
            elif c[-1]<c[-2]: dec+=1
    if tot==0: return {"_error":"No valid tickers"}
    p20=a20/tot*100; p50=a50/tot*100
    return {"Total_Tickers":tot,"Advancers":adv,"Decliners":dec,
            "Advance_Decline_Ratio":round(adv/dec,2) if dec>0 else None,
            "Breadth_%_Above_MA20":round(p20,1),"Breadth_%_Above_MA50":round(p50,1),
            "Breadth_Interpretation":"🟢 STRONG BULLISH" if p20>70 else "🟢 BULLISH" if p20>50 else "🟡 NEUTRAL" if p20>30 else "🔴 BEARISH"}

@st.cache_data(ttl=600, show_spinner=False)
def compute_insider_ownership(tk):
    import yfinance as yf_io
    try: t = yf_io.Ticker(tk)
    except Exception as e: return {"_error":f"Ticker: {e}"}
    r={}
    try:
        ins = t.insider_transactions
        if ins is not None and not ins.empty:
            r["Insider_Transactions_Count"]=len(ins)
            for i,row in ins.head(5).iterrows():
                try:
                    r[f"Insider_{i}_Name"]=str(getattr(row,"Insider","?"))[:50]
                    r[f"Insider_{i}_Position"]=str(getattr(row,"Position","?"))[:30]
                    r[f"Insider_{i}_Type"]=str(getattr(row,"Transaction","?"))[:20]
                    r[f"Insider_{i}_Shares"]=getattr(row,"Shares",None)
                    r[f"Insider_{i}_Value"]=getattr(row,"Value",None)
                except Exception: pass
    except Exception: pass
    try:
        h=t.institutional_holders
        if h is not None and not h.empty: r["Institutional_Holders_Count"]=len(h)
    except Exception: pass
    try:
        mh=t.major_holders
        if mh is not None and not mh.empty:
            for i,row in mh.iterrows():
                try:
                    desc=str(row.iloc[1]) if len(row)>1 else f"Row_{i}"
                    r[f"Major_{desc[:30]}"]=str(row.iloc[0])
                except Exception: pass
    except Exception: pass
    if not r: return {"_error":"Tidak ada data insider/ownership (mungkin ticker IDX tidak tersedia)"}
    return r

@st.cache_data(ttl=600, show_spinner=False)
def compute_calendar_actions(tk):
    import yfinance as yf_ca
    try: t = yf_ca.Ticker(tk)
    except Exception as e: return {"_error":f"Ticker: {e}"}
    r={}
    try:
        cal=t.calendar
        if cal is not None and isinstance(cal,dict):
            for k,v in cal.items():
                r[f"Calendar_{k}"]=str(v)[:100] if v is not None else None
    except Exception: pass
    try:
        d=t.dividends
        if d is not None and not d.empty:
            r["Dividends_Count"]=len(d); r["Dividends_Last_Date"]=str(d.index[-1].date()); r["Dividends_Last_Value"]=float(d.iloc[-1])
            for i in range(min(5,len(d))):
                idx=-1-i
                r[f"Dividends_{i}_Date"]=str(d.index[idx].date()); r[f"Dividends_{i}_Value"]=float(d.iloc[idx])
    except Exception: pass
    try:
        s=t.splits
        if s is not None and not s.empty:
            r["Splits_Count"]=len(s); r["Splits_Last_Date"]=str(s.index[-1].date()); r["Splits_Last_Ratio"]=float(s.iloc[-1])
    except Exception: pass
    if not r: return {"_error":"Tidak ada data calendar/dividends"}
    return r

# ===== 6 NEW HELPERS (Analyst, Statements, Seasonality, Correlation, Fib, S/R) =====
@st.cache_data(ttl=600, show_spinner=False)
def compute_analyst_estimates(tk):
    import yfinance as yf
    t = yf.Ticker(tk)
    results = {}; errors = []
    for attr in ["analyst_price_targets", "analyst_price_target"]:
        try:
            pt = getattr(t, attr, None)
            if pt is not None and (not isinstance(pt, dict) or pt):
                if isinstance(pt, dict):
                    for k, v in pt.items():
                        if v is not None and not (isinstance(v, (int, float)) and pd.isna(v)):
                            results[f"PriceTarget_{k}"] = v
                break
        except Exception:
            pass
    try:
        info = t.info or {}
        for k in ["targetMeanPrice","targetMedianPrice","targetHighPrice","targetLowPrice",
                  "numberOfAnalystOpinions","recommendationMean","recommendationKey"]:
            v = info.get(k)
            if v is not None and not (isinstance(v, (int, float)) and pd.isna(v)):
                results[f"Analyst_{k}"] = v
    except Exception as e:
        errors.append(f"info: {str(e)[:40]}")
    try:
        rec = t.recommendations
        if rec is not None and not rec.empty:
            latest = rec.iloc[0]
            for col in rec.columns:
                if col in ("period","index"): continue
                try:
                    val = latest[col]
                    if val is not None and not (isinstance(val, (int, float)) and pd.isna(val)):
                        results[f"Rec_{col}"] = val
                except Exception:
                    pass
    except Exception as e:
        errors.append(f"recommendations: {str(e)[:40]}")
    try:
        ee = t.earnings_estimate
        if ee is not None and not ee.empty:
            for idx, row in ee.head(4).iterrows():
                for col in ee.columns:
                    try:
                        val = row[col]
                        if val is not None and not (isinstance(val, (int, float)) and pd.isna(val)):
                            results[f"EE_{idx}_{col}"] = val
                    except Exception:
                        pass
    except Exception as e:
        errors.append(f"earnings_estimate: {str(e)[:40]}")
    results["_errors"] = errors if errors else None
    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_financial_statements(tk):
    import yfinance as yf
    t = yf.Ticker(tk)
    results = {}; errors = []
    def get_stmt(attrs):
        for a in attrs:
            try:
                v = getattr(t, a, None)
                if v is not None and not v.empty:
                    return v
            except Exception:
                pass
        return None
    income = get_stmt(["income_stmt", "financials"])
    if income is not None: results["INCOME"] = income
    else: errors.append("income_stmt empty")
    balance = get_stmt(["balance_sheet"])
    if balance is not None: results["BALANCE"] = balance
    else: errors.append("balance_sheet empty")
    cashflow = get_stmt(["cashflow"])
    if cashflow is not None: results["CASHFLOW"] = cashflow
    else: errors.append("cashflow empty")
    results["_errors"] = errors if errors else None
    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_seasonality(tk):
    import yfinance as yf
    try:
        df5 = yf.Ticker(tk).history(period="5y", auto_adjust=False)
    except Exception:
        df5 = pd.DataFrame()
    if df5.empty or len(df5) < 250:
        return {"_error": "Need 1+ year data"}
    returns = df5["Close"].pct_change().dropna()
    month_names = {1:'Jan',2:'Feb',3:'Mar',4:'Apr',5:'May',6:'Jun',
                   7:'Jul',8:'Aug',9:'Sep',10:'Oct',11:'Nov',12:'Dec'}
    results = {}
    monthly_agg = {}
    for m in range(1, 13):
        rets = returns[returns.index.month == m]
        if len(rets) < 2: continue
        avg = float(rets.mean() * 100)
        wr = float((rets > 0).mean() * 100)
        monthly_agg[m] = avg
        results[f"Month_{month_names[m]}_Avg_%"] = avg
        results[f"Month_{month_names[m]}_Win_Rate_%"] = wr
        results[f"Month_{month_names[m]}_Years"] = int(len(rets))
    if monthly_agg:
        best = max(monthly_agg, key=monthly_agg.get)
        worst = min(monthly_agg, key=monthly_agg.get)
        results["Best_Month"] = month_names[best]
        results["Best_Month_Avg_%"] = monthly_agg[best]
        results["Worst_Month"] = month_names[worst]
        results["Worst_Month_Avg_%"] = monthly_agg[worst]
    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_correlation_matrix(tk):
    import yfinance as yf
    benchmarks = {"IHSG": "^JKSE", "Gold": "GC=F", "Oil_WTI": "CL=F", "USDIDR": "USDIDR=X"}
    df_list = {}
    df_t = fetch_prices(tk)
    if df_t is None or df_t.empty:
        return {"_error": "No ticker data"}
    df_list["Ticker"] = df_t["Close"]
    for name, sym in benchmarks.items():
        try:
            b = yf.Ticker(sym).history(period="6mo", auto_adjust=False)
            if not b.empty:
                df_list[name] = b["Close"]
        except Exception:
            pass
    if len(df_list) < 2:
        return {"_error": "No benchmark data"}
    merged = pd.DataFrame(df_list).dropna()
    if len(merged) < 30:
        return {"_error": "Insufficient common dates"}
    corr = merged.pct_change().dropna().corr()
    results = {}
    for other in corr.columns:
        if other == "Ticker": continue
        results[f"Corr_vs_{other}"] = float(corr.loc["Ticker", other])
    results["Num_Days"] = int(len(merged))
    results["Correlation_Matrix_Text"] = corr.round(3).to_string()
    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_fibonacci(tk):
    df = fetch_prices(tk)
    if df is None or df.empty or len(df) < 50:
        return {"_error": "Need 50+ bars"}
    lookback = min(120, len(df))
    recent = df.tail(lookback)
    swing_high = float(recent["High"].max())
    swing_low = float(recent["Low"].min())
    swing_high_dt = recent["High"].idxmax()
    swing_low_dt = recent["Low"].idxmin()
    is_uptrend = swing_high_dt > swing_low_dt
    diff = swing_high - swing_low
    if diff <= 0:
        return {"_error": "Invalid range"}
    current = float(df["Close"].iloc[-1])
    results = {
        "Swing_High": swing_high, "Swing_Low": swing_low,
        "Swing_High_Date": str(swing_high_dt.date()),
        "Swing_Low_Date": str(swing_low_dt.date()),
        "Direction": "Uptrend (retracement DOWN)" if is_uptrend else "Downtrend (retracement UP)",
        "Current_Price": current,
        "Range": diff,
    }
    for level in [0.236, 0.382, 0.5, 0.618, 0.786, 1.0, 1.272, 1.618]:
        if is_uptrend:
            fib_p = swing_high - level * diff
        else:
            fib_p = swing_low + level * diff
        pct = (fib_p - current) / current * 100
        results[f"Fib_{int(level*1000)/10}%"] = float(fib_p)
        results[f"Fib_{int(level*1000)/10}%_dist_%"] = float(pct)
    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_sr_clusters(tk):
    from scipy.signal import find_peaks
    df = fetch_prices(tk)
    if df is None or df.empty or len(df) < 100:
        return {"_error": "Need 100+ bars"}
    df = df.tail(250)
    high = df["High"].astype(float).values
    low = df["Low"].astype(float).values
    current = float(df["Close"].iloc[-1])
    tol = current * 0.015
    prom = current * 0.02
    try:
        peaks, _ = find_peaks(high, distance=10, prominence=prom)
        troughs, _ = find_peaks(-low, distance=10, prominence=prom)
    except Exception as e:
        return {"_error": f"find_peaks: {e}"}
    levels = list(high[peaks]) + list(low[troughs])
    if not levels:
        return {"_error": "No swing levels found"}
    levels.sort()
    clusters = []; cur = [levels[0]]
    for lv in levels[1:]:
        if lv - cur[-1] <= tol:
            cur.append(lv)
        else:
            clusters.append(cur); cur = [lv]
    clusters.append(cur)
    strong = [(sum(c)/len(c), len(c)) for c in clusters if len(c) >= 2]
    strong.sort(key=lambda x: -x[1])
    supports = sorted([(p, n) for p, n in strong if p < current], reverse=True)
    resistances = sorted([(p, n) for p, n in strong if p > current])
    results = {
        "Current_Price": current,
        "Num_Support_Levels": len(supports),
        "Num_Resistance_Levels": len(resistances),
    }
    for i, (p, n) in enumerate(supports[:5]):
        dist = (current - p) / current * 100
        results[f"Support_{i+1}"] = f"{p:,.0f} ({dist:.1f}% below, {n} touches)"
    for i, (p, n) in enumerate(resistances[:5]):
        dist = (p - current) / current * 100
        results[f"Resistance_{i+1}"] = f"{p:,.0f} ({dist:.1f}% above, {n} touches)"
    return results


# ===== 6 NEW ANALYSIS HELPERS =====
@st.cache_data(ttl=600, show_spinner=False)
def compute_multi_timeframe(tk):
    df = fetch_prices(tk)
    if df is None or df.empty or len(df) < 60:
        return {"_error": "Need 60+ daily bars"}
    results = {}
    for label, period in [("Daily", None), ("Weekly", "W"), ("Monthly", "M")]:
        try:
            if period:
                d = df.resample(period).agg({"Open":"first","High":"max","Low":"min","Close":"last","Volume":"sum"}).dropna()
            else:
                d = df
            if len(d) < 14: continue
            c = d["Close"].astype(float)
            h = d["High"].astype(float); l = d["Low"].astype(float)
            try:
                import pandas_ta_classic as ta
                rsi = float(ta.rsi(c, length=14).iloc[-1])
                macd_h = float(ta.macd(c, 12, 26, 9).iloc[-1, 2])
                sma20 = float(ta.sma(c, 20).iloc[-1]) if len(c) >= 20 else None
                sma50 = float(ta.sma(c, 50).iloc[-1]) if len(c) >= 50 else None
                adx = float(ta.adx(h, l, c, length=14).iloc[-1, 0]) if len(c) >= 20 else None
                results[f"{label}_RSI_14"] = rsi
                results[f"{label}_MACD_hist"] = macd_h
                results[f"{label}_SMA20"] = sma20
                results[f"{label}_SMA50"] = sma50
                results[f"{label}_ADX"] = adx
                results[f"{label}_Close"] = float(c.iloc[-1])
                results[f"{label}_Bars"] = len(d)
                trend = "Bullish" if sma20 and sma50 and c.iloc[-1] > sma20 > sma50 else                         "Bearish" if sma20 and sma50 and c.iloc[-1] < sma20 < sma50 else "Neutral"
                results[f"{label}_Trend"] = trend
                results[f"{label}_RSI_Signal"] = "Overbought" if rsi > 70 else ("Oversold" if rsi < 30 else "Neutral")
                results[f"{label}_MACD_Signal"] = "Bullish" if macd_h > 0 else "Bearish"
            except Exception as e:
                results[f"{label}_Error"] = str(e)[:40]
        except Exception:
            continue
    if not results: return {"_error": "Multi-TF calculation failed"}
    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_peer_comparison(tk):
    import yfinance as yf
    try:
        info = yf.Ticker(tk).info or {}
    except Exception:
        info = {}
    sector = info.get("sector", "")
    industry = info.get("industry", "")
    # Peer mapping IDX (heuristik)
    PEERS = {
        "Financial Services": ["BBCA.JK","BBRI.JK","BMRI.JK","BBNI.JK","BRIS.JK"],
        "Communication Services": ["TLKM.JK","EXCL.JK","ISAT.JK"],
        "Consumer Defensive": ["UNVR.JK","ICBP.JK","INDF.JK","MYOR.JK","AMRT.JK"],
        "Basic Materials": ["ANTM.JK","INCO.JK","PTBA.JK","ADRO.JK","ITMG.JK"],
        "Energy": ["ADRO.JK","PTBA.JK","ITMG.JK","MEDC.JK","HRUM.JK"],
        "Consumer Cyclical": ["ASII.JK","AUTO.JK","MAPI.JK","ACES.JK","ERAA.JK"],
        "Industrials": ["SMGR.JK","INTP.JK","UNTR.JK","HEXA.JK"],
        "Healthcare": ["KLBF.JK","SIDO.JK","KAEF.JK","MIKA.JK"],
        "Technology": ["GOTO.JK","EMTK.JK","DCII.JK","MTDL.JK"],
        "Real Estate": ["BSDE.JK","CTRA.JK","PWON.JK","SMRA.JK"],
        "Utilities": ["PGAS.JK","TOWR.JK","MTEL.JK","TBIG.JK"],
    }
    peers = PEERS.get(sector, [])
    if not peers:
        return {"_error": f"Sector '{sector}' tidak punya peer mapping. Industry: {industry}"}
    rows = []
    for peer in peers:
        try:
            pi = yf.Ticker(peer).info or {}
            rows.append({
                "Ticker": peer.replace(".JK",""),
                "Name": (pi.get("longName") or pi.get("shortName") or "?")[:25],
                "Price": pi.get("currentPrice") or pi.get("regularMarketPrice"),
                "PER": pi.get("trailingPE"),
                "PBV": pi.get("priceToBook"),
                "ROE_%": pi.get("returnOnEquity", 0)*100 if pi.get("returnOnEquity") else None,
                "Div_Yield_%": pi.get("dividendYield", 0)*100 if pi.get("dividendYield") else None,
                "Market_Cap_B": round(pi.get("marketCap",0)/1e9, 1) if pi.get("marketCap") else None,
            })
        except Exception:
            continue
    if not rows:
        return {"_error": "Tidak bisa fetch data peer"}
    results = {
        "Sector": sector,
        "Industry": industry,
        "Num_Peers": len(rows),
        "Peer_Table": rows,
    }
    # Averages
    def avg(key):
        vals = [r[key] for r in rows if r.get(key) is not None]
        return round(sum(vals)/len(vals), 2) if vals else None
    results["Avg_PER"] = avg("PER")
    results["Avg_PBV"] = avg("PBV")
    results["Avg_ROE_%"] = avg("ROE_%")
    results["Avg_Div_Yield_%"] = avg("Div_Yield_%")
    return results


@st.cache_data(ttl=1800, show_spinner=False)
def compute_market_regime():
    import yfinance as yf
    try:
        ihsg = yf.Ticker("^JKSE").history(period="1y", auto_adjust=False)
        if ihsg.empty: return {"_error": "IHSG data not available"}
    except Exception as e:
        return {"_error": f"IHSG: {e}"}
    c = ihsg["Close"].astype(float)
    if len(c) < 200:
        return {"_error": "Need 200+ bars"}
    sma50 = c.rolling(50).mean().iloc[-1]
    sma200 = c.rolling(200).mean().iloc[-1]
    current = c.iloc[-1]
    rets = c.pct_change().dropna()
    ann_vol = rets.std() * np.sqrt(252) * 100
    # Regime logic
    if current > sma50 > sma200 and ann_vol < 25:
        regime = "🟢 BULL (Low Volatility)"
        score = 80
    elif current > sma50 > sma200:
        regime = "🟢 BULL (High Volatility)"
        score = 65
    elif current < sma50 < sma200 and ann_vol < 25:
        regime = "🔴 BEAR (Low Volatility)"
        score = 25
    elif current < sma50 < sma200:
        regime = "🔴 BEAR (High Volatility)"
        score = 15
    elif current > sma200 and current < sma50:
        regime = "🟡 CORRECTION (Within Bull)"
        score = 45
    elif current < sma200 and current > sma50:
        regime = "🟡 RECOVERY (Within Bear)"
        score = 55
    else:
        regime = "🟡 SIDEWAYS"
        score = 50
    return {
        "IHSG_Current": round(float(current), 2),
        "IHSG_SMA50": round(float(sma50), 2),
        "IHSG_SMA200": round(float(sma200), 2),
        "IHSG_Annual_Volatility_%": round(float(ann_vol), 2),
        "Regime": regime,
        "Regime_Score": score,
        "Recommended_Strategy": "Trend-following long" if score >= 65 else ("Defensive / cash" if score <= 35 else "Range trading / selective"),
        "Position_Sizing_Suggestion": "50-100% equity" if score >= 65 else ("10-30% equity" if score <= 35 else "30-60% equity"),
    }


@st.cache_data(ttl=600, show_spinner=False)
def compute_dividend_extended(tk):
    import yfinance as yf
    try:
        t = yf.Ticker(tk)
        d = t.dividends
    except Exception as e:
        return {"_error": f"Dividends: {e}"}
    if d is None or d.empty:
        return {"_error": "No dividend history"}
    results = {"Years_Tracked": len(d.index), "Dividends_Count": len(d)}
    try:
        df_d = d.copy()
        df_d.index = pd.to_datetime(df_d.index)
        df_d = df_d.sort_index()
        latest = df_d.iloc[-1]
        results["Latest_Dividend"] = float(latest)
        results["Latest_Dividend_Date"] = str(df_d.index[-1].date())
        # Annual total
        annual = df_d.groupby(df_d.index.year).sum()
        results["Years_With_Dividend"] = len(annual)
        # Growth
        if len(annual) >= 2:
            yoy_growths = annual.pct_change().dropna() * 100
            results["Avg_Growth_%"] = round(float(yoy_growths.mean()), 2)
            if len(annual) >= 4:
                cagr = ((annual.iloc[-1] / annual.iloc[0]) ** (1/(len(annual)-1)) - 1) * 100
                results["Dividend_CAGR_%"] = round(float(cagr), 2)
        # Sustainability
        info = t.info or {}
        payout = info.get("payoutRatio")
        if payout: results["Payout_Ratio"] = float(payout)
        fcf = info.get("freeCashflow")
        if fcf and latest:
            results["FCF_Coverage"] = round(float(fcf) / (float(latest) * (annual.iloc[-1]/latest if annual.iloc[-1] > 0 else 1) * 1e9) if False else 0, 2)
        # Consistency
        streak = 0
        for y in annual.sort_index(ascending=False).index:
            if annual[y] > 0: streak += 1
            else: break
        results["Consecutive_Years_Dividend"] = streak
        results["Current_Yield_%"] = round(float(info.get("dividendYield", 0)*100), 2) if info.get("dividendYield") else None
        # Sustainability verdict
        if payout and payout < 0.6 and streak >= 3:
            results["Dividend_Sustainability"] = "🟢 STRONG — payout <60% & 3+ years consistent"
        elif payout and payout < 0.8:
            results["Dividend_Sustainability"] = "🟡 MODERATE — payout <80%"
        elif payout and payout > 0.9:
            results["Dividend_Sustainability"] = "🔴 WARNING — payout >90%, risk of cut"
        else:
            results["Dividend_Sustainability"] = "🟡 UNKNOWN — limited data"
    except Exception as e:
        results["_errors"] = [str(e)[:60]]
    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_relative_valuation(tk):
    import yfinance as yf
    info = fetch_info(tk)
    if not info:
        return {"_error": "No info data"}
    def g(k):
        v = info.get(k)
        if isinstance(v, (int, float)) and not pd.isna(v): return v
        return None
    pe = g("trailingPE"); pbv = g("priceToBook"); ps = g("priceToSalesTrailing12Months")
    sector = info.get("sector", "Unknown")
    # Sector medians (approx from IDX historical)
    SECTOR_MEDIAN = {
        "Financial Services": {"PE": 11.5, "PBV": 1.8, "PS": 2.5},
        "Communication Services": {"PE": 15.0, "PBV": 3.5, "PS": 3.0},
        "Consumer Defensive": {"PE": 18.0, "PBV": 4.0, "PS": 2.0},
        "Basic Materials": {"PE": 8.5, "PBV": 1.2, "PS": 1.0},
        "Energy": {"PE": 6.5, "PBV": 1.0, "PS": 0.8},
        "Consumer Cyclical": {"PE": 12.0, "PBV": 1.5, "PS": 1.0},
        "Industrials": {"PE": 10.0, "PBV": 1.5, "PS": 1.2},
        "Healthcare": {"PE": 22.0, "PBV": 3.5, "PS": 3.0},
        "Technology": {"PE": 25.0, "PBV": 4.0, "PS": 5.0},
        "Real Estate": {"PE": 10.0, "PBV": 0.8, "PS": 1.5},
        "Utilities": {"PE": 14.0, "PBV": 1.8, "PS": 2.5},
    }
    median = SECTOR_MEDIAN.get(sector, {"PE": 12.0, "PBV": 2.0, "PS": 2.0})
    results = {
        "Sector": sector,
        "Sector_Median_PE": median["PE"],
        "Sector_Median_PBV": median["PBV"],
        "Sector_Median_PS": median["PS"],
        "Current_PE": pe,
        "Current_PBV": pbv,
        "Current_PS": ps,
    }
    if pe:
        results["PE_vs_Sector_%"] = round((pe - median["PE"]) / median["PE"] * 100, 1)
        results["PE_Status"] = "✅ UNDERVALUED" if pe < median["PE"] * 0.8 else ("⚖️ FAIR" if pe < median["PE"] * 1.2 else "❌ OVERVALUED")
    if pbv:
        results["PBV_vs_Sector_%"] = round((pbv - median["PBV"]) / median["PBV"] * 100, 1)
        results["PBV_Status"] = "✅ UNDERVALUED" if pbv < median["PBV"] * 0.8 else ("⚖️ FAIR" if pbv < median["PBV"] * 1.2 else "❌ OVERVALUED")
    if ps:
        results["PS_vs_Sector_%"] = round((ps - median["PS"]) / median["PS"] * 100, 1)
        results["PS_Status"] = "✅ UNDERVALUED" if ps < median["PS"] * 0.8 else ("⚖️ FAIR" if ps < median["PS"] * 1.2 else "❌ OVERVALUED")
    # Composite
    scores = []
    for key, val, med in [("PE", pe, median["PE"]), ("PBV", pbv, median["PBV"]), ("PS", ps, median["PS"])]:
        if val and med:
            score = max(0, min(100, 100 - (val / med - 1) * 100))
            scores.append(score)
    if scores:
        results["Composite_Valuation_Score"] = round(sum(scores) / len(scores), 1)
        cs = results["Composite_Valuation_Score"]
        results["Composite_Interpretation"] = f"🟢 Undervalued (score {cs})" if cs > 70 else                                               f"🟡 Fair (score {cs})" if cs > 40 else f"🔴 Overvalued (score {cs})"
    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_trend_alignment(tk):
    df = fetch_prices(tk)
    if df is None or df.empty or len(df) < 50:
        return {"_error": "Need 50+ bars"}
    c = df["Close"].astype(float)
    results = {}
    # MA alignment across timeframes
    try:
        sma5 = c.rolling(5).mean().iloc[-1]
        sma20 = c.rolling(20).mean().iloc[-1]
        sma50 = c.rolling(50).mean().iloc[-1]
        sma200 = c.rolling(200).mean().iloc[-1] if len(c) >= 200 else None
        current = c.iloc[-1]
        results["SMA5"] = float(sma5)
        results["SMA20"] = float(sma20)
        results["SMA50"] = float(sma50)
        results["SMA200"] = float(sma200) if sma200 else None
        results["Current"] = float(current)
        # Alignment score
        signals = []
        if current > sma5: signals.append("Above SMA5")
        if current > sma20: signals.append("Above SMA20")
        if current > sma50: signals.append("Above SMA50")
        if sma200 and current > sma200: signals.append("Above SMA200")
        if sma5 > sma20: signals.append("SMA5>20")
        if sma20 > sma50: signals.append("SMA20>50")
        if sma200 and sma50 > sma200: signals.append("SMA50>200")
        results["Bullish_Signals"] = len(signals)
        results["Signals_Detail"] = ", ".join(signals) if signals else "None"
        results["Alignment_Score"] = round(len(signals) / 7 * 100, 1)
        if len(signals) >= 6:
            results["Trend_Alignment"] = "🟢 STRONG UPTREND (6-7 signals)"
        elif len(signals) >= 4:
            results["Trend_Alignment"] = "🟢 UPTREND (4-5 signals)"
        elif len(signals) >= 2:
            results["Trend_Alignment"] = "🟡 MIXED/NEUTRAL (2-3 signals)"
        else:
            results["Trend_Alignment"] = "🔴 DOWNTREND (0-1 signals)"
        # Slope check
        ma20_prev = c.rolling(20).mean().iloc[-6] if len(c) >= 26 else None
        if ma20_prev:
            slope = (sma20 - ma20_prev) / ma20_prev * 100
            results["SMA20_Slope_5d_%"] = round(float(slope), 2)
            results["SMA20_Direction"] = "↗️ Rising" if slope > 0.5 else ("↘️ Falling" if slope < -0.5 else "→ Flat")
        # MACD on multiple frames
        try:
            import pandas_ta_classic as ta
            macd = float(ta.macd(c, 12, 26, 9).iloc[-1, 2])
            results["MACD_Histogram"] = macd
            results["MACD_State"] = "🟢 Bullish" if macd > 0 else "🔴 Bearish"
            results["MACD_Alignment_With_MA"] = "✅ Aligned" if (macd > 0 and len(signals) >= 5) or (macd < 0 and len(signals) <= 2) else "⚠️ Diverging"
        except Exception:
            pass
    except Exception as e:
        results["_errors"] = [str(e)[:60]]
    return results


# ===== MAIN =====
with st.spinner(f"Mengambil data {tk_jk}..."):
    df_p = fetch_prices(tk_jk)
    info = fetch_info(tk_jk)
    news = fetch_news(tk_jk)
    db_row = fetch_db_latest(ticker)
    master = load_master_table()
    master_row = master.get(ticker, {})

if df_p is None or df_p.empty:
    st.error(f"❌ Tidak ada data harga untuk {tk_jk}.")
    st.stop()

close = df_p["Close"].dropna()
last = float(close.iloc[-1])
prev = float(close.iloc[-2]) if len(close) > 1 else last
chg = ((last - prev) / prev * 100) if prev else 0

with st.spinner("Menghitung SEMUA indikator (~15-25 detik, cache 10 menit)..."):
    ta_all = compute_all_ta_full(tk_jk)
    cdl_all = compute_cdl(tk_jk)
    stat_risk = compute_stat_risk(tk_jk)
    pivot_sr = compute_pivot_sr_vwap(tk_jk)
    fund_ext = compute_extended_fundamental(tk_jk, info, last)
    bandar = compute_bandar(db_row)
    sentiment = compute_sentiment(news)
    screener = evaluate_screener_extended(ticker, tk_jk, master_row, db_row, ta_all)

ta_count = len([k for k in (ta_all or {}) if not k.startswith("_")])
cdl_count = len([k for k in (cdl_all or {}) if not k.startswith("_")])
fund_count = len([k for k, v in (fund_ext or {}).items() if v is not None])
bandar_count = len([k for k, v in (bandar or {}).items() if v is not None])
screener_pass = sum(1 for r in screener if r["Lulus"] == "✅")
screener_total = len(screener)

# ===== TOTAL SCORE =====
scores = compute_total_score(ta_all, fund_ext, bandar, sentiment, stat_risk, screener, last)

m = st.columns(7)
m[0].metric("💰 Harga", f"Rp {last:,.0f}", f"{chg:+.2f}%")
m[1].metric("🎯 TOTAL SKOR", f"{scores['total']}/100",
            help="Weighted: Teknikal 35% · Fundamental 30% · Bandar 15% · Sentiment 10% · Screener 10%")
m[2].metric("📊 TA", f"{ta_count}")
m[3].metric("🕯️ CDL", f"{cdl_count}")
m[4].metric("🎯 Screener", f"{screener_pass}/{screener_total}")
m[5].metric("💰 Fund", f"{fund_count}")
m[6].metric("🕵️ Bandar", f"{bandar_count}")

# Progress + status label
_sv = scores["total"]
st.progress(min(1.0, max(0.0, _sv / 100)))
if _sv >= 75:
    st.success(f"🎯 **Skor {_sv}/100 — SANGAT BAIK** (kandidat kuat)")
elif _sv >= 60:
    st.info(f"🎯 **Skor {_sv}/100 — BAIK** (layak dipertimbangkan)")
elif _sv >= 45:
    st.warning(f"🎯 **Skor {_sv}/100 — NETRAL** (tahan / pantau)")
elif _sv >= 30:
    st.warning(f"🎯 **Skor {_sv}/100 — LEMAH** (hati-hati)")
else:
    st.error(f"🎯 **Skor {_sv}/100 — SANGAT LEMAH** (hindari)")

# Breakdown expander
with st.expander("📊 Breakdown Skor per Kategori", expanded=False):
    sc1, sc2, sc3, sc4, sc5 = st.columns(5)
    sc1.metric("📊 Teknikal (35%)", f"{scores['technical']}/100")
    sc2.metric("💰 Fundamental (30%)", f"{scores['fundamental']}/100")
    sc3.metric("🕵️ Bandar (15%)", f"{scores['bandar']}/100")
    sc4.metric("📰 Sentiment (10%)", f"{scores['sentiment']}/100")
    sc5.metric("🎯 Screener (10%)", f"{scores['screener']}/100")

tabs = st.tabs([
    "📊 TA (ALL)", "🕯️ Candlestick", "🎯 Screener 74",
    "💰 Fundamental", "🕵️ Bandarmology", "📰 Sentiment",
    "⚠️ Risk", "🌐 Context", "📐 Pivot/SR", "📋 SEMUA (ALL)",
    "🕵️ Bandar & Flow (Stockbit)",
    "📊 540 QOHLCV", "🕯️ Tulip CDL", "📈 QuantStats",
    "📊 TA-Lib 150", "📊 Finta 80", "📊 StockStats",
    "🕵️ AI-Saham (IDX Pro)",
    "💰 Financial Ratios (136+)",
    "💸 Valuation Extended (7 Models)",
    "📈 Chart Patterns",
    "🔊 Volume Profile",
    "🌐 Relative Strength",
    "📊 Market Breadth",
    "🕵️ Insider & Ownership",
    "📅 Calendar & Actions",
    "📊 Analyst & Estimates",
    "📄 Financial Statements",
    "📅 Seasonality",
    "🔗 Correlation Matrix",
    "📐 Fibonacci",
    "📏 S/R Clusters",
    "📊 Multi-Timeframe",
    "👥 Peer Comparison",
    "🌊 Market Regime",
    "💰 Dividend Extended",
    "⚖️ Relative Valuation",
    "📈 Trend Alignment"
])

with tabs[0]:
    st.subheader("📊 Semua Indikator Teknikal (pandas_ta catalog)")
    if ta_all and "_error" in ta_all:
        st.error(ta_all["_error"])
    else:
        render_all(ta_all or {}, include_nan=show_nan, height=700)
    st.caption("💡 NaN ditampilkan dengan marker ⚠️ NaN")

with tabs[1]:
    st.subheader("🕯️ Candlestick Patterns (~60 patterns)")
    render_all(cdl_all or {}, include_nan=show_nan, height=600)

with tabs[2]:
    st.subheader("🎯 Super Screener 74 (extended)")
    if screener:
        df_sc = pd.DataFrame(screener)
        f_opt = st.radio("Filter:", ["Semua", "✅ Lulus", "❌ Gagal", "🔒 Manual", "⚠️ Belum"], horizontal=True, key="sc_filter")
        if f_opt == "✅ Lulus": df_sc = df_sc[df_sc["Lulus"] == "✅"]
        elif f_opt == "❌ Gagal": df_sc = df_sc[df_sc["Lulus"] == "❌"]
        elif f_opt == "🔒 Manual": df_sc = df_sc[df_sc["Lulus"] == "🔒"]
        elif f_opt == "⚠️ Belum": df_sc = df_sc[df_sc["Lulus"] == "⚠️"]
        st.dataframe(df_sc, use_container_width=True, width="stretch", height=500)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("✅ Lulus", sum(1 for r in screener if r["Lulus"] == "✅"))
        c2.metric("❌ Gagal", sum(1 for r in screener if r["Lulus"] == "❌"))
        c3.metric("🔒 Manual", sum(1 for r in screener if r["Lulus"] == "🔒"))
        c4.metric("⚠️ Belum", sum(1 for r in screener if r["Lulus"] == "⚠️"))
    else:
        st.warning("Screener tidak dapat dievaluasi.")

with tabs[3]:
    st.subheader("💰 Fundamental (Extended — PEG, EV/EBITDA, DCF, FCF Yield, Graham)")
    render_all(fund_ext or {}, include_nan=show_nan, height=700)

with tabs[4]:
    st.subheader("🕵️ Bandarmology (dari DB)")
    if bandar: render_all(bandar, include_nan=show_nan, height=500)
    else: st.warning("Data bandarmology tidak ada. Import via 99_📥_Import_Data.")

with tabs[5]:
    st.subheader("📰 Sentiment")
    render_all(sentiment, include_nan=show_nan)
    if news:
        st.markdown("**Berita terbaru:**")
        for n in news[:10]:
            st.markdown(f"- **{n.get('title', '?')}** · {n.get('publisher', '')}")

with tabs[6]:
    st.subheader("⚠️ Risk (Extended — Sortino, Calmar, VaR, CVaR, Beta, Alpha, Info Ratio)")
    risk_only = {k: v for k, v in (stat_risk or {}).items() if k.startswith("RISK.")}
    render_all(risk_only, include_nan=show_nan, height=500)

with tabs[7]:
    st.subheader("🌐 Context (VWAP, RVOL, Beta, Alpha, Stat)")
    ctx_only = {}
    for k, v in (pivot_sr or {}).items():
        if k.startswith("CTX."):
            ctx_only[k] = v
    for k, v in (stat_risk or {}).items():
        if k.startswith("STAT.") or k.startswith("RISK.Beta") or k.startswith("RISK.Alpha") or k.startswith("RISK.Corr"):
            ctx_only[k] = v
    ctx_only["CTX.Last_Price"] = last
    render_all(ctx_only, include_nan=show_nan, height=500)

with tabs[8]:
    st.subheader("📐 Pivot Points & Support/Resistance")
    pivot_only = {k: v for k, v in (pivot_sr or {}).items() if k.startswith("PIVOT.") or k.startswith("SR.")}
    render_all(pivot_only, include_nan=show_nan, height=500)

with tabs[9]:
    st.subheader("📋 SEMUA Indikator (Gabungan termasuk NaN)")
    combined = {}
    for src_name, src_dict in [
        ("TA", ta_all), ("CDL", cdl_all), ("STAT", stat_risk),
        ("PIVOT", pivot_sr), ("FUND", fund_ext), ("BANDAR", bandar), ("SENT", sentiment),
    ]:
        for k, v in (src_dict or {}).items():
            if k.startswith("_"): continue
            key = k if "." in k else f"{src_name}.{k}"
            combined[key] = v

    n_valid = sum(1 for v in combined.values() if v is not None and not (isinstance(v, (int, float, np.number)) and pd.isna(v)))
    n_nan = len(combined) - n_valid

    c1, c2, c3 = st.columns(3)
    c1.metric("Total", len(combined))
    c2.metric("✅ Valid", n_valid)
    c3.metric("⚠️ NaN", n_nan)

    render_all(combined, include_nan=show_nan, height=800)

with tabs[10]:
    st.subheader("🕵️ Bandarmology & Flow (Stockbit-style)")
    st.caption("Foreign Flow · Net Foreign · Foreign Strength · Frequency Analyzer · Bandar Proxy")

    # Cek data broker per-saham (idx-bei)
    broker_df = fetch_broker_summary_idxbei(ticker)
    has_broker_data = not broker_df.empty

    # Ambil data DB (foreign flow)
    try:
        db_df = pd.read_sql(
            "SELECT date, ticker, foreign_buy, foreign_sell, value, frequency, volume, close, open, high, low "
            "FROM uploaded_prices WHERE ticker = ? ORDER BY date",
            sqlite3.connect(DB), params=(ticker,)
        )
        if not db_df.empty:
            db_df["date"] = pd.to_datetime(db_df["date"])
    except Exception:
        db_df = pd.DataFrame()

    # === BANDAR MOVEMENT/VALUE/VOLUME (jika data per-broker tersedia) ===
    if has_broker_data:
        st.success("✅ Data broker per-saham tersedia")
        band_data = compute_bandarmology_stockbit(broker_df, db_df)
        ddf = band_data.get("daily_bandar")
        if ddf is not None and not ddf.empty:
            fig1 = go.Figure()
            fig1.add_trace(go.Scatter(x=ddf.index, y=ddf["bandar_movement_cum"], mode="lines", name="Bandar Movement"))
            fig1.add_trace(go.Scatter(x=ddf.index, y=ddf["bandar_movement_ma10"], mode="lines", name="MA10", line=dict(dash="dash")))
            fig1.update_layout(title="Bandar Movement (Kumulatif Volume Top 3 Broker)", height=350, template="plotly_dark")
            st.plotly_chart(fig1, use_container_width=True, width="stretch")
            
            fig2 = go.Figure()
            fig2.add_trace(go.Scatter(x=ddf.index, y=ddf["bandar_value_cum"], mode="lines", name="Bandar Value"))
            fig2.add_trace(go.Scatter(x=ddf.index, y=ddf["bandar_value_ma10"], mode="lines", name="MA10", line=dict(dash="dash")))
            fig2.update_layout(title="Bandar Value (Kumulatif Nilai Top 3 Broker)", height=350, template="plotly_dark")
            st.plotly_chart(fig2, use_container_width=True, width="stretch")
            
            colors = ["#00c853" if v >= 0 else "#ff5252" for v in ddf["bandar_volume_net"]]
            fig3 = go.Figure(go.Bar(x=ddf.index, y=ddf["bandar_volume_net"], marker_color=colors))
            fig3.update_layout(title="Bandar Volume (Net Volume Top 3 Broker)", height=350, template="plotly_dark")
            st.plotly_chart(fig3, use_container_width=True, width="stretch")
    else:
        st.info("""
        ℹ️ **Data broker per-saham (Top 3 broker) tidak tersedia.**
        
        **Kenapa?** Sumber gratis (`idx-bei` broker summary) hanya punya data **whole-market** (tanpa kolom ticker), dan IDX API diblokir Cloudflare dari WSL.
        
        **Yang bisa:** Foreign Flow · Net Foreign · Foreign Strength · Frequency Analyzer · **Bandar Proxy** (foreign flow-based) — semua dari DB `uploaded_prices`.
        
        **Untuk Bandar Movement/Value/Volume lengkap:** perlu **Stockbit Pro** atau API berbayar (api.co.id, Invezgo).
        """)

    # === FOREIGN FLOW + BANDAR PROXY ===
    if not db_df.empty and "foreign_buy" in db_df.columns:
        p = db_df.copy()
        p["foreign_net"] = p["foreign_buy"].fillna(0) - p["foreign_sell"].fillna(0)
        p["foreign_total"] = p["foreign_buy"].fillna(0) + p["foreign_sell"].fillna(0)
        if "value" in p.columns:
            p["foreign_strength_%"] = p["foreign_total"] / (2 * p["value"].replace(0, np.nan)) * 100
        p["foreign_net_cum"] = p["foreign_net"].cumsum()
        
        # Foreign Flow charts
        col_a, col_b = st.columns(2)
        
        with col_a:
            fig4 = go.Figure(go.Scatter(
                x=p["date"], y=p["foreign_net_cum"] / 1e9,
                mode="lines+markers", name="Cumulative Foreign Net",
                line=dict(color="#42a5f5", width=2),
                fill="tozeroy", fillcolor="rgba(66, 165, 245, 0.15)",
            ))
            fig4.update_layout(
                title="Foreign Flow — Kumulatif (Billion Rp)",
                height=350, template="plotly_dark",
                yaxis_title="Net Foreign (Billion Rp)",
            )
            st.plotly_chart(fig4, use_container_width=True, width="stretch")
        
        with col_b:
            colors4 = ["#00c853" if v >= 0 else "#ff5252" for v in p["foreign_net"]]
            fig5 = go.Figure(go.Bar(
                x=p["date"], y=p["foreign_net"] / 1e6, 
                marker_color=colors4, name="Net Foreign (Million Rp)"
            ))
            fig5.update_layout(
                title="Net Foreign Buy/Sell Harian (Million Rp)",
                height=350, template="plotly_dark",
                yaxis_title="Net Foreign (Million Rp)",
            )
            st.plotly_chart(fig5, use_container_width=True, width="stretch")
        
        col_c, col_d = st.columns(2)
        
        with col_c:
            if "foreign_strength_%" in p.columns:
                fig6 = go.Figure(go.Scatter(
                    x=p["date"], y=p["foreign_strength_%"],
                    mode="lines", name="Foreign Strength %",
                    line=dict(color="#ffa726", width=2),
                ))
                fig6.update_layout(
                    title="Foreign Strength (% dari Total Value)",
                    height=350, template="plotly_dark",
                    yaxis_title="Foreign Strength (%)",
                )
                st.plotly_chart(fig6, use_container_width=True, width="stretch")
        
        with col_d:
            if "frequency" in p.columns:
                p["freq_ma20"] = p["frequency"].rolling(20).mean()
                fig7 = go.Figure()
                fig7.add_trace(go.Bar(x=p["date"], y=p["frequency"], name="Frequency", marker_color="#42a5f5"))
                fig7.add_trace(go.Scatter(x=p["date"], y=p["freq_ma20"], name="MA20", line=dict(color="orange", width=2)))
                fig7.update_layout(
                    title="Frequency Analyzer (Frekuensi + MA20)",
                    height=350, template="plotly_dark",
                )
                st.plotly_chart(fig7, use_container_width=True, width="stretch")
        
        # Bandar Proxy Score
        st.markdown("### 🎯 Bandar Proxy Score")
        st.caption("**Proxy** untuk Bandar Movement — menggunakan Foreign Flow sebagai proxy bandar asing")
        
        cum_net = float(p["foreign_net_cum"].iloc[-1]) if len(p) > 0 else 0
        avg_net = float(p["foreign_net"].mean()) if len(p) > 0 else 0
        avg_10d = float(p["foreign_net"].tail(10).mean()) if len(p) >= 10 else avg_net
        recent_5d = float(p["foreign_net"].tail(5).sum()) if len(p) >= 5 else 0
        
        proxy_score = 50
        if cum_net > 0 and avg_net > 0 and avg_10d > 0:
            proxy_score = 80
            status = "🟢 **AKUMULASI BANDAR ASING** — net inflow persisten"
        elif cum_net > 0 and avg_10d > 0:
            proxy_score = 70
            status = "🟢 Akumulasi — foreign inflow berlanjut"
        elif cum_net < 0 and avg_net < 0 and avg_10d < 0:
            proxy_score = 20
            status = "🔴 **DISTRIBUSI BANDAR ASING** — net outflow persisten"
        elif cum_net < 0 and avg_10d < 0:
            proxy_score = 30
            status = "🔴 Distribusi — foreign outflow berlanjut"
        elif recent_5d > 0 and cum_net < 0:
            proxy_score = 60
            status = "🟡 Potensi reversal — baru masuk tapi historis negatif"
        elif recent_5d < 0 and cum_net > 0:
            proxy_score = 40
            status = "🟡 Peringatan — historis akumulasi tapi baru keluar"
        else:
            proxy_score = 50
            status = "⚪ Netral"
        
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Bandar Proxy Score", f"{proxy_score}/100")
        c2.metric("Cum. Net Foreign", f"Rp {cum_net/1e9:,.2f}B")
        c3.metric("Avg Net (All)", f"Rp {avg_net/1e9:,.2f}B/day")
        c4.metric("Avg Net (10d)", f"Rp {avg_10d/1e9:,.2f}B/day")
        
        st.markdown(f"### {status}")
        st.progress(min(1.0, max(0.0, proxy_score / 100)))
        
        with st.expander("📖 Cara Membaca Bandar Proxy"):
            st.markdown("""
            **Bandar Proxy** adalah pendekatan heuristik untuk mendeteksi akumulasi/distribusi
            ketika data broker per-broker tidak tersedia.
            
            **Komponen:**
            - **Cumulative Net Foreign**: total aliran dana asing dari awal periode
            - **Avg Net (All)**: rata-rata aliran harian (indikasi konsistensi)
            - **Avg Net (10d)**: rata-rata 10 hari terakhir (indikasi tren terkini)
            - **Recent 5d**: 5 hari terakhir (indikasi immediate momentum)
            
            **Interpretasi:**
            - 🟢 **Skor > 65**: Akumulasi kuat — bandar asing diperkirakan masuk
            - 🟡 **Skor 40-65**: Netral / tidak konsisten
            - 🔴 **Skor < 40**: Distribusi — bandar asing diperkirakan keluar
            
            ⚠️ **Disclaimer:** Ini **proxy** — bukan Bandar Movement asli dari Top 3 broker.
            Untuk analisis akurat, gunakan **Stockbit Pro** atau API berbayar.
            """)
    else:
        st.warning("⚠️ Data foreign flow tidak tersedia di `uploaded_prices` untuk ticker ini. Import via **📥 Import Data**.")

    st.caption("💡 Data dari `uploaded_prices` (SQLite). Bandar per-broker butuh Stockbit Pro / API berbayar.")

with tabs[11]:
    st.subheader("📊 quant-ohlcv-feature — ALL 540+ indikator")
    st.caption("Auto-discover SEMUA indikator dari 6 folder (momentum/trend/volatility/volume/composite/price)")

    if st.button("🚀 Load SEMUA indikator QOHLCV (~30-90 detik)", key="btn_load_all_qohlcv"):
        st.session_state["qohlcv_load_all"] = True

    if st.session_state.get("qohlcv_load_all"):
        with st.spinner("Menjalankan semua indikator (bisa 30-90 detik)..."):
            qohlcv = compute_qohlcv_curated(tk_jk)
        if "_error" in qohlcv:
            st.error(qohlcv["_error"])
        else:
            q_clean = {k: v for k, v in qohlcv.items() if not k.startswith("_")}
            n_called = qohlcv.get("_count", 0)
            n_skipped = qohlcv.get("_skipped", 0)
            c1, c2, c3 = st.columns(3)
            c1.metric("✅ Berhasil", n_called)
            c2.metric("⏭️ Skipped", n_skipped)
            c3.metric("Total", n_called + n_skipped)
            render_all(q_clean, include_nan=True, height=700)
            if qohlcv.get("_errors"):
                with st.expander("⚠️ Error detail"):
                    for err in qohlcv["_errors"]:
                        st.text(err)
    else:
        st.info("💡 Klik tombol di atas untuk menjalankan semua 540+ indikator. Cache 10 menit — load berikutnya cepat.")

with tabs[12]:
    st.subheader("🕯️ Tulip-rs Candlestick Patterns")
    st.caption("60+ pattern dari tulip-rs (supplement pandas_ta cdl_pattern)")
    with st.spinner("Menjalankan tulip-rs CDL..."):
        tulip = compute_tulip_cdl(tk_jk)
    if "_error" in tulip:
        st.error(tulip["_error"])
    else:
        t_clean = {k: v for k, v in tulip.items() if not k.startswith("_")}
        last_bar = tulip.get("_last_bar", "")
        st.info(f"🎯 Pattern di bar terakhir: **{last_bar}**")
        if t_clean:
            render_all(t_clean, include_nan=True, height=600)
        else:
            st.warning("Tulip-rs tidak mengembalikan pattern.")

with tabs[13]:
    st.subheader("📈 QuantStats — Risk & Performance Metrics")
    st.caption("Sharpe, Sortino, Calmar, VaR, CVaR, Info Ratio, Skew, Kurtosis, dll")
    with st.spinner("Menghitung quantstats..."):
        qstats = compute_quantstats(tk_jk)
    if "_error" in qstats:
        st.error(qstats["_error"])
    else:
        qs_clean = {k: v for k, v in qstats.items() if not k.startswith("_")}
        render_all(qs_clean, include_nan=True, height=600)

with tabs[14]:
    st.subheader("📊 TA-Lib Direct (150+ fungsi)")
    st.caption("Enumerasi semua 150+ fungsi TA-Lib via abstract.Function — Overlap, Momentum, Volume, Volatility, Price, Cycle, Pattern Recognition (61 CDL)")
    with st.spinner("Menjalankan semua TA-Lib functions..."):
        talib_data = compute_talib_direct(tk_jk)
    if "_error" in talib_data:
        st.error(talib_data["_error"])
    else:
        tl_clean = {k: v for k, v in talib_data.items() if not k.startswith("_")}
        c1, c2 = st.columns(2)
        c1.metric("✅ Berhasil", talib_data.get("_count", 0))
        c2.metric("⚠️ Gagal", talib_data.get("_failed", 0))
        render_all(tl_clean, include_nan=True, height=700)
        if talib_data.get("_errors"):
            with st.expander("⚠️ Error detail"):
                for e in talib_data["_errors"]:
                    st.text(e)

with tabs[15]:
    st.subheader("📊 Finta (80+ indikator)")
    st.caption("Indikator dari finta library — SMA/EMA/WMA/HMA, MACD, RSI, IFT_RSI, BBANDS, ATR, ADX, STOCH, MFI, VWAP, PIVOT, dll")
    with st.spinner("Menjalankan semua Finta methods..."):
        finta_data = compute_finta(tk_jk)
    if "_error" in finta_data:
        st.error(finta_data["_error"])
    else:
        fn_clean = {k: v for k, v in finta_data.items() if not k.startswith("_")}
        c1, c2 = st.columns(2)
        c1.metric("✅ Berhasil", finta_data.get("_count", 0))
        c2.metric("Total", len(fn_clean))
        render_all(fn_clean, include_nan=True, height=700)
        if finta_data.get("_errors"):
            with st.expander("⚠️ Error detail"):
                for e in finta_data["_errors"]:
                    st.text(e)

with tabs[16]:
    st.subheader("📊 StockStats (40+ indikator)")
    st.caption("RSI 6/12/24, MACD, KDJ, ATR, Supertrend, MFI, PPO, CHOM, STOCH, Bollinger, AROON, PSL, ADX, NVI, OBV, PVT, dll")
    with st.spinner("Menjalankan StockStats..."):
        ss_data = compute_stockstats(tk_jk)
    if "_error" in ss_data:
        st.error(ss_data["_error"])
    else:
        ss_clean = {k: v for k, v in ss_data.items() if not k.startswith("_")}
        c1 = st.metric("✅ Berhasil", ss_data.get("_count", 0))
        render_all(ss_clean, include_nan=True, height=600)
        if ss_data.get("_errors"):
            with st.expander("⚠️ Error detail"):
                for e in ss_data["_errors"]:
                    st.text(e)

with tabs[14]:
    st.subheader("📊 TA-Lib Direct (150+ fungsi)")
    st.caption("Enumerasi semua 150+ fungsi TA-Lib via abstract.Function — Overlap, Momentum, Volume, Volatility, Price, Cycle, Pattern Recognition (61 CDL)")
    with st.spinner("Menjalankan semua TA-Lib functions..."):
        talib_data = compute_talib_direct(tk_jk)
    if "_error" in talib_data:
        st.error(talib_data["_error"])
    else:
        tl_clean = {k: v for k, v in talib_data.items() if not k.startswith("_")}
        c1, c2 = st.columns(2)
        c1.metric("✅ Berhasil", talib_data.get("_count", 0))
        c2.metric("⚠️ Gagal", talib_data.get("_failed", 0))
        render_all(tl_clean, include_nan=True, height=700)
        if talib_data.get("_errors"):
            with st.expander("⚠️ Error detail"):
                for e in talib_data["_errors"]:
                    st.text(e)

with tabs[15]:
    st.subheader("📊 Finta (80+ indikator)")
    st.caption("Indikator dari finta library — SMA/EMA/WMA/HMA, MACD, RSI, IFT_RSI, BBANDS, ATR, ADX, STOCH, MFI, VWAP, PIVOT, dll")
    with st.spinner("Menjalankan semua Finta methods..."):
        finta_data = compute_finta(tk_jk)
    if "_error" in finta_data:
        st.error(finta_data["_error"])
    else:
        fn_clean = {k: v for k, v in finta_data.items() if not k.startswith("_")}
        c1, c2 = st.columns(2)
        c1.metric("✅ Berhasil", finta_data.get("_count", 0))
        c2.metric("Total", len(fn_clean))
        render_all(fn_clean, include_nan=True, height=700)
        if finta_data.get("_errors"):
            with st.expander("⚠️ Error detail"):
                for e in finta_data["_errors"]:
                    st.text(e)

with tabs[16]:
    st.subheader("📊 StockStats (40+ indikator)")
    st.caption("RSI 6/12/24, MACD, KDJ, ATR, Supertrend, MFI, PPO, CHOM, STOCH, Bollinger, AROON, PSL, ADX, NVI, OBV, PVT, dll")
    with st.spinner("Menjalankan StockStats..."):
        ss_data = compute_stockstats(tk_jk)
    if "_error" in ss_data:
        st.error(ss_data["_error"])
    else:
        ss_clean = {k: v for k, v in ss_data.items() if not k.startswith("_")}
        c1 = st.metric("✅ Berhasil", ss_data.get("_count", 0))
        render_all(ss_clean, include_nan=True, height=600)
        if ss_data.get("_errors"):
            with st.expander("⚠️ Error detail"):
                for e in ss_data["_errors"]:
                    st.text(e)

with tabs[17]:
    st.subheader("🕵️ AI-Saham (IDX Pro)")
    st.caption("Bandar Detector · Indicator Snapshot · Risk Gate · Foreign Accumulation Screener · 12-panel View")

    with st.spinner("Menjalankan ai-saham CLI (fetch + view + indicator + risk + accum)..."):
        ai = compute_ai_saham(tk_jk)

    if "_error" in ai:
        st.error(ai["_error"])
    else:
        errors = ai.get("_errors") or []
        view_text = ai.get("VIEW_TEXT")
        ind = {k: v for k, v in ai.items() if k.startswith("IND.")}
        risk = {k: v for k, v in ai.items() if k.startswith("RISK.")}
        acc = ai.get("ACCUM")

        n_ind = len([k for k in ind if not k.endswith("_count")])
        n_risk = len(risk)
        if isinstance(acc, list):
            n_acc = len(acc)
        elif isinstance(acc, dict):
            n_acc = len(acc)
        else:
            n_acc = 0

        c1, c2, c3 = st.columns(3)
        c1.metric("📊 Indicator fields", n_ind)
        c2.metric("⚠️ Risk fields", n_risk)
        c3.metric("🕵️ Accum entries", n_acc)

        st.markdown("### 📊 Indicator Snapshot (JSON)")
        if ind:
            render_all(ind, include_nan=True, height=400)
        else:
            st.info("Indicator snapshot kosong — cek output `saham indicator snapshot`.")

        st.markdown("### ⚠️ Risk Gate")
        if risk:
            render_all(risk, include_nan=True, height=300)
        else:
            st.info("Risk gate kosong.")

        st.markdown("### 🕵️ Foreign Accumulation Screener (LQ45)")
        if isinstance(acc, list) and acc:
            try:
                st.dataframe(pd.DataFrame(acc), use_container_width=True, width="stretch", height=400)
            except Exception:
                st.json(acc)
        elif isinstance(acc, dict) and acc:
            st.json(acc)
        else:
            st.info("Screener accum tidak tersedia (best effort; butuh data broker/IDX).")

        st.markdown("### 🖥️ saham view — 12 Panel")
        if view_text:
            st.code(view_text, language="text")
        else:
            st.info("Output `saham view` kosong — pastikan `saham fetch market/broker` berhasil.")

        if errors:
            with st.expander(f"⚠️ {len(errors)} error/warning"):
                for e in errors:
                    st.text(e)


with tabs[18]:
    st.subheader("💰 Financial Ratios (136+) + Scoring Models")
    st.caption("Profitability · Liquidity · Leverage · Valuation · Growth · Graham Number · Altman Z · Piotroski F")
    with st.spinner("Menghitung rasio keuangan + scoring models..."):
        fr_data = compute_fin_ratios(tk_jk, info)
    if "_error" in fr_data:
        st.error(fr_data["_error"])
    else:
        fr_clean = {k: v for k, v in fr_data.items() if not k.startswith("_")}
        c1 = st.metric("✅ Rasio Terhitung", fr_data.get("_count", 0))
        render_all(fr_clean, include_nan=True, height=700)
        if fr_data.get("_errors"):
            with st.expander("⚠️ Error detail"):
                for e in fr_data["_errors"]:
                    st.text(e)


with tabs[19]:
    st.subheader("💸 Valuation Extended — 7 Metode")
    st.caption("DCF · Gordon · Reverse DCF · ROIC vs WACC · PEG · EV/EBITDA · EPV")
    with st.spinner("Menghitung 7 metode valuasi..."):
        val = compute_valuation_extended(tk_jk, info, last)
    if "_error" in val:
        st.error(val["_error"])
    else:
        v_clean = {k: v for k, v in val.items() if not k.startswith("_")}
        avg_fv = v_clean.get("SUMMARY_Avg_Fair_Value")
        cur_p = v_clean.get("Current_Price")
        mos = v_clean.get("SUMMARY_MoS_%")
        verdict = v_clean.get("SUMMARY_Verdict", "—")
        n_methods = v_clean.get("SUMMARY_Num_Methods", 0)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("💰 Current Price", f"Rp {cur_p:,.0f}" if cur_p else "—")
        c2.metric("📊 Avg Fair Value", f"Rp {avg_fv:,.0f}" if avg_fv else "—", f"{mos:+.1f}%" if mos is not None else None)
        c3.metric("🎯 Methods Used", f"{n_methods}/7")
        c4.metric("📋 Verdict", verdict)
        render_all(v_clean, include_nan=True, height=600)
        if val.get("_errors"):
            with st.expander("⚠️ Error detail"):
                for e in val["_errors"]:
                    st.text(e)


with tabs[20]:
    st.subheader("📈 Chart Patterns Detection")
    st.caption("Head & Shoulders · Double Top/Bottom · Triangle · Flag · Cup & Handle · Wedge (via scipy.signal)")
    with st.spinner("Mendeteksi chart patterns..."):
        cp = compute_chart_patterns(tk_jk)
    if "_error" in cp: st.error(cp["_error"])
    else: render_all(cp, include_nan=True, height=400)

with tabs[21]:
    st.subheader("🔊 Volume Profile")
    st.caption("POC (Point of Control) · VAH · VAL · HVN — level harga dengan volume tertinggi")
    with st.spinner("Menghitung volume profile..."):
        vp = compute_volume_profile(tk_jk)
    if "_error" in vp: st.error(vp["_error"])
    else: render_all(vp, include_nan=True, height=400)

with tabs[22]:
    st.subheader("🌐 Relative Strength vs IHSG")
    st.caption("Alpha vs IHSG 1W/1M/3M/6M/1Y · RS rating proxy")
    with st.spinner("Menghitung relative strength..."):
        rs = compute_relative_strength(tk_jk)
    if "_error" in rs: st.error(rs["_error"])
    else: render_all(rs, include_nan=True, height=500)

with tabs[23]:
    st.subheader("📊 Market Breadth")
    st.caption("Advance/Decline · % saham di atas MA20 & MA50 (dari DB ~900 ticker)")
    with st.spinner("Menghitung market breadth (30-60 detik)..."):
        mb = compute_market_breadth()
    if "_error" in mb: st.error(mb["_error"])
    else: render_all(mb, include_nan=True, height=300)

with tabs[24]:
    st.subheader("🕵️ Insider & Ownership")
    st.caption("Insider transactions · Institutional holders · Major holders")
    with st.spinner("Mengambil insider & ownership..."):
        ins = compute_insider_ownership(tk_jk)
    if "_error" in ins: st.info(ins["_error"])
    else: render_all(ins, include_nan=True, height=500)

with tabs[25]:
    st.subheader("📅 Calendar & Corporate Actions")
    st.caption("Earnings calendar · Dividend history · Splits")
    with st.spinner("Mengambil calendar..."):
        cal = compute_calendar_actions(tk_jk)
    if "_error" in cal: st.info(cal["_error"])
    else: render_all(cal, include_nan=True, height=500)



with tabs[26]:
    st.subheader("📊 Analyst & Estimates")
    st.caption("Price targets · Recommendations · Earnings & revenue estimates")
    with st.spinner("Mengambil analyst data..."):
        ae = compute_analyst_estimates(tk_jk)
    if "_error" in ae: st.error(ae["_error"])
    else:
        ae_clean = {k: v for k, v in ae.items() if not k.startswith("_")}
        if ae_clean:
            render_all(ae_clean, include_nan=True, height=500)
        else:
            st.info("No analyst data available for this ticker.")
        if ae.get("_errors"):
            with st.expander("⚠️ Error detail"):
                for e in ae["_errors"]: st.text(e)

with tabs[27]:
    st.subheader("📄 Financial Statements")
    st.caption("Income Statement · Balance Sheet · Cash Flow — 4 tahun terakhir")
    with st.spinner("Mengambil financial statements..."):
        fs = compute_financial_statements(tk_jk)
    shown = 0
    for key, title in [("INCOME","📊 Income Statement"),("BALANCE","📊 Balance Sheet"),("CASHFLOW","📊 Cash Flow")]:
        if key in fs and isinstance(fs[key], pd.DataFrame):
            st.markdown(f"### {title}")
            try:
                df_show = fs[key]
                if not df_show.empty:
                    st.dataframe(df_show.head(30), use_container_width=True, width="stretch", height=400)
                    shown += 1
            except Exception as e:
                st.warning(f"Display error: {e}")
    if shown == 0:
        st.info("Financial statements tidak tersedia untuk ticker ini.")
    if fs.get("_errors"):
        with st.expander("⚠️ Error detail"):
            for e in fs["_errors"]: st.text(e)

with tabs[28]:
    st.subheader("📅 Seasonality Analysis")
    st.caption("Rata-rata return per bulan (5 tahun) · Win rate per bulan")
    with st.spinner("Menghitung seasonality..."):
        seas = compute_seasonality(tk_jk)
    if "_error" in seas: st.error(seas["_error"])
    else: render_all(seas, include_nan=True, height=500)

with tabs[29]:
    st.subheader("🔗 Correlation Matrix")
    st.caption("Korelasi dengan IHSG, Gold, Oil, USD/IDR (6 bulan returns)")
    with st.spinner("Menghitung korelasi..."):
        corr_data = compute_correlation_matrix(tk_jk)
    if "_error" in corr_data: st.error(corr_data["_error"])
    else:
        corr_vals = {k: v for k, v in corr_data.items() if not k.startswith("_") and k != "Correlation_Matrix_Text"}
        render_all(corr_vals, include_nan=True, height=300)
        if "Correlation_Matrix_Text" in corr_data:
            st.markdown("### 📊 Matrix")
            st.code(corr_data["Correlation_Matrix_Text"], language="text")

with tabs[30]:
    st.subheader("📐 Fibonacci Retracement")
    st.caption("Auto-detect swing high/low · Retracement levels 23.6%–161.8%")
    with st.spinner("Menghitung Fibonacci levels..."):
        fib = compute_fibonacci(tk_jk)
    if "_error" in fib: st.error(fib["_error"])
    else: render_all(fib, include_nan=True, height=500)

with tabs[31]:
    st.subheader("📏 Support/Resistance Clusters")
    st.caption("Level dengan multiple touches · 1.5% tolerance · 2% prominence")
    with st.spinner("Menghitung S/R clusters..."):
        sr = compute_sr_clusters(tk_jk)
    if "_error" in sr: st.error(sr["_error"])
    else: render_all(sr, include_nan=True, height=400)



with tabs[32]:
    st.subheader("📊 Multi-Timeframe Analysis")
    st.caption("Daily · Weekly · Monthly — RSI, MACD, SMA, ADX, Trend per timeframe")
    with st.spinner("Menghitung multi-timeframe..."):
        mtf = compute_multi_timeframe(tk_jk)
    if "_error" in mtf: st.error(mtf["_error"])
    else: render_all(mtf, include_nan=True, height=500)

with tabs[33]:
    st.subheader("👥 Peer Comparison")
    st.caption("Compare dengan peer di sektor yang sama — PER, PBV, ROE, Div Yield, Market Cap")
    with st.spinner("Mengambil data peer (bisa 10-20 detik)..."):
        peer = compute_peer_comparison(tk_jk)
    if "_error" in peer: st.info(peer["_error"])
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Sector", peer.get("Sector","?"))
        c2.metric("Peers Count", peer.get("Num_Peers",0))
        c3.metric("Avg PER", peer.get("Avg_PER", "—"))
        c4.metric("Avg PBV", peer.get("Avg_PBV", "—"))
        if peer.get("Peer_Table"):
            st.dataframe(pd.DataFrame(peer["Peer_Table"]), use_container_width=True, width="stretch", height=400)
        peer_clean = {k: v for k, v in peer.items() if not k.startswith("_") and k != "Peer_Table" and not isinstance(v, list)}
        render_all(peer_clean, include_nan=True, height=200)

with tabs[34]:
    st.subheader("🌊 Market Regime (IHSG)")
    st.caption("Bull / Bear / Sideways berdasarkan IHSG vs SMA50/200 + volatility")
    with st.spinner("Menghitung market regime..."):
        reg = compute_market_regime()
    if "_error" in reg: st.error(reg["_error"])
    else:
        c1, c2, c3 = st.columns(3)
        c1.metric("IHSG", f"{reg.get('IHSG_Current',0):,.2f}")
        c2.metric("SMA50 / SMA200", f"{reg.get('IHSG_SMA50',0):,.0f} / {reg.get('IHSG_SMA200',0):,.0f}")
        c3.metric("Regime Score", f"{reg.get('Regime_Score',0)}/100")
        st.success(f"**{reg.get('Regime','?')}**")
        st.progress(reg.get("Regime_Score", 0) / 100)
        render_all(reg, include_nan=True, height=400)

with tabs[35]:
    st.subheader("💰 Dividend Extended Analysis")
    st.caption("History · Growth CAGR · Sustainability · Payout Ratio · Consecutive years")
    with st.spinner("Menganalisis dividen..."):
        div = compute_dividend_extended(tk_jk)
    if "_error" in div: st.info(div["_error"])
    else: render_all(div, include_nan=True, height=500)

with tabs[36]:
    st.subheader("⚖️ Relative Valuation vs Sector")
    st.caption("PER / PBV / PS dibanding median sektor IDX")
    with st.spinner("Menghitung relative valuation..."):
        rel = compute_relative_valuation(tk_jk)
    if "_error" in rel: st.error(rel["_error"])
    else:
        cs = rel.get("Composite_Valuation_Score")
        if cs:
            c1, c2, c3 = st.columns(3)
            c1.metric("Composite Score", f"{cs}/100")
            c2.metric("Sector", rel.get("Sector","?"))
            c3.metric("Interpretation", rel.get("Composite_Interpretation","—"))
            st.progress(min(1.0, cs / 100))
        render_all(rel, include_nan=True, height=500)

with tabs[37]:
    st.subheader("📈 Trend Alignment (Multi-MA)")
    st.caption("7-signal alignment check · SMA5/20/50/200 · Slope · MACD alignment")
    with st.spinner("Menghitung trend alignment..."):
        trend = compute_trend_alignment(tk_jk)
    if "_error" in trend: st.error(trend["_error"])
    else:
        align = trend.get("Alignment_Score")
        if align:
            st.metric("Alignment Score", f"{align}/100", trend.get("Trend_Alignment","—"))
            st.progress(min(1.0, align / 100))
        render_all(trend, include_nan=True, height=400)


# Export ALL (including NaN)
all_data = {}
for src_name, src_dict in [
    ("TA", ta_all), ("CDL", cdl_all), ("STAT", stat_risk),
    ("PIVOT", pivot_sr), ("FUND", fund_ext), ("BANDAR", bandar), ("SENT", sentiment),
]:
    for k, v in (src_dict or {}).items():
        if k.startswith("_"): continue
        all_data[k if "." in k else f"{src_name}.{k}"] = v
all_data["_ticker"] = ticker
all_data["_price"] = last
all_data["_date"] = df_p.index[-1].strftime("%Y-%m-%d") if not df_p.empty else "?"

exp_rows = []
for k, v in all_data.items():
    if v is None:
        exp_rows.append({"key": k, "value": "NaN"})
    else:
        try:
            if isinstance(v, (int, float, np.number)) and pd.isna(v):
                exp_rows.append({"key": k, "value": "NaN"})
            else:
                exp_rows.append({"key": k, "value": str(v)})
        except (TypeError, ValueError):
            exp_rows.append({"key": k, "value": str(v)})

exp = pd.DataFrame(exp_rows)
st.download_button(
    "📥 Download SEMUA Indikator (termasuk NaN)",
    data=exp.to_csv(index=False).encode("utf-8"),
    file_name=f"everything_ALL_{ticker}_{datetime.now().strftime('%Y%m%d')}.csv",
    mime="text/csv",
)
st.caption("💡 Cache 10 menit. NaN di CSV ditulis sebagai 'NaN'.")
