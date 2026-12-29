"""101_Everything_Analyzer — ALL indicators including NaN."""
import streamlit as st
from streamlit_autorefresh import st_autorefresh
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


# === AUTO-REFRESH (2 menit) ===
st_autorefresh(interval=120_000, key="idx_auto_refresh")
_c1, _c2 = st.columns([3, 1])
with _c2:
    if st.button("🔄 Refresh data sekarang", width="stretch"):
        st.cache_data.clear()
        st.rerun()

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
# HYBRID_FETCH_PRICES_V2 — DB + yfinance unified
@st.cache_data(ttl=120, show_spinner=False)
def fetch_prices(tk):
    """Hybrid fetch: yfinance (intraday) + DB EOD. DB wins for overlapping dates.

    DB data dari file resmi IDX "Ringkasan Saham" lebih akurat untuk IDX stocks
    dibanding yfinance, jadi DB yang menang saat tanggal sama.
    """
    try:
        from utils.data_hybrid import fetch_prices_hybrid
        df = fetch_prices_hybrid(tk, use_yfinance=True, use_db=True)
        if df is not None and not df.empty:
            return df
    except Exception:
        pass
    # Fallback: yfinance only
    try:
        import yfinance as yf
        try:
            s = curl_requests.Session(impersonate="chrome110")
            df = yf.Ticker(tk, session=s).history(period="1y", auto_adjust=False)
        except Exception:
            df = yf.download(tk, period="1y", progress=False, auto_adjust=False)
        if df is not None and not df.empty:
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            df = df.dropna(subset=["Close"])
            if len(df) > 0:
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
    rets = c.pct_change(fill_method=None).dropna()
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
            ir = ihsg["Close"].pct_change(fill_method=None).dropna()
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
    # FZN bandar data (Stockbit) — untuk item 30/34/35/36/37
    _fzn_bandar = {}
    _fzn_broker = {}
    try:
        from utils.analyzer.ext_fzn_idx import compute_fzn_bandar_detect, compute_fzn_broker_summary
        _fzn_bandar = compute_fzn_bandar_detect(ticker) or {}
        _fzn_broker = compute_fzn_broker_summary(ticker) or {}
    except Exception:
        pass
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

    if _fzn_bandar and not _fzn_bandar.get("_error"):
        _sig34 = str(_fzn_bandar.get("FZN.BANDAR.signal", "")).lower()
        _np34 = _fzn_bandar.get("FZN.BANDAR.net_pct") or 0
        _is_acc34 = _sig34 == "accumulation" and _np34 >= 15
        _is_dist34 = _sig34 == "distribution" and _np34 <= -15
        add(34, "Broker", "Big Acc > Big Dist", "Veto", "✅" if (_is_acc34 and not _is_dist34) else "❌", f"{_sig34} {_np34:+.1f}%")
    else:
        add(34, "Broker", "Big Acc > Big Dist", "Veto", "🔒", "Butuh broker live")
    if _fzn_broker and not _fzn_broker.get("_error"):
        _buyers37 = _fzn_broker.get("_buyers_top10", [])
        _sellers37 = _fzn_broker.get("_sellers_top10", [])
        if _buyers37 and _sellers37:
            _tb37 = _buyers37[0].get("value", 0) or 0
            _ts37 = _sellers37[0].get("value", 0) or 0
            _ok37 = _tb37 > _ts37
            add(37, "Broker", "Bebas Broker Hama", "Veto",
                "✅" if _ok37 else "❌",
                f"TopBuy {_buyers37[0].get('code','?')}: {_tb37/1e9:.1f}B vs TopSell {_sellers37[0].get('code','?')}: {_ts37/1e9:.1f}B")
        else:
            add(37, "Broker", "Bebas Broker Hama", "Veto", "🔒", "Data broker kosong")
    else:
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

    # SCREENER_4ITEMS_V1 — item 29
    try:
        if len(df_p) > 3:
            _ret3 = (df_p["Close"].iloc[-1] / df_p["Close"].iloc[-4] - 1) * 100
            add(29, "Filter", "Tidak Overbought 3 Hari (<20%)", "Wajib",
                "✅" if _ret3 < 20 else "❌", f"{_ret3:+.1f}%")
        else:
            add(29, "Filter", "Tidak Overbought 3 Hari (<20%)", "Wajib", "🔒", "Data < 4 bar")
    except Exception as _e29:
        add(29, "Filter", "Tidak Overbought 3 Hari (<20%)", "Wajib", "⚠️", str(_e29)[:40])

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

    if _fzn_bandar and not _fzn_bandar.get("_error"):
        _nv30 = _fzn_bandar.get("FZN.BANDAR.net_value") or 0
        add(30, "Broker", "Top Broker Net Buy", "Wajib",
            "✅" if _nv30 > 0 else "❌",
            f"net {_nv30/1e9:+.1f}B")
    else:
        add(30, "Broker", "Top Broker Net Buy", "Wajib", "🔒", "Butuh broker live")
    if _fzn_bandar and not _fzn_bandar.get("_error"):
        _sig35 = str(_fzn_bandar.get("FZN.BANDAR.signal", "")).lower()
        _ph35 = _fzn_bandar.get("FZN.BANDAR.phase", "")
        add(35, "Bandarmology", "Bandar Value & Movement", "Wajib",
            "✅" if _sig35 == "accumulation" else ("❌" if _sig35 == "distribution" else "⚠️"),
            f"{_sig35} · {_ph35}")
    else:
        add(35, "Bandarmology", "Bandar Value & Movement", "Wajib", "🔒", "Butuh broker live")
    if _fzn_bandar and not _fzn_bandar.get("_error"):
        _nl36 = _fzn_bandar.get("FZN.BANDAR.net_lots") or 0
        _tl36 = _fzn_bandar.get("FZN.BANDAR.total_lots") or 1
        _nls36 = (_nl36 / _tl36 * 100) if _tl36 > 0 else 0
        add(36, "Bandarmology", "Bandar Volume Lonjakan", "Wajib",
            "✅" if _nls36 >= 5 else "❌",
            f"net {_nls36:+.1f}% lots")
    else:
        add(36, "Bandarmology", "Bandar Volume Lonjakan", "Wajib", "🔒", "Butuh broker live")
    # SCREENER_4ITEMS_V1 — item 62
    try:
        if len(df_p) > 0 and df_p["Volume"].sum() > 0:
            _typical62 = (df_p["High"] + df_p["Low"] + df_p["Close"]) / 3
            _vwap62 = (_typical62 * df_p["Volume"]).cumsum() / df_p["Volume"].cumsum()
            _vwap_now62 = _vwap62.iloc[-1]
            _close_now62 = df_p["Close"].iloc[-1]
            add(62, "Konfirmasi", "Close > VWAP", "Wajib",
                "✅" if _close_now62 > _vwap_now62 else "❌",
                f"C:{_close_now62:.0f} VWAP:{_vwap_now62:.0f}")
        else:
            add(62, "Konfirmasi", "Close > VWAP", "Wajib", "🔒", "Volume 0")
    except Exception as _e62:
        add(62, "Konfirmasi", "Close > VWAP", "Wajib", "⚠️", str(_e62)[:40])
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
    # SCREENER_4ITEMS_V1 — item 60
    try:
        if len(df_p) > 20:
            import pandas_ta_classic as _ta60
            _atr_series60 = _ta60.atr(df_p["High"], df_p["Low"], df_p["Close"], length=14)
            if _atr_series60 is not None and len(_atr_series60.dropna()) > 6:
                _atr_now60 = _atr_series60.iloc[-1]
                _atr_prev60 = _atr_series60.iloc[-6]
                if _atr_prev60 and _atr_prev60 > 0:
                    _atr_chg60 = (_atr_now60 - _atr_prev60) / _atr_prev60 * 100
                    add(60, "Volatilitas", "ATR Meningkat", "Ideal",
                        "✅" if _atr_chg60 > 5 else "❌",
                        f"ATR {_atr_now60:.2f} ({_atr_chg60:+.1f}% 5d)")
                else:
                    add(60, "Volatilitas", "ATR Meningkat", "Ideal", "🔒", "ATR prev 0")
            else:
                add(60, "Volatilitas", "ATR Meningkat", "Ideal", "🔒", "Data ATR kurang")
        else:
            add(60, "Volatilitas", "ATR Meningkat", "Ideal", "🔒", "Data < 20 bar")
    except Exception as _e60:
        add(60, "Volatilitas", "ATR Meningkat", "Ideal", "⚠️", str(_e60)[:40])

    # SCREENER_4ITEMS_V1 — item 51
    try:
        import pandas_ta_classic as _ta51
        _cdl51 = _ta51.cdl_pattern(
            df_p["Open"], df_p["High"], df_p["Low"], df_p["Close"],
            name=["engulfing", "hammer", "morningstar", "dragonflydoji", "piercing"]
        )
        _bull51 = []
        if _cdl51 is not None and len(_cdl51) > 0:
            for _col in _cdl51.columns:
                _v = _cdl51[_col].iloc[-1]
                if _v is not None and _v > 0:
                    _bull51.append(_col.replace("CDL_", "").lower())
        add(51, "Candlestick", "Candlestick Bullish Primer", "Wajib/Ideal",
            "✅" if _bull51 else "❌",
            ", ".join(_bull51[:3]) if _bull51 else "Tidak ada")
    except Exception as _e51:
        add(51, "Candlestick", "Candlestick Bullish Primer", "Wajib/Ideal", "⚠️", str(_e51)[:40])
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
        st.dataframe(pd.DataFrame(rows), width="stretch", height=height)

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

    # Bandar FZN (Stockbit live) — tambahan ±40 dari signal/net_pct/foreign_net
    try:
        _tk_fzn_s = st.session_state.get("ev3_last_tk", None)
        if _tk_fzn_s:
            from utils.analyzer.ext_fzn_idx import compute_fzn_bandar_detect as _cbfd
            _bf_s = _cbfd(_tk_fzn_s) or {}
            if _bf_s and not _bf_s.get("_error"):
                _sig_s = str(_bf_s.get("FZN.BANDAR.signal", "")).lower()
                _np_s = _bf_s.get("FZN.BANDAR.net_pct") or 0
                _fn_s = _bf_s.get("FZN.BANDAR.foreign_net_value") or 0
                if _sig_s == "accumulation":
                    band += 15
                elif _sig_s == "distribution":
                    band -= 15
                if _np_s >= 15: band += 15
                elif _np_s >= 5: band += 10
                elif _np_s <= -15: band -= 15
                elif _np_s <= -5: band -= 10
                if _fn_s > 0: band += 10
                elif _fn_s < 0: band -= 10
    except Exception:
        pass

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

    rets = df_p["Close"].pct_change(fill_method=None).dropna()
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
    returns = df5["Close"].pct_change(fill_method=None).dropna()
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
    corr = merged.pct_change(fill_method=None).dropna().corr()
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
    rets = c.pct_change(fill_method=None).dropna()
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
            yoy_growths = annual.pct_change(fill_method=None).dropna() * 100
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


# ===== 3 NEW PRACTICAL HELPERS =====
@st.cache_data(ttl=600, show_spinner=False)
def compute_trade_setup(tk):
    """Entry, Stop Loss, Take Profit, position sizing, R:R based on ATR + S/R."""
    df = fetch_prices(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": "Need 30+ bars"}
    c = df["Close"].astype(float)
    h = df["High"].astype(float); l = df["Low"].astype(float)
    current = float(c.iloc[-1])
    results = {"Current_Price": current}

    # ATR
    try:
        import pandas_ta_classic as ta
        atr = float(ta.atr(h, l, c, length=14).iloc[-1])
        results["ATR_14"] = round(atr, 2)
    except Exception:
        atr = current * 0.02
        results["ATR_14"] = round(atr, 2)

    # SMA (trend direction)
    sma20 = float(c.rolling(20).mean().iloc[-1]) if len(c) >= 20 else current
    sma50 = float(c.rolling(50).mean().iloc[-1]) if len(c) >= 50 else current
    results["SMA20"] = round(sma20, 2)
    results["SMA50"] = round(sma50, 2)
    trend = "UP" if current > sma20 > sma50 else ("DOWN" if current < sma20 < sma50 else "SIDEWAYS")
    results["Trend"] = trend

    # Support / Resistance simple (20-day swing)
    support_20 = float(l.tail(20).min())
    resistance_20 = float(h.tail(20).max())
    results["Support_20d"] = round(support_20, 2)
    results["Resistance_20d"] = round(resistance_20, 2)

    # Entry plan
    if trend == "UP":
        results["Setup_Type"] = "🟢 LONG (Uptrend)"
        results["Entry_Price"] = round(current, 2)
        results["Stop_Loss"] = round(max(support_20 * 0.99, current - 2 * atr), 2)
        results["Take_Profit_1"] = round(current + 1.5 * atr, 2)
        results["Take_Profit_2"] = round(resistance_20 * 1.01, 2) if resistance_20 > current else round(current + 3 * atr, 2)
        results["Risk_per_Share"] = round(current - results["Stop_Loss"], 2)
        results["Reward_1_per_Share"] = round(results["Take_Profit_1"] - current, 2)
        results["R_R_Ratio_TP1"] = round(results["Reward_1_per_Share"] / results["Risk_per_Share"], 2) if results["Risk_per_Share"] > 0 else None
    elif trend == "DOWN":
        results["Setup_Type"] = "🔴 SHORT/AVOID (Downtrend)"
        results["Entry_Price"] = round(current, 2)
        results["Stop_Loss"] = round(min(resistance_20 * 1.01, current + 2 * atr), 2)
        results["Take_Profit_1"] = round(current - 1.5 * atr, 2)
        results["Take_Profit_2"] = round(support_20 * 0.99, 2) if support_20 < current else round(current - 3 * atr, 2)
        results["Risk_per_Share"] = round(results["Stop_Loss"] - current, 2)
        results["Reward_1_per_Share"] = round(current - results["Take_Profit_1"], 2)
        results["R_R_Ratio_TP1"] = round(results["Reward_1_per_Share"] / results["Risk_per_Share"], 2) if results["Risk_per_Share"] > 0 else None
    else:
        results["Setup_Type"] = "⚪ SIDEWAYS — WAIT for breakout/breakdown"
        results["Entry_Breakout_UP"] = round(resistance_20 * 1.01, 2)
        results["Entry_Breakdown_DOWN"] = round(support_20 * 0.99, 2)
        results["Stop_Loss_Breakout"] = round(resistance_20 * 0.98, 2)
        results["Take_Profit_Breakout"] = round(resistance_20 + 2 * atr, 2)

    # Position sizing (IDX: 1 lot = 100 shares)
    for risk_pct in [1.0, 2.0, 3.0]:
        capital = 10_000_000  # Rp 10 juta default
        risk_rp = capital * risk_pct / 100
        risk_ps = results.get("Risk_per_Share", 0)
        if risk_ps and risk_ps > 0:
            shares = int(risk_rp / risk_ps)
            lots = shares // 100
            results[f"Position_Lots_Risk_{risk_pct}%"] = int(lots)
            results[f"Position_Value_Rp_Risk_{risk_pct}%"] = int(lots * 100 * current)

    results["Note"] = "Simulasi dengan modal Rp 10 juta (ubah sesuai kebutuhan)"
    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_backtest_quick(tk, fast=20, slow=50):
    """Simple MA crossover backtest — win rate, CAGR, max DD, Sharpe."""
    df = fetch_prices(tk)
    if df is None or df.empty or len(df) < slow + 20:
        return {"_error": f"Need {slow+20}+ bars"}
    c = df["Close"].astype(float).copy()
    sma_fast = c.rolling(fast).mean()
    sma_slow = c.rolling(slow).mean()

    # Signal: 1 when fast > slow, 0 otherwise
    signal = (sma_fast > sma_slow).astype(int)
    # Shift 1 to avoid look-ahead
    position = signal.shift(1).fillna(0)
    # Returns
    rets = c.pct_change(fill_method=None).fillna(0)
    strat_rets = rets * position

    # Equity curve
    equity = (1 + strat_rets).cumprod()
    buy_hold = (1 + rets).cumprod()

    total_ret = float((equity.iloc[-1] - 1) * 100)
    buy_hold_ret = float((buy_hold.iloc[-1] - 1) * 100)
    n_days = len(c)
    years = n_days / 252
    cagr = (float(equity.iloc[-1]) ** (1 / years) - 1) * 100 if years > 0 else 0

    # Trade stats
    trades = []
    in_pos = False
    entry_price = 0
    for i in range(len(c)):
        if position.iloc[i] == 1 and not in_pos:
            in_pos = True
            entry_price = c.iloc[i]
        elif position.iloc[i] == 0 and in_pos:
            in_pos = False
            exit_price = c.iloc[i]
            trades.append((exit_price - entry_price) / entry_price * 100)
    if in_pos:
        trades.append((c.iloc[-1] - entry_price) / entry_price * 100)

    win_rate = sum(1 for t in trades if t > 0) / len(trades) * 100 if trades else 0
    avg_win = sum(t for t in trades if t > 0) / max(1, sum(1 for t in trades if t > 0))
    avg_loss = sum(t for t in trades if t < 0) / max(1, sum(1 for t in trades if t < 0))

    # Max drawdown
    cummax = equity.cummax()
    dd = (equity - cummax) / cummax
    max_dd = float(dd.min() * 100)

    # Sharpe (annualized)
    sharpe = float(strat_rets.mean() / strat_rets.std() * np.sqrt(252)) if strat_rets.std() > 0 else 0

    return {
        "Strategy": f"SMA {fast}/{slow} Crossover",
        "Total_Return_%": round(total_ret, 2),
        "Buy_Hold_Return_%": round(buy_hold_ret, 2),
        "Alpha_vs_Buy_Hold_%": round(total_ret - buy_hold_ret, 2),
        "CAGR_%": round(cagr, 2),
        "Max_Drawdown_%": round(max_dd, 2),
        "Sharpe_Ratio": round(sharpe, 2),
        "Num_Trades": len(trades),
        "Win_Rate_%": round(win_rate, 1),
        "Avg_Win_%": round(avg_win, 2) if trades else None,
        "Avg_Loss_%": round(avg_loss, 2) if trades else None,
        "Best_Trade_%": round(max(trades), 2) if trades else None,
        "Worst_Trade_%": round(min(trades), 2) if trades else None,
        "Current_Position": "IN MARKET (LONG)" if position.iloc[-1] == 1 else "CASH (OUT)",
    }


@st.cache_data(ttl=1800, show_spinner=False)
def compute_sector_rotation(tk):
    """Compare stock performance vs sector index."""
    import yfinance as yf
    info = fetch_info(tk)
    sector = info.get("sector", "")
    # Sector index proxies on IDX
    SECTOR_ETF = {
        "Financial Services": "BBCA.JK",
        "Communication Services": "TLKM.JK",
        "Consumer Defensive": "UNVR.JK",
        "Basic Materials": "ANTM.JK",
        "Energy": "ADRO.JK",
        "Consumer Cyclical": "ASII.JK",
        "Industrials": "SMGR.JK",
        "Healthcare": "KLBF.JK",
        "Technology": "GOTO.JK",
        "Real Estate": "BSDE.JK",
        "Utilities": "PGAS.JK",
    }
    proxy = SECTOR_ETF.get(sector)
    if not proxy:
        return {"_error": f"Sector '{sector}' tidak ada proxy"}

    df_s = fetch_prices(tk)
    if df_s is None or df_s.empty:
        return {"_error": "No stock data"}

    try:
        df_p = yf.Ticker(proxy).history(period="1y", auto_adjust=False)
        if df_p.empty:
            return {"_error": f"Proxy {proxy} tidak dapat data"}
    except Exception as e:
        return {"_error": f"Proxy fetch: {e}"}

    results = {"Sector": sector, "Sector_Proxy": proxy}
    for label, days in [("1W", 5), ("1M", 21), ("3M", 63), ("6M", 126), ("1Y", 252)]:
        if len(df_s) >= days + 1 and len(df_p) >= days + 1:
            s_ret = (df_s["Close"].iloc[-1] - df_s["Close"].iloc[-days-1]) / df_s["Close"].iloc[-days-1] * 100
            p_ret = (df_p["Close"].iloc[-1] - df_p["Close"].iloc[-days-1]) / df_p["Close"].iloc[-days-1] * 100
            alpha = s_ret - p_ret
            results[f"{label}_Stock_%"] = round(float(s_ret), 2)
            results[f"{label}_Sector_%"] = round(float(p_ret), 2)
            results[f"{label}_Alpha_%"] = round(float(alpha), 2)
            results[f"{label}_Relative"] = "🟢 OUTPERFORM" if alpha > 0 else "🔴 UNDERPERFORM"

    # Rotation verdict
    alphas = [results.get(f"{l}_Alpha_%") for l in ["1M", "3M", "6M"]]
    alphas = [a for a in alphas if a is not None]
    if alphas:
        avg_a = sum(alphas) / len(alphas)
        results["Avg_Alpha_3M_6M_%"] = round(avg_a, 2)
        if avg_a > 5:
            results["Rotation_Status"] = "🟢 LEADER — saham outperform sektor secara konsisten"
        elif avg_a > -5:
            results["Rotation_Status"] = "🟡 IN LINE — performa sejalan dengan sektor"
        else:
            results["Rotation_Status"] = "🔴 LAGGARD — saham underperform sektor"
    return results


# ===== DIVERGENCE / WYCKOFF / SMC HELPERS =====
@st.cache_data(ttl=600, show_spinner=False)
def compute_divergence(tk):
    from scipy.signal import find_peaks
    df = fetch_prices(tk)
    if df is None or df.empty or len(df) < 60:
        return {"_error": "Need 60+ bars"}
    try:
        import pandas_ta_classic as ta
    except ImportError:
        return {"_error": "Need pandas_ta_classic"}

    c = df["Close"].astype(float)
    v = df["Volume"].astype(float)
    rsi = ta.rsi(c, 14)
    macd_df = ta.macd(c, 12, 26, 9)
    macd_h = macd_df.iloc[:, 2] if macd_df is not None else None
    obv = ta.obv(c, v)

    cv = c.values
    prom = max(float(c.std()) * 0.5, float(c.mean()) * 0.01) if c.std() > 0 else 0.001
    try:
        low_peaks, _ = find_peaks(-cv, distance=10, prominence=prom)
        high_peaks, _ = find_peaks(cv, distance=10, prominence=prom)
    except Exception as e:
        return {"_error": f"find_peaks: {e}"}

    def find_div(price_s, ind_s, peaks_idx, is_bull):
        if ind_s is None or len(peaks_idx) < 2: return None
        p1, p2 = peaks_idx[-2], peaks_idx[-1]
        pv1, pv2 = float(price_s.iloc[p1]), float(price_s.iloc[p2])
        iv1, iv2 = ind_s.iloc[p1], ind_s.iloc[p2]
        if pd.isna(iv1) or pd.isna(iv2): return None
        if is_bull and pv2 < pv1 and iv2 > iv1:
            return {"type": "BULLISH", "str": abs(iv2-iv1)/max(abs(iv1),1e-9)*100,
                    "p1": pv1, "p2": pv2, "i1": float(iv1), "i2": float(iv2),
                    "d1": str(price_s.index[p1].date()), "d2": str(price_s.index[p2].date())}
        if not is_bull and pv2 > pv1 and iv2 < iv1:
            return {"type": "BEARISH", "str": abs(iv2-iv1)/max(abs(iv1),1e-9)*100,
                    "p1": pv1, "p2": pv2, "i1": float(iv1), "i2": float(iv2),
                    "d1": str(price_s.index[p1].date()), "d2": str(price_s.index[p2].date())}
        return None

    results = {}
    n_bull = n_bear = 0
    for name, ind in [("RSI", rsi), ("MACD", macd_h), ("OBV", obv)]:
        bd = find_div(c, ind, low_peaks, True)
        if bd:
            n_bull += 1
            results[f"Bullish_{name}_Divergence"] = f"✅ {bd['type']} (strength {bd['str']:.1f}%)"
            results[f"Bullish_{name}_Detail"] = f"{bd['d1']} → {bd['d2']} | Price {bd['p1']:.0f}→{bd['p2']:.0f} | Ind {bd['i1']:.2f}→{bd['i2']:.2f}"
        else:
            results[f"Bullish_{name}_Divergence"] = "—"
        sd = find_div(c, ind, high_peaks, False)
        if sd:
            n_bear += 1
            results[f"Bearish_{name}_Divergence"] = f"✅ {sd['type']} (strength {sd['str']:.1f}%)"
            results[f"Bearish_{name}_Detail"] = f"{sd['d1']} → {sd['d2']} | Price {sd['p1']:.0f}→{sd['p2']:.0f} | Ind {sd['i1']:.2f}→{sd['i2']:.2f}"
        else:
            results[f"Bearish_{name}_Divergence"] = "—"

    results["Summary_Bullish_Divergences"] = n_bull
    results["Summary_Bearish_Divergences"] = n_bear
    results["Summary_Verdict"] = (
        "🟢 BULLISH REVERSAL SIGNAL — multiple bullish divergences" if n_bull >= 2 and n_bear == 0 else
        "🔴 BEARISH REVERSAL SIGNAL — multiple bearish divergences" if n_bear >= 2 and n_bull == 0 else
        "⚠️ MIXED — divergences both sides" if n_bull >= 1 and n_bear >= 1 else
        "🟡 Single divergence detected" if n_bull + n_bear >= 1 else
        "⚪ No significant divergence"
    )
    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_wyckoff_phase(tk):
    df = fetch_prices(tk)
    if df is None or df.empty or len(df) < 60:
        return {"_error": "Need 60+ bars"}
    c = df["Close"].astype(float)
    h = df["High"].astype(float); l = df["Low"].astype(float); v = df["Volume"].astype(float)
    current = float(c.iloc[-1])

    n = len(df)
    recent_n = min(60, n // 2)
    prior_n = min(140, n - recent_n)
    recent = df.tail(recent_n)
    prior = df.iloc[-(recent_n + prior_n):-recent_n] if prior_n > 10 else recent

    price_chg = (c.iloc[-1] - c.iloc[-recent_n]) / c.iloc[-recent_n] * 100 if c.iloc[-recent_n] > 0 else 0
    recent_vol = float(v.tail(recent_n).mean())
    prior_vol = float(v.iloc[-(recent_n + prior_n):-recent_n].mean()) if prior_n > 10 else recent_vol
    vol_chg = (recent_vol / prior_vol - 1) * 100 if prior_vol > 0 else 0
    recent_range = (float(recent["High"].max()) - float(recent["Low"].min())) / float(recent["Close"].mean()) * 100
    prior_range = (float(prior["High"].max()) - float(prior["Low"].min())) / float(prior["Close"].mean()) * 100 if len(prior) > 10 else recent_range

    try:
        import pandas_ta_classic as ta
        rsi = float(ta.rsi(c, 14).iloc[-1])
    except Exception:
        rsi = 50.0

    results = {
        "Current_Price": round(current, 2),
        "Price_Change_60d_%": round(float(price_chg), 2),
        "Volume_Change_60d_%": round(float(vol_chg), 2),
        "Price_Range_Recent_%": round(float(recent_range), 2),
        "Price_Range_Prior_%": round(float(prior_range), 2),
        "RSI_14": round(rsi, 2),
    }

    if abs(price_chg) < 10 and vol_chg < -20 and rsi < 50 and recent_range < prior_range:
        phase = "🟡 ACCUMULATION — Sideways, low vol, low RSI (building base)"
        action = "Prepare to buy on breakout above range high"
        score = 55
    elif price_chg > 10 and vol_chg > 20 and rsi > 50:
        phase = "🟢 MARKUP — Rising price, rising volume (bull trend)"
        action = "Ride trend, trail stop below SMA20"
        score = 80
    elif abs(price_chg) < 10 and rsi > 60 and recent_range < prior_range:
        phase = "🟠 DISTRIBUTION — Sideways at top, overbought (selling pressure)"
        action = "Consider taking profit / tightening stop"
        score = 35
    elif price_chg < -10 and vol_chg > 0 and rsi < 50:
        phase = "🔴 MARKDOWN — Falling price, rising volume (bear trend)"
        action = "Stay cash, wait for accumulation signs"
        score = 20
    else:
        phase = "⚪ TRANSITIONAL — Mixed signals"
        action = "Wait for clearer phase"
        score = 50

    results["Wyckoff_Phase"] = phase
    results["Recommended_Action"] = action
    results["Phase_Score"] = score
    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_smc(tk):
    df = fetch_prices(tk)
    if df is None or df.empty or len(df) < 50:
        return {"_error": "Need 50+ bars"}
    df = df.tail(100).copy()
    h = df["High"].astype(float).values
    l = df["Low"].astype(float).values
    c = df["Close"].astype(float).values
    o = df["Open"].astype(float).values
    current = c[-1]

    bull_fvg = []; bear_fvg = []
    for i in range(1, len(df) - 1):
        if l[i+1] > h[i-1]:
            filled = bool(l[-5:].min() <= h[i-1]) if len(l) >= 5 else False
            bull_fvg.append({"date": str(df.index[i].date()), "low": float(h[i-1]),
                             "high": float(l[i+1]), "mid": float((h[i-1]+l[i+1])/2), "filled": filled})
        if h[i+1] < l[i-1]:
            filled = bool(h[-5:].max() >= l[i-1]) if len(h) >= 5 else False
            bear_fvg.append({"date": str(df.index[i].date()), "low": float(h[i+1]),
                             "high": float(l[i-1]), "mid": float((h[i+1]+l[i-1])/2), "filled": filled})

    unfilled_bull = [f for f in bull_fvg if not f["filled"]]
    unfilled_bear = [f for f in bear_fvg if not f["filled"]]

    bull_ob = []; bear_ob = []
    for i in range(1, min(20, len(df) - 3)):
        idx = -i - 2
        if c[idx] < o[idx] and c[idx+1] > h[idx] and c[idx+2] > c[idx+1]:
            bull_ob.append({"date": str(df.index[idx].date()), "low": float(l[idx]),
                            "high": float(h[idx]), "strength": float((c[idx+2]-l[idx])/max(l[idx],1e-9)*100)})
        if c[idx] > o[idx] and c[idx+1] < l[idx] and c[idx+2] < c[idx+1]:
            bear_ob.append({"date": str(df.index[idx].date()), "low": float(l[idx]),
                            "high": float(h[idx]), "strength": float((h[idx]-c[idx+2])/max(h[idx],1e-9)*100)})

    results = {
        "Current_Price": round(float(current), 2),
        "Bullish_FVG_Unfilled": len(unfilled_bull),
        "Bearish_FVG_Unfilled": len(unfilled_bear),
        "Bullish_Order_Blocks": len(bull_ob),
        "Bearish_Order_Blocks": len(bear_ob),
    }

    if unfilled_bull:
        near = sorted(unfilled_bull, key=lambda x: abs(x["mid"] - current))[0]
        results["Nearest_Bullish_FVG"] = f"{near['low']:.0f} – {near['high']:.0f} (mid {near['mid']:.0f}) · {near['date']}"
        results["Nearest_Bullish_FVG_Dist_%"] = round((near["mid"]-current)/current*100, 2)
    if unfilled_bear:
        near = sorted(unfilled_bear, key=lambda x: abs(x["mid"] - current))[0]
        results["Nearest_Bearish_FVG"] = f"{near['low']:.0f} – {near['high']:.0f} (mid {near['mid']:.0f}) · {near['date']}"
        results["Nearest_Bearish_FVG_Dist_%"] = round((near["mid"]-current)/current*100, 2)
    if bull_ob:
        n = sorted(bull_ob, key=lambda x: abs(x["high"]-current))[0]
        results["Nearest_Bullish_OB"] = f"{n['low']:.0f} – {n['high']:.0f} (strength {n['strength']:.1f}%) · {n['date']}"
    if bear_ob:
        n = sorted(bear_ob, key=lambda x: abs(x["low"]-current))[0]
        results["Nearest_Bearish_OB"] = f"{n['low']:.0f} – {n['high']:.0f} (strength {n['strength']:.1f}%) · {n['date']}"

    return results


# ===== 8 MORE ADVANCED HELPERS =====
@st.cache_data(ttl=600, show_spinner=False)
def compute_advanced_risk(tk):
    """Treynor, Jensen Alpha, Ulcer, Pain, Martin, K-Ratio, Capture Ratios, Downside Dev."""
    import yfinance as yf
    df = fetch_prices(tk)
    if df is None or df.empty or len(df) < 60:
        return {"_error": "Need 60+ bars"}
    rets = df["Close"].astype(float).pct_change(fill_method=None).dropna()
    if len(rets) < 30: return {"_error": "Not enough returns"}

    ann_ret = rets.mean() * 252
    ann_vol = rets.std() * np.sqrt(252)
    rf = 0.065  # IDX risk-free
    results = {"Annual_Return_%": round(ann_ret*100, 2), "Annual_Vol_%": round(ann_vol*100, 2)}

    # Try IHSG for beta
    beta = None
    alpha = None
    try:
        ihsg = yf.Ticker("^JKSE").history(period="1y", auto_adjust=False)
        if not ihsg.empty:
            ir = ihsg["Close"].pct_change(fill_method=None).dropna()
            common = rets.index.intersection(ir.index)
            if len(common) > 30:
                sr = rets.loc[common]; ir2 = ir.loc[common]
                cov = np.cov(sr, ir2)[0][1]
                var_i = ir2.var()
                beta = cov / var_i if var_i > 0 else None
                if beta is not None:
                    alpha = (sr.mean() - beta * ir2.mean()) * 252
                    results["Beta_IHSG"] = round(float(beta), 3)
                    results["Jensen_Alpha_%"] = round(float(alpha * 100), 2)
    except Exception:
        pass

    # Treynor = (return - rf) / beta
    if beta and beta != 0:
        results["Treynor_Ratio"] = round((ann_ret - rf) / beta, 3)

    # Downside deviation
    neg = rets[rets < 0]
    dd_ann = neg.std() * np.sqrt(252) if len(neg) > 0 else 0
    results["Downside_Dev_%"] = round(float(dd_ann * 100), 2)

    # Sortino
    if dd_ann > 0:
        results["Sortino"] = round((ann_ret - rf) / dd_ann, 2)

    # Ulcer Index (RMS of drawdowns)
    cummax = df["Close"].astype(float).cummax()
    dd_pct = ((df["Close"].astype(float) - cummax) / cummax) * 100
    ulcer = float(np.sqrt((dd_pct ** 2).mean()))
    results["Ulcer_Index"] = round(ulcer, 2)

    # Martin Ratio = (return - rf) / Ulcer
    if ulcer > 0:
        results["Martin_Ratio"] = round((ann_ret - rf) / (ulcer / 100), 3)

    # Pain Index = mean of drawdowns
    pain = float(abs(dd_pct.mean()))
    results["Pain_Index"] = round(pain, 2)
    if pain > 0:
        results["Pain_Ratio"] = round((ann_ret - rf) / (pain / 100), 3)

    # K-Ratio (equity curve smoothness)
    equity = (1 + rets).cumprod()
    x = np.arange(len(equity))
    try:
        slope, intercept = np.polyfit(x, equity, 1)
        residuals = equity - (slope * x + intercept)
        se = np.sqrt(np.sum(residuals ** 2) / (len(equity) - 2))
        k_ratio = slope / se if se > 0 else 0
        results["K_Ratio"] = round(float(k_ratio), 3)
    except Exception:
        pass

    # Capture ratios (vs IHSG)
    try:
        ihsg = yf.Ticker("^JKSE").history(period="1y", auto_adjust=False)
        if not ihsg.empty:
            ir = ihsg["Close"].pct_change(fill_method=None).dropna()
            common = rets.index.intersection(ir.index)
            if len(common) > 30:
                sr = rets.loc[common]; ir2 = ir.loc[common]
                up = ir2 > 0; down = ir2 < 0
                if up.sum() > 0:
                    up_capture = (sr[up].mean() / ir2[up].mean()) * 100 if ir2[up].mean() != 0 else None
                    results["Up_Capture_%"] = round(float(up_capture), 2) if up_capture else None
                if down.sum() > 0:
                    dn_capture = (sr[down].mean() / ir2[down].mean()) * 100 if ir2[down].mean() != 0 else None
                    results["Down_Capture_%"] = round(float(dn_capture), 2) if dn_capture else None
                if results.get("Up_Capture_%") and results.get("Down_Capture_%"):
                    results["Capture_Ratio"] = round(results["Up_Capture_%"] / abs(results["Down_Capture_%"]), 2)
                    results["Capture_Verdict"] = "🟢 Strong" if results["Capture_Ratio"] > 1.2 else "🟡 Balanced" if results["Capture_Ratio"] > 0.8 else "🔴 Weak"
    except Exception:
        pass

    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_monte_carlo(tk, n_sims=1000, horizon=30):
    """Monte Carlo forward price simulation with bootstrap."""
    df = fetch_prices(tk)
    if df is None or df.empty or len(df) < 60:
        return {"_error": "Need 60+ bars"}
    rets = df["Close"].astype(float).pct_change(fill_method=None).dropna()
    if len(rets) < 30: return {"_error": "Not enough returns"}

    current = float(df["Close"].iloc[-1])
    mu = rets.mean()
    sigma = rets.std()

    # Bootstrap: sample returns with replacement
    rng = np.random.default_rng(42)
    sim_rets = rng.choice(rets.values, size=(n_sims, horizon), replace=True)
    sim_prices = current * np.cumprod(1 + sim_rets, axis=1)
    final_prices = sim_prices[:, -1]

    results = {
        "Current_Price": round(current, 2),
        "Simulations": n_sims,
        "Horizon_Days": horizon,
        "Expected_Price": round(float(final_prices.mean()), 2),
        "Median_Price": round(float(np.median(final_prices)), 2),
        "P5_Price": round(float(np.percentile(final_prices, 5)), 2),
        "P25_Price": round(float(np.percentile(final_prices, 25)), 2),
        "P75_Price": round(float(np.percentile(final_prices, 75)), 2),
        "P95_Price": round(float(np.percentile(final_prices, 95)), 2),
        "VaR_95_%": round(float((np.percentile(final_prices, 5) - current) / current * 100), 2),
        "CVaR_95_%": round(float((final_prices[final_prices <= np.percentile(final_prices, 5)].mean() - current) / current * 100), 2),
        "Prob_Profit_%": round(float((final_prices > current).mean() * 100), 2),
        "Prob_10pct_Up_%": round(float((final_prices > current * 1.10).mean() * 100), 2),
        "Prob_10pct_Down_%": round(float((final_prices < current * 0.90).mean() * 100), 2),
        "Expected_Return_%": round(float((final_prices.mean() - current) / current * 100), 2),
    }
    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_kelly_criterion(tk):
    """Kelly Criterion for optimal position sizing."""
    df = fetch_prices(tk)
    if df is None or df.empty or len(df) < 60:
        return {"_error": "Need 60+ bars"}
    rets = df["Close"].astype(float).pct_change(fill_method=None).dropna()
    wins = rets[rets > 0]
    losses = rets[rets < 0]
    if len(wins) == 0 or len(losses) == 0:
        return {"_error": "Not enough wins/losses"}

    win_rate = len(wins) / len(rets)
    avg_win = wins.mean()
    avg_loss = abs(losses.mean())
    if avg_loss == 0: return {"_error": "avg_loss zero"}

    win_loss_ratio = avg_win / avg_loss
    kelly = win_rate - (1 - win_rate) / win_loss_ratio
    half_kelly = kelly / 2
    quarter_kelly = kelly / 4

    # Risk of ruin (approximate)
    # Simplified: probability of losing entire bankroll if betting Kelly
    p = win_rate
    q = 1 - p
    b = win_loss_ratio

    results = {
        "Total_Returns_Count": len(rets),
        "Win_Rate_%": round(win_rate * 100, 2),
        "Win_Count": len(wins),
        "Loss_Count": len(losses),
        "Avg_Win_%": round(avg_win * 100, 2),
        "Avg_Loss_%": round(avg_loss * 100, 2),
        "Win_Loss_Ratio": round(win_loss_ratio, 2),
        "Kelly_%": round(kelly * 100, 2),
        "Half_Kelly_%": round(half_kelly * 100, 2),
        "Quarter_Kelly_%": round(quarter_kelly * 100, 2),
    }
    if kelly < 0:
        results["Recommendation"] = "🔴 NEGATIVE KELLY — do NOT trade (edge is negative)"
    elif kelly < 0.05:
        results["Recommendation"] = "🟡 Very small edge — minimal position (≤5%)"
    elif kelly < 0.15:
        results["Recommendation"] = "🟢 Modest edge — quarter-Kelly recommended"
    elif kelly < 0.30:
        results["Recommendation"] = "🟢 Good edge — half-Kelly recommended"
    else:
        results["Recommendation"] = "⚠️ Very high Kelly — market may be noisy, use half-Kelly"

    # Expected growth rate
    if kelly > 0:
        growth = p * np.log(1 + b * kelly) + q * np.log(1 - kelly)
        results["Expected_Growth_Rate_%"] = round(float(growth * 252 * 100), 2)
    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_volatility_cone(tk):
    """Volatility term structure + cone percentiles."""
    df = fetch_prices(tk)
    if df is None or df.empty or len(df) < 120:
        return {"_error": "Need 120+ bars"}
    c = df["Close"].astype(float)
    rets = c.pct_change(fill_method=None).dropna()
    results = {"Current_Vol_20d_%": round(float(rets.tail(20).std() * np.sqrt(252) * 100), 2)}

    for window in [5, 10, 20, 30, 60, 90]:
        if len(rets) >= window:
            rv = rets.tail(window).std() * np.sqrt(252) * 100
            # Historical percentile
            rolling = rets.rolling(window).std() * np.sqrt(252) * 100
            rolling = rolling.dropna()
            if len(rolling) > 10:
                pct = (rolling < rv).mean() * 100
                p25 = rolling.quantile(0.25)
                p50 = rolling.quantile(0.50)
                p75 = rolling.quantile(0.75)
                p95 = rolling.quantile(0.95)
                results[f"Vol_{window}d_%"] = round(float(rv), 2)
                results[f"Vol_{window}d_Percentile"] = round(float(pct), 1)
                results[f"Vol_{window}d_P25"] = round(float(p25), 2)
                results[f"Vol_{window}d_P50"] = round(float(p50), 2)
                results[f"Vol_{window}d_P75"] = round(float(p75), 2)
                results[f"Vol_{window}d_P95"] = round(float(p95), 2)
    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_autocorr_variance(tk):
    """Autocorrelation + Variance Ratio Test — random walk vs trending."""
    df = fetch_prices(tk)
    if df is None or df.empty or len(df) < 100:
        return {"_error": "Need 100+ bars"}
    rets = df["Close"].astype(float).pct_change(fill_method=None).dropna()
    if len(rets) < 60: return {"_error": "Not enough returns"}

    results = {}
    # Autocorrelation at lags
    for lag in [1, 2, 5, 10, 20]:
        try:
            ac = rets.autocorr(lag=lag)
            results[f"Autocorr_Lag_{lag}"] = round(float(ac), 4) if not pd.isna(ac) else None
        except Exception:
            pass

    # Variance Ratio Test (Lo & MacKinlay)
    # VR(q) = Var(q-period return) / (q × Var(1-period return))
    # If VR > 1: trending; VR < 1: mean reverting; VR = 1: random walk
    var_1 = rets.var()
    if var_1 > 0:
        for q in [2, 5, 10, 20]:
            if len(rets) > q * 2:
                q_rets = rets.rolling(q).sum().dropna()
                var_q = q_rets.var()
                vr = var_q / (q * var_1) if var_1 > 0 else 0
                results[f"VR_{q}"] = round(float(vr), 3)

        # Z-stat for VR(5)
        if "VR_5" in results:
            vr5 = results["VR_5"]
            n = len(rets)
            # Approximate z-stat
            var_diff = 2 * (2 * 5 - 1) * (5 - 1) / (3 * 5 * n) if n > 0 else 0
            z_stat = (vr5 - 1) / np.sqrt(var_diff) if var_diff > 0 else 0
            results["VR_5_Z_Stat"] = round(float(z_stat), 2)
            if abs(z_stat) > 1.96:
                if vr5 > 1:
                    results["VR_5_Verdict"] = "🟢 TRENDING (Variance Ratio > 1, significant)"
                else:
                    results["VR_5_Verdict"] = "🟡 MEAN REVERTING (Variance Ratio < 1)"
            else:
                results["VR_5_Verdict"] = "⚪ Random walk (Variance Ratio ≈ 1)"

    # Hurst Exponent (R/S method)
    try:
        n_vals = [10, 20, 40, 80]
        rs_vals = []
        for n in n_vals:
            if len(rets) < n:
                continue
            segments = len(rets) // n
            rs_avg = []
            for i in range(segments):
                seg = rets.iloc[i*n:(i+1)*n].values
                mean = seg.mean()
                dev = seg - mean
                y = np.cumsum(dev)
                R = y.max() - y.min()
                S = seg.std()
                if S > 0:
                    rs_avg.append(R / S)
            if rs_avg:
                rs_vals.append((n, np.mean(rs_avg)))
        if len(rs_vals) >= 3:
            log_n = np.log([x[0] for x in rs_vals])
            log_rs = np.log([x[1] for x in rs_vals])
            H, _ = np.polyfit(log_n, log_rs, 1)
            results["Hurst_Exponent"] = round(float(H), 3)
            if H > 0.55:
                results["Hurst_Verdict"] = f"🟢 TRENDING (H={H:.2f} > 0.5) — momentum works"
            elif H < 0.45:
                results["Hurst_Verdict"] = f"🟡 MEAN REVERTING (H={H:.2f} < 0.5) — range trades work"
            else:
                results["Hurst_Verdict"] = f"⚪ RANDOM WALK (H={H:.2f} ≈ 0.5)"
    except Exception:
        pass
    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_renko_pnf(tk):
    """Renko bricks + Point & Figure — trend clarity."""
    df = fetch_prices(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": "Need 30+ bars"}
    c = df["Close"].astype(float).values
    h = df["High"].astype(float).values
    l = df["Low"].astype(float).values
    current = float(c[-1])

    # Renko brick size = ATR(14) rounded
    try:
        import pandas_ta_classic as ta
        brick = float(ta.atr(df["High"], df["Low"], df["Close"], length=14).iloc[-1])
    except Exception:
        brick = current * 0.02
    brick = max(brick, 0.01)

    # Build Renko bricks
    bricks = []
    if len(c) > 0:
        start = c[0]
        up_ref = np.floor(start / brick) * brick + brick
        dn_ref = np.floor(start / brick) * brick
        trend = None
        for i in range(1, len(c)):
            price = c[i]
            if trend is None or trend == "up":
                while price >= up_ref:
                    bricks.append({"price": float(up_ref), "dir": "up"})
                    trend = "up"
                    dn_ref = up_ref - brick
                    up_ref = up_ref + brick
            if trend is None or trend == "down":
                while price <= dn_ref:
                    bricks.append({"price": float(dn_ref), "dir": "down"})
                    trend = "down"
                    up_ref = dn_ref + brick
                    dn_ref = dn_ref - brick

    # Recent trend
    last_bricks = bricks[-10:] if bricks else []
    up_count = sum(1 for b in last_bricks if b["dir"] == "up")
    dn_count = sum(1 for b in last_bricks if b["dir"] == "down")

    results = {
        "Current_Price": round(current, 2),
        "Brick_Size_ATR14": round(brick, 2),
        "Total_Bricks": len(bricks),
        "Last_10_Up_Bricks": up_count,
        "Last_10_Down_Bricks": dn_count,
    }
    if last_bricks:
        results["Last_Brick_Price"] = round(last_bricks[-1]["price"], 2)
        results["Last_Brick_Direction"] = "🟢 UP" if last_bricks[-1]["dir"] == "up" else "🔴 DOWN"
        results["Renko_Trend"] = "🟢 UPTREND" if up_count > dn_count else "🔴 DOWNTREND" if dn_count > up_count else "⚪ Sideways"

    # Consecutive same-direction bricks (strong trend)
    if last_bricks:
        streak = 0
        last_dir = last_bricks[-1]["dir"]
        for b in reversed(last_bricks):
            if b["dir"] == last_dir: streak += 1
            else: break
        results["Consecutive_Bricks"] = streak
        results["Trend_Strength"] = "🟢 Very strong" if streak >= 5 else "🟡 Strong" if streak >= 3 else "⚪ Weak"

    # Point & Figure (simple)
    box_size = brick
    reversal = 3
    try:
        columns = []
        cur_col = {"high": float(h[0]), "low": float(l[0]), "dir": "X"}
        for i in range(1, len(c)):
            p = c[i]
            if cur_col["dir"] == "X":
                if p > cur_col["high"]:
                    new_h = cur_col["high"]
                    while new_h + box_size <= p:
                        new_h += box_size
                    cur_col["high"] = new_h
                elif p < cur_col["high"] - (reversal * box_size):
                    columns.append(cur_col)
                    cur_col = {"high": cur_col["high"] - box_size, "low": p, "dir": "O"}
            else:
                if p < cur_col["low"]:
                    new_l = cur_col["low"]
                    while new_l - box_size >= p:
                        new_l -= box_size
                    cur_col["low"] = new_l
                elif p > cur_col["low"] + (reversal * box_size):
                    columns.append(cur_col)
                    cur_col = {"high": p, "low": cur_col["low"] + box_size, "dir": "X"}
        columns.append(cur_col)
        results["P&F_Columns"] = len(columns)
        if columns:
            results["P&F_Last_Dir"] = "🟢 X (Up)" if columns[-1]["dir"] == "X" else "🔴 O (Down)"
            results["P&F_Last_High"] = round(columns[-1]["high"], 2)
            results["P&F_Last_Low"] = round(columns[-1]["low"], 2)
    except Exception:
        pass
    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_efficiency_linreg(tk):
    """Kaufman Efficiency Ratio + Linear Regression Slope/R²."""
    df = fetch_prices(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": "Need 30+ bars"}
    c = df["Close"].astype(float)
    results = {"Current_Price": round(float(c.iloc[-1]), 2)}

    # Kaufman Efficiency Ratio (10-period)
    for period in [10, 20]:
        if len(c) >= period + 1:
            change = abs(c.iloc[-1] - c.iloc[-period - 1])
            volatility = c.diff().abs().tail(period).sum()
            er = change / volatility if volatility > 0 else 0
            results[f"Kaufman_ER_{period}"] = round(float(er), 3)
            results[f"ER_{period}_Verdict"] = (
                "🟢 STRONG TREND" if er > 0.5 else
                "🟡 Moderate trend" if er > 0.3 else
                "🔴 Choppy/Ranging" if er > 0.15 else
                "🔴 Very choppy"
            )

    # Linear regression on last 60 days
    period = min(60, len(c))
    y = c.tail(period).values
    x = np.arange(period)
    try:
        slope, intercept = np.polyfit(x, y, 1)
        y_pred = slope * x + intercept
        ss_res = np.sum((y - y_pred) ** 2)
        ss_tot = np.sum((y - y.mean()) ** 2)
        r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
        results["LinReg_Slope_per_day"] = round(float(slope), 2)
        results["LinReg_Slope_%_per_day"] = round(float(slope / y.mean() * 100), 3)
        results["LinReg_R2"] = round(float(r2), 3)
        results["LinReg_Interpretation"] = (
            "🟢 Very strong trend" if r2 > 0.8 and slope > 0 else
            "🟢 Strong uptrend" if r2 > 0.6 and slope > 0 else
            "🔴 Strong downtrend" if r2 > 0.6 and slope < 0 else
            "🟡 Weak trend" if r2 > 0.3 else
            "🔴 No clear trend (noisy)"
        )
        # Forecast next 10 days
        forecast_price = slope * (period + 10) + intercept
        results["Forecast_10d"] = round(float(forecast_price), 2)
        results["Forecast_10d_%"] = round(float((forecast_price - c.iloc[-1]) / c.iloc[-1] * 100), 2)
    except Exception as e:
        results["_errors"] = [str(e)[:60]]
    return results


@st.cache_data(ttl=600, show_spinner=False)
def compute_fib_extensions(tk):
    """Fibonacci extensions for target prices (127.2%, 161.8%, 261.8%)."""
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
    if diff <= 0: return {"_error": "Invalid range"}
    current = float(df["Close"].iloc[-1])

    results = {
        "Swing_High": round(swing_high, 2),
        "Swing_Low": round(swing_low, 2),
        "Swing_High_Date": str(swing_high_dt.date()),
        "Swing_Low_Date": str(swing_low_dt.date()),
        "Direction": "Uptrend (extensions UP from retracement)" if is_uptrend else "Downtrend (extensions DOWN from retracement)",
        "Current_Price": round(current, 2),
        "Range": round(diff, 2),
    }

    # If uptrend: retracement from high to low → extensions from low
    # Extension targets calculated from the 100% retracement level
    if is_uptrend:
        # Retracement levels: high - level × diff
        # Extensions: high + (level-1) × diff (if level > 1)
        for level in [1.272, 1.618, 2.0, 2.618, 3.0]:
            ext_price = swing_low + level * diff
            results[f"Extension_{level:.3f}"] = round(ext_price, 2)
            results[f"Extension_{level:.3f}_Upside_%"] = round((ext_price - current) / current * 100, 2)
        results["Primary_Target"] = round(swing_low + 1.618 * diff, 2)
        results["Secondary_Target"] = round(swing_low + 2.0 * diff, 2)
    else:
        # Downtrend: extensions down from high
        for level in [1.272, 1.618, 2.0, 2.618, 3.0]:
            ext_price = swing_high - level * diff
            results[f"Extension_{level:.3f}"] = round(ext_price, 2)
            results[f"Extension_{level:.3f}_Downside_%"] = round((ext_price - current) / current * 100, 2)
        results["Primary_Target"] = round(swing_high - 1.618 * diff, 2)
        results["Secondary_Target"] = round(swing_high - 2.0 * diff, 2)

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

m = st.columns(7)  # UI_SCORES_V2
m[0].metric("💰 Harga", f"Rp {last:,.0f}", f"{chg:+.2f}%")
m[1].metric("🎯 TOTAL SKOR", f"{scores['total']}/100",
            help="Weighted: Teknikal 35% · Fundamental 30% · Bandar 15% · Sentiment 10% · Screener 10%")
m[2].metric("📊 TA", f"{ta_count}",
            help="Jumlah indikator teknikal yang dihitung")
m[3].metric("🕯️ CDL", f"{cdl_count}",
            help="Jumlah candlestick patterns yang dideteksi")
m[4].metric("🎯 Screener", f"{screener_pass}/{screener_total}",
            help="Item screener lolos / total")
m[5].metric("💰 Fund", f"{scores['fundamental']}/100",
            help=f"Skor fundamental (0-100). Berdasarkan {fund_count} indikator fundamental.")
m[6].metric("🕵️ Bandar", f"{scores['bandar']}/100",
            help=f"Skor bandar (0-100). Berdasarkan {bandar_count} indikator bandar.")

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



# ===== KONSOLIDASI TAB (dropdown grup + tab) =====
TAB_LABELS = ['📊 TA (ALL)', '🕯️ Candlestick', '🎯 Screener 74', '💰 Fundamental', '🕵️ Bandarmology', '📰 Sentiment', '⚠️ Risk', '🌐 Context', '📐 Pivot/SR', '📋 SEMUA (ALL)', '🕵️ Bandar & Flow (Stockbit)', '📊 540 QOHLCV', '🕯️ Tulip CDL', '📈 QuantStats', '📊 TA-Lib 150', '📊 Finta 80', '📊 StockStats', '🕵️ AI-Saham (IDX Pro)', '💰 Financial Ratios (136+)', '💸 Valuation Extended (7 Models)', '📈 Chart Patterns', '🔊 Volume Profile', '🌐 Relative Strength', '📊 Market Breadth', '🕵️ Insider & Ownership', '📅 Calendar & Actions', '📊 Analyst & Estimates', '📄 Financial Statements', '📅 Seasonality', '🔗 Correlation Matrix', '📐 Fibonacci', '📏 S/R Clusters', '📊 Multi-Timeframe', '👥 Peer Comparison', '🌊 Market Regime', '💰 Dividend Extended', '⚖️ Relative Valuation', '📈 Trend Alignment', '🎯 Trade Setup', '📊 Backtest Quick', '📊 Sector Rotation', '📉 Divergence', '🌊 Wyckoff Phase', '💎 Smart Money Concepts', '📊 Advanced Risk Metrics', '🎲 Monte Carlo', '🎯 Kelly Criterion', '📈 Volatility Cone', '📉 Autocorrelation + VR Test', '🧱 Renko & P&F', '⚡ Efficiency Ratio + LinReg', '📐 Fibonacci Extensions']
TAB_GROUPS = {'📊 Technical': [0, 1, 11, 14, 15, 16, 22, 49, 51], '🕵️ Bandar & Flow': [4, 10, 21, 23, 24], '💰 Fundamental & Valuation': [3, 18, 19, 27, 35, 36], '📊 Multi-Frame & Peer': [32, 33, 34, 37], '📅 Patterns & Context': [20, 25, 28, 29, 30, 31], '📰 Analyst & Sentiment': [5, 26], '🎯 Screener & Risk': [2, 6, 7, 8, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 50], '🕵️ AI & Misc': [12, 13, 17], '📋 All-in-One': [9]}

_c1, _c2 = st.columns([1, 2])
with _c1:
    _selected_group = st.selectbox("📂 Grup Indikator:", list(TAB_GROUPS.keys()), key="an_group")
with _c2:
    _members = TAB_GROUPS[_selected_group]
    _member_labels = [TAB_LABELS[i] for i in _members]
    _selected_label = st.selectbox("📊 Tab:", _member_labels, key="an_tab")
    _selected_idx = TAB_LABELS.index(_selected_label)

st.caption(f"💡 {len(TAB_LABELS)} total tab · {len(TAB_GROUPS)} grup · dipilih: **{_selected_label}**")



if _selected_idx == 0:
    st.subheader("📊 Semua Indikator Teknikal (pandas_ta catalog)")
    if ta_all and "_error" in ta_all:
        st.error(ta_all["_error"])
    else:
        render_all(ta_all or {}, include_nan=show_nan, height=700)
    st.caption("💡 NaN ditampilkan dengan marker ⚠️ NaN")

if _selected_idx == 1:
    st.subheader("🕯️ Candlestick Patterns (~60 patterns)")
    render_all(cdl_all or {}, include_nan=show_nan, height=600)

if _selected_idx == 2:
    st.subheader("🎯 Super Screener 74 (extended)")
    if screener:
        df_sc = pd.DataFrame(screener)
        f_opt = st.radio("Filter:", ["Semua", "✅ Lulus", "❌ Gagal", "🔒 Manual", "⚠️ Belum"], horizontal=True, key="sc_filter")
        if f_opt == "✅ Lulus": df_sc = df_sc[df_sc["Lulus"] == "✅"]
        elif f_opt == "❌ Gagal": df_sc = df_sc[df_sc["Lulus"] == "❌"]
        elif f_opt == "🔒 Manual": df_sc = df_sc[df_sc["Lulus"] == "🔒"]
        elif f_opt == "⚠️ Belum": df_sc = df_sc[df_sc["Lulus"] == "⚠️"]
        st.dataframe(df_sc, width="stretch", height=500)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("✅ Lulus", sum(1 for r in screener if r["Lulus"] == "✅"))
        c2.metric("❌ Gagal", sum(1 for r in screener if r["Lulus"] == "❌"))
        c3.metric("🔒 Manual", sum(1 for r in screener if r["Lulus"] == "🔒"))
        c4.metric("⚠️ Belum", sum(1 for r in screener if r["Lulus"] == "⚠️"))
    else:
        st.warning("Screener tidak dapat dievaluasi.")

if _selected_idx == 3:
    st.subheader("💰 Fundamental (Extended — PEG, EV/EBITDA, DCF, FCF Yield, Graham)")
    render_all(fund_ext or {}, include_nan=show_nan, height=700)

if _selected_idx == 4:
    st.subheader("🕵️ Bandarmology (dari DB)")
    if bandar: render_all(bandar, include_nan=show_nan, height=500)
    else: st.warning("Data bandarmology tidak ada. Import via 99_📥_Import_Data.")

if _selected_idx == 5:
    st.subheader("📰 Sentiment")
    render_all(sentiment, include_nan=show_nan)
    if news:
        st.markdown("**Berita terbaru:**")
        for n in news[:10]:
            st.markdown(f"- **{n.get('title', '?')}** · {n.get('publisher', '')}")

if _selected_idx == 6:
    st.subheader("⚠️ Risk (Extended — Sortino, Calmar, VaR, CVaR, Beta, Alpha, Info Ratio)")
    risk_only = {k: v for k, v in (stat_risk or {}).items() if k.startswith("RISK.")}
    render_all(risk_only, include_nan=show_nan, height=500)

if _selected_idx == 7:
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

if _selected_idx == 8:
    st.subheader("📐 Pivot Points & Support/Resistance")
    pivot_only = {k: v for k, v in (pivot_sr or {}).items() if k.startswith("PIVOT.") or k.startswith("SR.")}
    render_all(pivot_only, include_nan=show_nan, height=500)

if _selected_idx == 9:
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

if _selected_idx == 10:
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
            st.plotly_chart(fig1, width="stretch")
            
            fig2 = go.Figure()
            fig2.add_trace(go.Scatter(x=ddf.index, y=ddf["bandar_value_cum"], mode="lines", name="Bandar Value"))
            fig2.add_trace(go.Scatter(x=ddf.index, y=ddf["bandar_value_ma10"], mode="lines", name="MA10", line=dict(dash="dash")))
            fig2.update_layout(title="Bandar Value (Kumulatif Nilai Top 3 Broker)", height=350, template="plotly_dark")
            st.plotly_chart(fig2, width="stretch")
            
            colors = ["#00c853" if v >= 0 else "#ff5252" for v in ddf["bandar_volume_net"]]
            fig3 = go.Figure(go.Bar(x=ddf.index, y=ddf["bandar_volume_net"], marker_color=colors))
            fig3.update_layout(title="Bandar Volume (Net Volume Top 3 Broker)", height=350, template="plotly_dark")
            st.plotly_chart(fig3, width="stretch")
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
            st.plotly_chart(fig4, width="stretch")
        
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
            st.plotly_chart(fig5, width="stretch")
        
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
                st.plotly_chart(fig6, width="stretch")
        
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
                st.plotly_chart(fig7, width="stretch")
        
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

if _selected_idx == 11:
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

if _selected_idx == 12:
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

if _selected_idx == 13:
    st.subheader("📈 QuantStats — Risk & Performance Metrics")
    st.caption("Sharpe, Sortino, Calmar, VaR, CVaR, Info Ratio, Skew, Kurtosis, dll")
    with st.spinner("Menghitung quantstats..."):
        qstats = compute_quantstats(tk_jk)
    if "_error" in qstats:
        st.error(qstats["_error"])
    else:
        qs_clean = {k: v for k, v in qstats.items() if not k.startswith("_")}
        render_all(qs_clean, include_nan=True, height=600)

if _selected_idx == 14:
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

if _selected_idx == 15:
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

if _selected_idx == 16:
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

if _selected_idx == 14:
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

if _selected_idx == 15:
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

if _selected_idx == 16:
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

if _selected_idx == 17:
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
                st.dataframe(pd.DataFrame(acc), width="stretch", height=400)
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


if _selected_idx == 18:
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


if _selected_idx == 19:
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


if _selected_idx == 20:
    st.subheader("📈 Chart Patterns Detection")
    st.caption("Head & Shoulders · Double Top/Bottom · Triangle · Flag · Cup & Handle · Wedge (via scipy.signal)")
    with st.spinner("Mendeteksi chart patterns..."):
        cp = compute_chart_patterns(tk_jk)
    if "_error" in cp: st.error(cp["_error"])
    else: render_all(cp, include_nan=True, height=400)

if _selected_idx == 21:
    st.subheader("🔊 Volume Profile")
    st.caption("POC (Point of Control) · VAH · VAL · HVN — level harga dengan volume tertinggi")
    with st.spinner("Menghitung volume profile..."):
        vp = compute_volume_profile(tk_jk)
    if "_error" in vp: st.error(vp["_error"])
    else: render_all(vp, include_nan=True, height=400)

if _selected_idx == 22:
    st.subheader("🌐 Relative Strength vs IHSG")
    st.caption("Alpha vs IHSG 1W/1M/3M/6M/1Y · RS rating proxy")
    with st.spinner("Menghitung relative strength..."):
        rs = compute_relative_strength(tk_jk)
    if "_error" in rs: st.error(rs["_error"])
    else: render_all(rs, include_nan=True, height=500)

if _selected_idx == 23:
    st.subheader("📊 Market Breadth")
    st.caption("Advance/Decline · % saham di atas MA20 & MA50 (dari DB ~900 ticker)")
    with st.spinner("Menghitung market breadth (30-60 detik)..."):
        mb = compute_market_breadth()
    if "_error" in mb: st.error(mb["_error"])
    else: render_all(mb, include_nan=True, height=300)

if _selected_idx == 24:
    st.subheader("🕵️ Insider & Ownership")
    st.caption("Insider transactions · Institutional holders · Major holders")
    with st.spinner("Mengambil insider & ownership..."):
        ins = compute_insider_ownership(tk_jk)
    if "_error" in ins: st.info(ins["_error"])
    else: render_all(ins, include_nan=True, height=500)

if _selected_idx == 25:
    st.subheader("📅 Calendar & Corporate Actions")
    st.caption("Earnings calendar · Dividend history · Splits")
    with st.spinner("Mengambil calendar..."):
        cal = compute_calendar_actions(tk_jk)
    if "_error" in cal: st.info(cal["_error"])
    else: render_all(cal, include_nan=True, height=500)



if _selected_idx == 26:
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

if _selected_idx == 27:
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
                    st.dataframe(df_show.head(30), width="stretch", height=400)
                    shown += 1
            except Exception as e:
                st.warning(f"Display error: {e}")
    if shown == 0:
        st.info("Financial statements tidak tersedia untuk ticker ini.")
    if fs.get("_errors"):
        with st.expander("⚠️ Error detail"):
            for e in fs["_errors"]: st.text(e)

if _selected_idx == 28:
    st.subheader("📅 Seasonality Analysis")
    st.caption("Rata-rata return per bulan (5 tahun) · Win rate per bulan")
    with st.spinner("Menghitung seasonality..."):
        seas = compute_seasonality(tk_jk)
    if "_error" in seas: st.error(seas["_error"])
    else: render_all(seas, include_nan=True, height=500)

if _selected_idx == 29:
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

if _selected_idx == 30:
    st.subheader("📐 Fibonacci Retracement")
    st.caption("Auto-detect swing high/low · Retracement levels 23.6%–161.8%")
    with st.spinner("Menghitung Fibonacci levels..."):
        fib = compute_fibonacci(tk_jk)
    if "_error" in fib: st.error(fib["_error"])
    else: render_all(fib, include_nan=True, height=500)

if _selected_idx == 31:
    st.subheader("📏 Support/Resistance Clusters")
    st.caption("Level dengan multiple touches · 1.5% tolerance · 2% prominence")
    with st.spinner("Menghitung S/R clusters..."):
        sr = compute_sr_clusters(tk_jk)
    if "_error" in sr: st.error(sr["_error"])
    else: render_all(sr, include_nan=True, height=400)



if _selected_idx == 32:
    st.subheader("📊 Multi-Timeframe Analysis")
    st.caption("Daily · Weekly · Monthly — RSI, MACD, SMA, ADX, Trend per timeframe")
    with st.spinner("Menghitung multi-timeframe..."):
        mtf = compute_multi_timeframe(tk_jk)
    if "_error" in mtf: st.error(mtf["_error"])
    else: render_all(mtf, include_nan=True, height=500)

if _selected_idx == 33:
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
            st.dataframe(pd.DataFrame(peer["Peer_Table"]), width="stretch", height=400)
        peer_clean = {k: v for k, v in peer.items() if not k.startswith("_") and k != "Peer_Table" and not isinstance(v, list)}
        render_all(peer_clean, include_nan=True, height=200)

if _selected_idx == 34:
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

if _selected_idx == 35:
    st.subheader("💰 Dividend Extended Analysis")
    st.caption("History · Growth CAGR · Sustainability · Payout Ratio · Consecutive years")
    with st.spinner("Menganalisis dividen..."):
        div = compute_dividend_extended(tk_jk)
    if "_error" in div: st.info(div["_error"])
    else: render_all(div, include_nan=True, height=500)

if _selected_idx == 36:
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

if _selected_idx == 37:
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



if _selected_idx == 38:
    st.subheader("🎯 Trade Setup — Entry / Stop Loss / Take Profit")
    st.caption("ATR-based · S/R levels · Position sizing · R:R ratio · long/short plan")
    with st.spinner("Menghitung trade setup..."):
        ts = compute_trade_setup(tk_jk)
    if "_error" in ts:
        st.error(ts["_error"])
    else:
        setup = ts.get("Setup_Type", "")
        if "LONG" in setup:
            st.success(setup)
        elif "SHORT" in setup or "AVOID" in setup:
            st.error(setup)
        else:
            st.info(setup)
        render_all(ts, include_nan=True, height=600)

if _selected_idx == 39:
    st.subheader("📊 Backtest Quick — MA Crossover")
    st.caption("Win rate · CAGR · Sharpe · Max DD · buy & hold comparison")
    col1, col2 = st.columns(2)
    with col1:
        fast_ma = st.number_input("Fast MA:", min_value=5, max_value=50, value=20, key="bt_fast")
    with col2:
        slow_ma = st.number_input("Slow MA:", min_value=20, max_value=200, value=50, key="bt_slow")
    with st.spinner("Menjalankan backtest..."):
        bt = compute_backtest_quick(tk_jk, fast_ma, slow_ma)
    if "_error" in bt:
        st.error(bt["_error"])
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("📈 Total Return", f"{bt.get('Total_Return_%', 0):+.2f}%")
        c2.metric("📊 Buy & Hold", f"{bt.get('Buy_Hold_Return_%', 0):+.2f}%")
        c3.metric("⚡ Alpha", f"{bt.get('Alpha_vs_Buy_Hold_%', 0):+.2f}%")
        c4.metric("🎯 Win Rate", f"{bt.get('Win_Rate_%', 0)}%")
        render_all(bt, include_nan=True, height=500)

if _selected_idx == 40:
    st.subheader("📊 Sector Rotation")
    st.caption("Bandingkan performa saham vs sektor proxy IDX (1W/1M/3M/6M/1Y)")
    with st.spinner("Menghitung sector rotation..."):
        sr = compute_sector_rotation(tk_jk)
    if "_error" in sr:
        st.error(sr["_error"])
    else:
        status = sr.get("Rotation_Status", "")
        if "LEADER" in status:
            st.success(status)
        elif "LAGGARD" in status:
            st.error(status)
        else:
            st.info(status)
        render_all(sr, include_nan=True, height=500)


if _selected_idx == 41:
    st.subheader("📉 Divergence Detection — RSI / MACD / OBV")
    st.caption("Bullish & bearish divergences (price vs indicator) = potential reversal signals")
    with st.spinner("Mendeteksi divergence..."):
        div = compute_divergence(tk_jk)
    if "_error" in div: st.error(div["_error"])
    else:
        st.info(div.get("Summary_Verdict", "—"))
        render_all(div, include_nan=True, height=500)

if _selected_idx == 42:
    st.subheader("🌊 Wyckoff Phase Analysis")
    st.caption("Accumulation · Markup · Distribution · Markdown — price vs volume vs RSI")
    with st.spinner("Menganalisis Wyckoff phase..."):
        wyc = compute_wyckoff_phase(tk_jk)
    if "_error" in wyc: st.error(wyc["_error"])
    else:
        st.info(wyc.get("Wyckoff_Phase", "—"))
        render_all(wyc, include_nan=True, height=400)

if _selected_idx == 43:
    st.subheader("💎 Smart Money Concepts (SMC)")
    st.caption("Order Blocks · Fair Value Gaps (FVG) · Liquidity zones")
    with st.spinner("Mendeteksi SMC patterns..."):
        smc = compute_smc(tk_jk)
    if "_error" in smc: st.error(smc["_error"])
    else:
        render_all(smc, include_nan=True, height=400)


if _selected_idx == 44:
    st.subheader("📊 Advanced Risk Metrics")
    st.caption("Treynor · Jensen Alpha · Ulcer · Pain · Martin · K-Ratio · Capture Ratios · Downside Dev")
    with st.spinner("Menghitung advanced risk..."):
        ar = compute_advanced_risk(tk_jk)
    if "_error" in ar: st.error(ar["_error"])
    else:
        if ar.get("Capture_Verdict"): st.info(ar["Capture_Verdict"])
        render_all(ar, include_nan=True, height=500)

if _selected_idx == 45:
    st.subheader("🎲 Monte Carlo Simulation")
    st.caption("1000 simulasi harga — percentile bands, VaR, probability of profit")
    col1, col2 = st.columns(2)
    with col1:
        n_sims = st.number_input("Simulations:", min_value=100, max_value=5000, value=1000, step=100, key="mc_sims")
    with col2:
        horizon = st.number_input("Horizon (days):", min_value=5, max_value=120, value=30, key="mc_hz")
    with st.spinner("Menjalankan simulasi Monte Carlo..."):
        mc = compute_monte_carlo(tk_jk, n_sims, horizon)
    if "_error" in mc: st.error(mc["_error"])
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Expected", f"Rp {mc.get('Expected_Price', 0):,.0f}")
        c2.metric("VaR 95%", f"{mc.get('VaR_95_%', 0):+.1f}%")
        c3.metric("Prob Profit", f"{mc.get('Prob_Profit_%', 0)}%")
        c4.metric("P5 — P95", f"{mc.get('P5_Price', 0):,.0f} — {mc.get('P95_Price', 0):,.0f}")
        render_all(mc, include_nan=True, height=400)

if _selected_idx == 46:
    st.subheader("🎯 Kelly Criterion — Optimal Position Sizing")
    st.caption("Kelly % · Half-Kelly · Quarter-Kelly · Expected growth rate")
    with st.spinner("Menghitung Kelly Criterion..."):
        kc = compute_kelly_criterion(tk_jk)
    if "_error" in kc: st.error(kc["_error"])
    else:
        rec = kc.get("Recommendation", "")
        if "NEGATIVE" in rec: st.error(rec)
        elif "Good" in rec: st.success(rec)
        else: st.info(rec)
        render_all(kc, include_nan=True, height=400)

if _selected_idx == 47:
    st.subheader("📈 Volatility Cone + Term Structure")
    st.caption("Volatility per horizon (5d–90d) vs historical percentile")
    with st.spinner("Menghitung volatility cone..."):
        vc = compute_volatility_cone(tk_jk)
    if "_error" in vc: st.error(vc["_error"])
    else: render_all(vc, include_nan=True, height=600)

if _selected_idx == 48:
    st.subheader("📉 Autocorrelation + Variance Ratio Test")
    st.caption("Random walk test · Hurst Exponent · mean reversion vs trending")
    with st.spinner("Menghitung autocorr & VR test..."):
        ac = compute_autocorr_variance(tk_jk)
    if "_error" in ac: st.error(ac["_error"])
    else:
        if ac.get("VR_5_Verdict"): st.info(ac["VR_5_Verdict"])
        if ac.get("Hurst_Verdict"): st.success(ac["Hurst_Verdict"])
        render_all(ac, include_nan=True, height=500)

if _selected_idx == 49:
    st.subheader("🧱 Renko Chart + Point & Figure")
    st.caption("Brick-based trend · consecutive bricks · P&F columns")
    with st.spinner("Menghitung Renko + P&F..."):
        rp = compute_renko_pnf(tk_jk)
    if "_error" in rp: st.error(rp["_error"])
    else:
        if rp.get("Renko_Trend"): st.info(rp["Renko_Trend"])
        if rp.get("P&F_Last_Dir"): st.info(f"P&F: {rp['P&F_Last_Dir']}")
        render_all(rp, include_nan=True, height=400)

if _selected_idx == 50:
    st.subheader("⚡ Efficiency Ratio + Linear Regression")
    st.caption("Kaufman ER (trend quality) · LinReg slope & R² · 10-day forecast")
    with st.spinner("Menghitung efficiency ratio + linreg..."):
        ef = compute_efficiency_linreg(tk_jk)
    if "_error" in ef: st.error(ef["_error"])
    else:
        if ef.get("LinReg_Interpretation"): st.info(ef["LinReg_Interpretation"])
        render_all(ef, include_nan=True, height=400)

if _selected_idx == 51:
    st.subheader("📐 Fibonacci Extensions")
    st.caption("Target prices from 127.2% · 161.8% · 261.8% extensions")
    with st.spinner("Menghitung Fibonacci extensions..."):
        fe = compute_fib_extensions(tk_jk)
    if "_error" in fe: st.error(fe["_error"])
    else:
        if fe.get("Primary_Target"):
            st.success(f"🎯 Primary Target: Rp {fe['Primary_Target']:,.0f} · Secondary: Rp {fe.get('Secondary_Target', 0):,.0f}")
        render_all(fe, include_nan=True, height=500)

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


# ==================== PINE_TA (TradingView-compatible) ====================
# Modul: utils/analyzer/ext_pineta.py
# Ditambahkan otomatis oleh /tmp/integrate_pineta.py
# Docs: pip install pine_ta
try:
    from utils.analyzer.ext_pineta import compute_pine_ta
    _tk_pine = st.session_state.get("ev3_last_tk", "")
    if _tk_pine:
        st.divider()
        st.header("🌲 Pine TA — TradingView-compatible indicators")
        st.caption(
            "Dihitung dengan aturan identik TradingView (RMA, EMA, warm-up). "
            "Gunakan untuk cross-validasi dengan chart TradingView."
        )
        _pine_data = compute_pine_ta(f"{_tk_pine}.JK")
        if _pine_data.get("_error"):
            st.warning(f"⚠️ {_pine_data['_error']}")
        else:
            render_all(_pine_data, include_nan=True)
            _pine_errs = _pine_data.get("_errors")
            if _pine_errs:
                with st.expander(f"⚠️ {len(_pine_errs)} indikator gagal dihitung"):
                    for e in _pine_errs:
                        st.text(e)
except ImportError as _e:
    st.warning(f"pine_ta belum terinstal atau module tidak ditemukan: {_e}")
except Exception as _e:
    st.error(f"Error Pine TA section: {_e}")


# ==================== DATA HYBRID (yfinance + DB + Excel) ====================
try:
    from utils.data_hybrid import (
        fetch_prices_hybrid, fetch_db_latest_bandar,
        latest_db_date, latest_excel_date, latest_db_stats
    )
    _tk_h = st.session_state.get("ev3_last_tk", "")
    if _tk_h:
        st.divider()
        st.header("🔗 Data Hybrid — yfinance + DB EOD + Excel")
        _stats = latest_db_stats()
        _db_date = latest_db_date()
        _xls_date = latest_excel_date() or "(kosong)"
        st.caption(
            f"📊 DB: {_stats.get('rows', 0):,} baris · {_stats.get('tickers', 0)} ticker · "
            f"{_stats.get('days', 0)} hari · EOD terbaru: **{_db_date}** · "
            f"Excel terbaru: **{_xls_date}**"
        )
        _hyb = fetch_prices_hybrid(f"{_tk_h}.JK", use_yfinance=True, use_db=True)
        if _hyb is not None and not _hyb.empty:
            _last_close = float(_hyb['Close'].iloc[-1])
            _last_date = _hyb.index[-1].strftime('%Y-%m-%d')
            _first_date = _hyb.index[0].strftime('%Y-%m-%d')
            _c1, _c2, _c3 = st.columns(3)
            _c1.metric("Harga terakhir", f"Rp {_last_close:,.0f}")
            _c2.metric("Tanggal bar terakhir", _last_date)
            _c3.metric("Rentang data", f"{_first_date} → {_last_date}")
            st.dataframe(_hyb.tail(10), width="stretch")

        # Bandar snapshot dari DB
        _bandar = fetch_db_latest_bandar(_tk_h)
        if _bandar:
            st.subheader("🕵️ Bandar (snapshot EOD terbaru dari DB)")
            _bcols = st.columns(4)
            _bcols[0].metric("Foreign Buy", f"{( _bandar.get('foreign_buy') or 0):,.0f}")
            _bcols[1].metric("Foreign Sell", f"{(_bandar.get('foreign_sell') or 0):,.0f}")
            _fnet = (_bandar.get('foreign_buy') or 0) - (_bandar.get('foreign_sell') or 0)
            _bcols[2].metric("Foreign Net", f"{_fnet:+,.0f}",
                             delta_color="normal" if _fnet >= 0 else "inverse")
            _bcols[3].metric("Bid / Offer", f"{(_bandar.get('bid') or 0):,.0f} / {(_bandar.get('offer') or 0):,.0f}")
            st.caption(f"Tanggal EOD: {_bandar.get('date')} · source: {_bandar.get('source_file')}")
except ImportError as _e:
    st.warning(f"Module data_hybrid belum ada: {_e}")
except Exception as _e:
    st.error(f"Error data hybrid: {_e}")


# ==================== ALL EXTERNAL INDICATORS (V1) ====================
# ALL_INDICATORS_EXT_V1 — numta + quantjourney + tulip + pyindicators + talipp
try:
    from utils.analyzer.ext_numta import compute_numta
    from utils.analyzer.ext_quantjourney import compute_quantjourney
    from utils.analyzer.ext_tulip import compute_tulip_full
    from utils.analyzer.ext_pyindicators import compute_pyindicators
    from utils.analyzer.ext_talipp import compute_talipp

    _tk_all = st.session_state.get("ev3_last_tk", "")
    if _tk_all:
        st.divider()
        st.header("🧩 Indikator Tambahan (numta + quantjourney + tulip + pyindicators + talipp)")
        st.caption(
            "Kumpulan indikator dari library eksternal yang belum ada di pandas_ta. "
            "Masing-masing punya keunikan: numta (streaming), quantjourney (Numba), "
            "tulip-rs (100+ indikator), pyindicators (NWE, Order Blocks), talipp (incremental)."
        )

        _tabs = st.tabs([
            "📊 numta", "⚡ quantjourney", "🌷 tulip-rs",
            "🎯 pyindicators", "📈 talipp"
        ])

        with _tabs[0]:
            _r = compute_numta(f"{_tk_all}.JK")
            if _r.get("_error"):
                st.warning(f"⚠️ {_r['_error']}")
            else:
                render_all(_r, include_nan=True)
                if _r.get("_errors"):
                    with st.expander(f"⚠️ {len(_r['_errors'])} error"):
                        for e in _r["_errors"]:
                            st.text(e)

        with _tabs[1]:
            _r = compute_quantjourney(f"{_tk_all}.JK")
            if _r.get("_error"):
                st.warning(f"⚠️ {_r['_error']}")
            else:
                render_all(_r, include_nan=True)
                if _r.get("_errors"):
                    with st.expander(f"⚠️ {len(_r['_errors'])} error"):
                        for e in _r["_errors"]:
                            st.text(e)

        with _tabs[2]:
            _r = compute_tulip_full(f"{_tk_all}.JK")
            if _r.get("_error"):
                st.warning(f"⚠️ {_r['_error']}")
            else:
                render_all(_r, include_nan=True)
                if _r.get("_errors"):
                    with st.expander(f"⚠️ {len(_r['_errors'])} error"):
                        for e in _r["_errors"]:
                            st.text(e)

        with _tabs[3]:
            _r = compute_pyindicators(f"{_tk_all}.JK")
            if _r.get("_error"):
                st.warning(f"⚠️ {_r['_error']}")
            else:
                render_all(_r, include_nan=True)
                if _r.get("_errors"):
                    with st.expander(f"⚠️ {len(_r['_errors'])} error"):
                        for e in _r["_errors"]:
                            st.text(e)

        with _tabs[4]:
            _r = compute_talipp(f"{_tk_all}.JK")
            if _r.get("_error"):
                st.warning(f"⚠️ {_r['_error']}")
            else:
                render_all(_r, include_nan=True)
                if _r.get("_errors"):
                    with st.expander(f"⚠️ {len(_r['_errors'])} error"):
                        for e in _r["_errors"]:
                            st.text(e)

except ImportError as _e:
    st.warning(f"Beberapa module belum ada: {_e}")
except Exception as _e:
    st.error(f"Error tambahan indikator: {_e}")


# ==================== FZN0X/IDX CLI — Live IDX Data ====================
try:
    from utils.analyzer.ext_fzn_idx import (
        compute_fzn_quote, compute_fzn_technical,
        compute_fzn_fundamental, compute_fzn_market_overview,
        compute_fzn_broker_summary, compute_fzn_bandar_detect,
    )
    _tk_fzn = st.session_state.get("ev3_last_tk", "")
    if _tk_fzn:
        st.divider()
        st.header("🔌 fzn0x/idx — Live IDX Data (CLI wrapper)")
        st.caption(
            "Data live dari ihsg-cli (npm: ihsg-cli). "
            "Harga delay ~15 menit. Broker summary & bandar detect dari Stockbit (session logged in)."
        )

        _tabs = st.tabs([
            "💰 Quote", "📊 Technical", "📈 Fundamental",
            "🌐 Market", "🕵️ Broker Summary", "🎯 Bandar Detect"
        ])

        with _tabs[0]:
            _r = compute_fzn_quote(_tk_fzn)
            if _r.get("_error"):
                st.warning(f"⚠️ {_r['_error']}")
            else:
                _c1, _c2, _c3, _c4 = st.columns(4)
                _c1.metric("Harga", f"Rp {(_r.get('FZN.Price') or 0):,.0f}")
                _c2.metric("Change", f"{(_r.get('FZN.Change') or 0):+,.0f}",
                          f"{(_r.get('FZN.Change_%') or 0):+.2f}%")
                _c3.metric("PE (TTM)", f"{(_r.get('FZN.PE_Trailing') or 0):.2f}")
                _c4.metric("Div Yield", f"{(_r.get('FZN.DivYield_%') or 0):.2f}%")
                st.caption(f"Provider: {_r.get('_provider', '?')} · {_r.get('_source', '')}")
                render_all(_r, include_nan=False)

        with _tabs[1]:
            _r = compute_fzn_technical(_tk_fzn)
            if _r.get("_error"):
                st.warning(f"⚠️ {_r['_error']}")
            else:
                render_all(_r, include_nan=False)

        with _tabs[2]:
            _r = compute_fzn_fundamental(_tk_fzn)
            if _r.get("_error"):
                st.warning(f"⚠️ {_r['_error']}")
            else:
                render_all(_r, include_nan=False)

        with _tabs[3]:
            _r = compute_fzn_market_overview()
            if _r.get("_error"):
                st.warning(f"⚠️ {_r['_error']}")
            else:
                _c1, _c2, _c3, _c4 = st.columns(4)
                _c1.metric("IHSG", f"{(_r.get('MARKET.IHSG') or 0):,.2f}",
                          f"{(_r.get('MARKET.IHSG_Chg') or 0):+.2f}")
                _c2.metric("Advancing", f"{(_r.get('MARKET.Advancing') or 0):,}")
                _c3.metric("Declining", f"{(_r.get('MARKET.Declining') or 0):,}")
                _c4.metric("Turnover", f"{(_r.get('MARKET.Turnover') or 0):,.0f}")
                render_all(_r, include_nan=False)

        with _tabs[4]:
            _r = compute_fzn_broker_summary(_tk_fzn)
            if _r.get("_error"):
                st.warning(f"⚠️ {_r['_error']}")
            else:
                _sym = _r.get("FZN.BROKER.symbol", _tk_fzn)
                _name = _r.get("FZN.BROKER.name", "")
                _from = _r.get("FZN.BROKER.date_from", "?")
                _to = _r.get("FZN.BROKER.date_to", "?")
                st.subheader(f"🕵️ Broker Summary — {_sym} · {_name}")
                st.caption(f"Periode: {_from} s/d {_to}")
                _c1, _c2, _c3, _c4 = st.columns(4)
                _c1.metric("Total Value", f"Rp {(_r.get('FZN.BROKER.total_value') or 0)/1e12:.2f}T")
                _c2.metric("Total Lots", f"{(_r.get('FZN.BROKER.total_lots') or 0)/1e3:.2f}K")
                _c3.metric("Foreign Net", f"Rp {(_r.get('FZN.BROKER.foreign_net_value') or 0)/1e9:+.1f}B")
                _c4.metric("Avg Price", f"Rp {(_r.get('FZN.BROKER.average_price') or 0):,.0f}")

                _buyers = _r.get("_buyers_top10", [])
                if _buyers:
                    st.subheader("🏆 Top 10 Buyers")
                    _df_b = pd.DataFrame(_buyers)
                    if "value" in _df_b.columns:
                        _df_b["value_B"] = _df_b["value"] / 1e9
                    _cols_b = [c for c in ["rank", "code", "name", "kind", "lots", "value_B", "average_price"] if c in _df_b.columns]
                    st.dataframe(_df_b[_cols_b], width="stretch", hide_index=True)

                _sellers = _r.get("_sellers_top10", [])
                if _sellers:
                    st.subheader("🔻 Top 10 Sellers")
                    _df_s = pd.DataFrame(_sellers)
                    if "value" in _df_s.columns:
                        _df_s["value_B"] = _df_s["value"] / 1e9
                    _cols_s = [c for c in ["rank", "code", "name", "kind", "lots", "value_B", "average_price"] if c in _df_s.columns]
                    st.dataframe(_df_s[_cols_s], width="stretch", hide_index=True)

                with st.expander("🔍 Detail semua field"):
                    _scalars = {k: v for k, v in _r.items() if not k.startswith("_")}
                    render_all(_scalars, include_nan=False)

        with _tabs[5]:
            _r = compute_fzn_bandar_detect(_tk_fzn)
            if _r.get("_error"):
                st.warning(f"⚠️ {_r['_error']}")
            else:
                _sym = _r.get("FZN.BANDAR.symbol", _tk_fzn)
                _signal = str(_r.get("FZN.BANDAR.signal", "")).upper()
                _phase = _r.get("FZN.BANDAR.phase", "")
                _from = _r.get("FZN.BANDAR.date_from", "?")
                _to = _r.get("FZN.BANDAR.date_to", "?")
                _color = "🟢" if _signal == "ACCUMULATION" else ("🔴" if _signal == "DISTRIBUTION" else "⚪")
                st.subheader(f"{_color} {_signal} — {_sym} · {_phase}")
                st.caption(f"Periode: {_from} s/d {_to}")

                _c1, _c2, _c3, _c4 = st.columns(4)
                _net_pct = _r.get("FZN.BANDAR.net_pct") or 0
                _net_val = _r.get("FZN.BANDAR.net_value") or 0
                _c1.metric("Net %", f"{_net_pct:+.2f}%", delta_color="normal" if _net_pct > 0 else "inverse")
                _c2.metric("Net Value", f"Rp {_net_val/1e9:+.1f}B")
                _c3.metric("Foreign Net %", f"{(_r.get('FZN.BANDAR.foreign_net_pct') or 0):+.2f}%")
                _c4.metric("Bandar Avg", f"Rp {(_r.get('FZN.BANDAR.bandar_average') or 0):,.0f}")

                _c5, _c6, _c7, _c8 = st.columns(4)
                _c5.metric("Price", f"Rp {(_r.get('FZN.BANDAR.price') or 0):,.0f}")
                _c6.metric("Price Chg", f"{(_r.get('FZN.BANDAR.price_change_pct') or 0):+.2f}%")
                _c7.metric("Bandar Gain", f"{(_r.get('FZN.BANDAR.bandar_gain_pct') or 0):+.2f}%")
                _c8.metric("Total Value", f"Rp {(_r.get('FZN.BANDAR.total_value') or 0)/1e12:.2f}T")

                _tiers = _r.get("_tiers", [])
                if _tiers:
                    st.subheader("📊 Tiers (Top 1/3/5/10)")
                    _df_t = pd.DataFrame(_tiers)
                    if "net_value" in _df_t.columns:
                        _df_t["net_B"] = _df_t["net_value"] / 1e9
                    _cols_t = [c for c in ["top", "net_B", "net_pct", "buy_share_pct", "sell_share_pct", "signal"] if c in _df_t.columns]
                    st.dataframe(_df_t[_cols_t], width="stretch", hide_index=True)

                _col_b, _col_s = st.columns(2)
                with _col_b:
                    _buyers = _r.get("_buyers", [])
                    if _buyers:
                        st.subheader("🏆 Top 5 Buyers")
                        _df_b = pd.DataFrame(_buyers)
                        if "value" in _df_b.columns:
                            _df_b["value_B"] = _df_b["value"] / 1e9
                        _cols_b = [c for c in ["code", "name", "value_B", "average_price"] if c in _df_b.columns]
                        st.dataframe(_df_b[_cols_b], width="stretch", hide_index=True)
                with _col_s:
                    _sellers = _r.get("_sellers", [])
                    if _sellers:
                        st.subheader("🔻 Top 5 Sellers")
                        _df_s = pd.DataFrame(_sellers)
                        if "value" in _df_s.columns:
                            _df_s["value_B"] = _df_s["value"] / 1e9
                        _cols_s = [c for c in ["code", "name", "value_B", "average_price"] if c in _df_s.columns]
                        st.dataframe(_df_s[_cols_s], width="stretch", hide_index=True)

                _reasons = _r.get("_reasons", [])
                if _reasons:
                    st.subheader("💡 Alasan (dari Stockbit)")
                    for _reason in _reasons:
                        st.markdown(f"- {_reason}")

                with st.expander("🔍 Detail semua field"):
                    _scalars = {k: v for k, v in _r.items() if not k.startswith("_")}
                    render_all(_scalars, include_nan=False)

except ImportError as _e:
    st.warning(f"Module ext_fzn_idx belum ada: {_e}")
except Exception as _e:
    st.error(f"Error fzn0x/idx: {_e}")


# ==================== TULIP-RS FULL (Rust-based TA, ~70 indicators) ====================
try:
    from utils.analyzer.ext_tulip import compute_tulip_full
    _tk_tulip = st.session_state.get("ev3_last_tk", "")
    if _tk_tulip:
        st.divider()
        st.header("🌷 Tulip-RS — Rust-based Technical Indicators")
        st.caption(
            "95 indicators + candlestick patterns dari tulip-rs (Rust). "
            "Jauh lebih cepat dari pandas_ta Python untuk batch analisis."
        )
        _r = compute_tulip_full(f"{_tk_tulip}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=True)
            if _r.get("_errors"):
                with st.expander(f"⚠️ {len(_r['_errors'])} error"):
                    for e in _r["_errors"]:
                        st.text(e)
except ImportError as _e:
    st.warning(f"tulip_rs belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error tulip_rs: {_e}")


# ==================== CROSS-VALIDATION (6 libraries) ====================
try:
    from utils.analyzer.cross_validate import build_cross_validation
    _tk_xv = st.session_state.get("ev3_last_tk", "")
    if _tk_xv:
        st.divider()
        st.header("🔬 Cross-Validation — 6 Library Consensus")
        st.caption(
            "Bandingkan nilai RSI, MACD, SMA, EMA, ATR, ADX dari 6 library: "
            "pandas_ta, pine_ta, numta, tulip-rs, quantjourney, talipp. "
            "Status: ✅ semua library setuju (<2% dev), ⚠️ 2-5% (beda definisi), ❌ >5% (curiga bug)"
        )
        _xv = build_cross_validation(f"{_tk_xv}.JK")
        _src = _xv.get("sources_available", [])
        if not _src:
            st.warning("⚠️ Tidak ada library TA yang tersedia")
        else:
            st.info(f"📚 Library aktif: {', '.join(_src)}")
            _df_xv = pd.DataFrame(_xv.get("rows", []))
            if not _df_xv.empty:
                st.dataframe(_df_xv, width="stretch", hide_index=True)
                # Legend
                st.caption(
                    "**Consensus** = rata-rata semua library · "
                    "**Max_Dev_%** = deviasi maksimum dari consensus · "
                    "**Agree** = berapa library dalam 2% dari consensus"
                )
except ImportError as _e:
    st.warning(f"Module cross_validate belum ada: {_e}")
except Exception as _e:
    st.error(f"Error cross-validation: {_e}")


# ==================== BANDAR SCREEN — Multi-Ticker Scanner ====================
try:
    from utils.analyzer.bandar_screen import compute_bandar_screen, PRESETS, PERIODS, TOPS
    st.divider()
    st.header("🎯 Bandar Screen — Multi-Ticker Scanner")
    st.caption(
        "Scan 100 saham top IDX untuk cari yang sedang diakumulasi atau didistribusi bandar. "
        "Data dari Stockbit session (bisa 100+ broker per sisi). "
        "Cocok untuk cari kandidat sebelum analisis mendalam."
    )

    _bs_c1, _bs_c2, _bs_c3, _bs_c4 = st.columns([3, 1, 1, 1])
    _preset = _bs_c1.selectbox(
        "Preset",
        options=list(PRESETS.keys()),
        format_func=lambda x: f"{x} — {PRESETS[x]}",
        key="bs_preset"
    )
    _period = _bs_c2.selectbox("Periode", options=PERIODS, index=1, key="bs_period")
    _top = _bs_c3.selectbox("Top N", options=TOPS, index=2, key="bs_top")
    _limit = _bs_c4.number_input("Limit", min_value=5, max_value=50, value=20, step=5, key="bs_limit")

    if st.button("🚀 Scan", type="primary", key="bs_run", width="stretch"):
        with st.spinner(f"Scanning 100 saham dengan preset {_preset}..."):
            _bs = compute_bandar_screen(preset=_preset, period=_period, top=_top, limit=int(_limit))

        if _bs.get("_error"):
            st.error(f"⚠️ {_bs['_error']}")
        elif _bs.get("_warning"):
            st.warning(f"⚠️ {_bs['_warning']}")
        else:
            _s = _bs.get("summary", {})
            st.success(
                f"✅ Ditemukan **{_s.get('count', 0)}** saham · "
                f"preset `{_s.get('preset')}` · periode `{_s.get('period')}` · "
                f"top {_s.get('top')} · {_s.get('fetched_at', '')}"
            )

            _df_bs = pd.DataFrame(_bs.get("rows", []))
            if not _df_bs.empty:
                st.dataframe(_df_bs, width="stretch", hide_index=True)
                st.caption(
                    "**net_value_B** = net value dalam miliar rupiah · "
                    "**net_pct** = net % dari total value traded · "
                    "**fpct** = foreign net % · "
                    "**gain_pct** = harga vs rata-rata top buyer · "
                    "**phase** = quiet_accumulation / quiet_distribution / dll"
                )
                # Klik satu baris untuk analisis lanjut
                _sel = st.selectbox(
                    "Pilih saham untuk analisis lanjut:",
                    options=[""] + [r["symbol"] for r in _bs.get("rows", [])],
                    key="bs_select"
                )
                if _sel:
                    st.session_state["ev3_last_tk"] = _sel
                    st.info(f"✅ Saham **{_sel}** diset sebagai ticker utama — scroll ke atas untuk analisis lengkap")
except ImportError as _e:
    st.warning(f"Module bandar_screen belum ada: {_e}")
except Exception as _e:
    st.error(f"Error bandar screen: {_e}")


# ==================== WICKRA (Rust, 498 indicators) ====================
try:
    from utils.analyzer.ext_wickra import compute_wickra
    _tk_wick = st.session_state.get("ev3_last_tk", "")
    if _tk_wick:
        st.divider()
        st.header("⚡ Wickra — Rust-backed TA (498 indicators)")
        st.caption(
            "Streaming-first library dengan 498 indikator: harmonic patterns, "
            "market profile, Renko/Kagi/P&F, Ehlers DSP cycles, dll. "
            "Zero dependencies — install hanya `pip install wickra`."
        )
        _r = compute_wickra(f"{_tk_wick}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=True)
            if _r.get("_errors"):
                with st.expander(f"⚠️ {len(_r['_errors'])} error"):
                    for e in _r["_errors"]:
                        st.text(e)
except ImportError as _e:
    st.warning(f"wickra belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error wickra: {_e}")


# ==================== MARKET PROFILE (Volume Profile) ====================
try:
    from utils.analyzer.ext_marketprofile import compute_marketprofile
    _tk_mp = st.session_state.get("ev3_last_tk", "")
    if _tk_mp:
        st.divider()
        st.header("📊 Volume Profile — POC, Value Area, HVN/LVN")
        st.caption(
            "Volume Profile menunjukkan harga dengan volume tertinggi (POC), "
            "area 70% volume (VAH/VAL), dan node volume tinggi/rendah."
        )
        _r = compute_marketprofile(f"{_tk_mp}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=False)
except ImportError as _e:
    st.warning(f"marketprofile belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error marketprofile: {_e}")

# ==================== ZEON-TA (Ehlers Cycle + OHLC Volatility) ====================
try:
    from utils.analyzer.ext_zeonta import compute_zeonta
    _tk_zeon = st.session_state.get("ev3_last_tk", "")
    if _tk_zeon:
        st.divider()
        st.header("🌀 Zeon-TA — Ehlers Cycle & OHLC Volatility")
        st.caption(
            "145 indikator termasuk Ehlers Cycle Filters (Hilbert Transform, Dominant Cycle) "
            "dan OHLC volatility estimators (Parkinson, Garman-Klass, Rogers-Satchell)."
        )
        _r = compute_zeonta(f"{_tk_zeon}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=True)
            if _r.get("_errors"):
                with st.expander(f"⚠️ {len(_r['_errors'])} error"):
                    for e in _r["_errors"]:
                        st.text(e)
except ImportError as _e:
    st.warning(f"zeon-ta belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error zeon-ta: {_e}")


# ==================== FINKIT (Rust, Ehlers Cycle + Patterns) ====================
try:
    from utils.analyzer.ext_finkit import compute_finkit
    _tk_finkit = st.session_state.get("ev3_last_tk", "")
    if _tk_finkit:
        st.divider()
        st.header("🧬 Finkit — Rust Quant Engine (Ehlers Cycle + Patterns)")
        st.caption(
            "150+ batch indicators, 98 streaming, 60+ candlestick, 15+ chart patterns. "
            "Termasuk Ehlers Cycle Filters: Decycler, SuperSmoother, RoofingFilter, CyberCycle."
        )
        _r = compute_finkit(f"{_tk_finkit}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=True)
            if _r.get("_errors"):
                with st.expander(f"⚠️ {len(_r['_errors'])} error"):
                    for e in _r["_errors"]:
                        st.text(e)
except ImportError as _e:
    st.warning(f"finkit belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error finkit: {_e}")


# ==================== KAND (Rust, Apache 2.0) ====================
try:
    from utils.analyzer.ext_kand import compute_kand
    _tk_kand = st.session_state.get("ev3_last_tk", "")
    if _tk_kand:
        st.divider()
        st.header("🔧 Kand — Rust Technical Analysis (Apache 2.0)")
        st.caption(
            "Rust-backed TA library dengan precompiled wheels. "
            "pip install kand — no compilation, no dependencies."
        )
        _r = compute_kand(f"{_tk_kand}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=True)
            if _r.get("_errors"):
                with st.expander(f"⚠️ {len(_r['_errors'])} error"):
                    for e in _r["_errors"]:
                        st.text(e)
except ImportError as _e:
    st.warning(f"kand belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error kand: {_e}")


# HAZE_DISABLED — # ==================== HAZE-LIBRARY (215+ + pola harmonik) ====================
try:
    # from utils.analyzer.ext_haze import compute_haze  # DISABLED — import name salah
    _tk_haze = st.session_state.get("ev3_last_tk", "")
    if _tk_haze:
        st.divider()
        st.header("🌫️ Haze-Library — 215+ indikator + Pola Harmonik")
        st.caption(
            "Rust backend, 215+ indikator, deteksi pola harmonik (Gartley, Butterfly, Bat, Crab, Shark, Cypher)."
        )
        _r = compute_haze(f"{_tk_haze}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=True)
            if _r.get("_errors"):
                with st.expander(f"⚠️ {len(_r['_errors'])} error"):
                    for e in _r["_errors"]: st.text(e)
except ImportError as _e:
    st.warning(f"haze belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error haze: {_e}")


# CANDLEKIT_DISABLED — # ==================== PY-CANDLEKIT (Pola Candlestick Nison) ====================
try:
    from utils.analyzer.ext_candlekit import compute_candlekit
    _tk_ck = st.session_state.get("ev3_last_tk", "")
    if _tk_ck:
        st.divider()
        st.header("🕯️ Py-Candlekit — Pola Candlestick (Nison)")
        st.caption(
            "Deteksi pola candlestick berdasarkan buku Steve Nison. Zero dependency, pandas-friendly."
        )
        _r = compute_candlekit(f"{_tk_ck}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=False)
except ImportError as _e:
    st.warning(f"py_candlekit belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error candlekit: {_e}")


# ==================== HEXITAL (Incremental, Zero-Dependency) ====================
try:
    from utils.analyzer.ext_hexital import compute_hexital
    _tk_hex = st.session_state.get("ev3_last_tk", "")
    if _tk_hex:
        st.divider()
        st.header("📊 Hexital — Incremental TA (Zero-Dependency)")
        st.caption(
            "Incremental: append a candle, get the new reading — O(1) per bar. "
            "Zero runtime dependencies (no pandas/numpy required). "
            "Cocok untuk streaming dan backtest bar-by-bar."
        )
        _r = compute_hexital(f"{_tk_hex}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=True)
            if _r.get("_errors"):
                with st.expander(f"⚠️ {len(_r['_errors'])} error"):
                    for e in _r["_errors"]:
                        st.text(e)
except ImportError as _e:
    st.warning(f"hexital belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error hexital: {_e}")


# ==================== TECHKIT (153 indikator, TA-Lib parity) ====================
try:
    from utils.analyzer.ext_techkit import compute_techkit
    _tk_tk = st.session_state.get("ev3_last_tk", "")
    if _tk_tk:
        st.divider()
        st.header("🧰 TechKit — 153 Indikator (TA-Lib Parity)")
        st.caption(
            "153 indikator dengan cakupan penuh TA-Lib. "
            "Mendukung Chain() untuk komposisi seperti Chain([RSI(14), EMA(9)])."
        )
        _r = compute_techkit(f"{_tk_tk}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=True)
            if _r.get("_skipped"):
                st.caption(f"ℹ️ {_r['_skipped']} indikator dilewati (signature tidak cocok)")
except ImportError as _e:
    st.warning(f"techkit belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error techkit: {_e}")


# ==================== TECANA (90+ indicators + 160+ signals) ====================
try:
    from utils.analyzer.ext_tecana import compute_tecana
    _tk_tec = st.session_state.get("ev3_last_tk", "")
    if _tk_tec:
        st.divider()
        st.header("🔮 Tecana — 90+ Indikator + 160+ Sinyal Trading")
        st.caption(
            "Pure numpy/pandas, tanpa TA-Lib. Sinyal momentum/zone/trend "
            "dikembalikan sebagai int8: -1 (buy), 0 (neutral), +1 (sell)."
        )
        _r = compute_tecana(f"{_tk_tec}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=True)
            if _r.get("_skipped"):
                st.caption(f"ℹ️ {_r['_skipped']} indikator dilewati")
except ImportError as _e:
    st.warning(f"tecana belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error tecana: {_e}")

# ==================== INDIKATOR (Numba + type-safe) ====================
try:
    from utils.analyzer.ext_indikator import compute_indikator
    _tk_ind = st.session_state.get("ev3_last_tk", "")
    if _tk_ind:
        st.divider()
        st.header("🛡️ Indikator — Numba + Type-Safe")
        st.caption(
            "Numba JIT-compiled, runtime data validation (datawarden), "
            "configurable via nonfig. Setiap output adalah IndicatorResult "
            "yang bisa dikonversi ke pandas."
        )
        _r = compute_indikator(f"{_tk_ind}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=True)
            if _r.get("_skipped"):
                st.caption(f"ℹ️ {_r['_skipped']} indikator dilewati")
except ImportError as _e:
    st.warning(f"indikator belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error indikator: {_e}")

# ==================== SORTEFI-TA (124 indicators + patterns) ====================
try:
    from utils.analyzer.ext_sortefi import compute_sortefi
    _tk_sf = st.session_state.get("ev3_last_tk", "")
    if _tk_sf:
        st.divider()
        st.header("📐 Sortefi-TA — 124 Indikator + K-line Patterns")
        st.caption(
            "Pure numpy/pandas, fungsi calc_* mengembalikan dict array. "
            "Termasuk calc_hurst, calc_vpci, calc_renko, dan 61 K-line patterns."
        )
        _r = compute_sortefi(f"{_tk_sf}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=True)
            if _r.get("_skipped"):
                st.caption(f"ℹ️ {_r['_skipped']} indikator dilewati")
except ImportError as _e:
    st.warning(f"sortefi-ta belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error sortefi-ta: {_e}")


# ==================== CENTAUR (50+ indicators, Rust-backed) ====================
try:
    from utils.analyzer.ext_centaur import compute_centaur
    _tk_ct = st.session_state.get("ev3_last_tk", "")
    if _tk_ct:
        st.divider()
        st.header("🏹 Centaur-TI — 50+ Indikator (Rust-backed)")
        st.caption(
            "50+ fully configurable indicators, powered by Rust. "
            "Termasuk McGinley Dynamic, Ulcer Index, Volatility System, "
            "Ichimoku Cloud, Keltner Channels, Donchian Channels, dan banyak lagi."
        )
        _r = compute_centaur(f"{_tk_ct}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=True)
            if _r.get("_skipped"):
                st.caption(f"ℹ️ {_r['_skipped']} indikator dilewati (signature tidak cocok)")
except ImportError as _e:
    st.warning(f"centaur belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error centaur: {_e}")


# ==================== PYITA (28 indicators, Numba JIT) ====================
try:
    from utils.analyzer.ext_pyita import compute_pyita
    _tk_pyita = st.session_state.get("ev3_last_tk", "")
    if _tk_pyita:
        st.divider()
        st.header("🐍 Pyita — 28 Indikator (Numba JIT)")
        st.caption(
            "Pure Python + NumPy + Numba JIT compilation. "
            "API sederhana: quotes = ta.Quotes(df); sma = ta.sma(quotes, period=20). "
            "Mendukung NumPy array, pandas DataFrame, dan CCXT."
        )
        _r = compute_pyita(f"{_tk_pyita}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=True)
            if _r.get("_skipped"):
                st.caption(f"ℹ️ {_r['_skipped']} indikator dilewati")
except ImportError as _e:
    st.warning(f"pyita belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error pyita: {_e}")

# ==================== WAEL-LIB (30+ indicators + LSTM utils) ====================
try:
    from utils.analyzer.ext_wael import compute_wael
    _tk_wael = st.session_state.get("ev3_last_tk", "")
    if _tk_wael:
        st.divider()
        st.header("🧬 Wael-Lib — 30+ Indikator + Data Utilities")
        st.caption(
            "Termasuk outlier handling (IQR), price range categorization, "
            "dan SequenceCreator untuk LSTM/GRU sequences. "
            "Cocok untuk persiapan data sebelum ML."
        )
        _r = compute_wael(f"{_tk_wael}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=True)
            if _r.get("_skipped"):
                st.caption(f"ℹ️ {_r['_skipped']} indikator dilewati")
except ImportError as _e:
    st.warning(f"wael-lib belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error wael-lib: {_e}")

# ==================== STOCK-INDICATORS (Skender, mature) ====================
try:
    from utils.analyzer.ext_stockindicators import compute_stockindicators
    _tk_sk = st.session_state.get("ev3_last_tk", "")
    if _tk_sk:
        st.divider()
        st.header("📊 Stock-Indicators — Skender's Mature Library")
        st.caption(
            "Official Python port of Skender's Stock Indicators. "
            "Wide coverage of standard indicators (SMA, RSI, MACD, Bollinger, PSAR, etc.). "
            "API: indicators.get_sma(quotes, 20) → Quote list."
        )
        _r = compute_stockindicators(f"{_tk_sk}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=True)
            if _r.get("_skipped"):
                st.caption(f"ℹ️ {_r['_skipped']} indikator dilewati")
except ImportError as _e:
    st.warning(f"stock-indicators belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error stock-indicators: {_e}")


# ==================== TRADINGVIEW-INDICATORS (与 TradingView 数值对齐) ====================
try:
    from utils.analyzer.ext_tradingview import compute_tradingview
    _tk_tv = st.session_state.get("ev3_last_tk", "")
    if _tk_tv:
        st.divider()
        st.header("📺 TradingView-Indicators — Nilai Selaras TradingView")
        st.caption(
            "Nilai indikator dihitung agar cocok dengan standar platform TradingView. "
            "Cocok untuk cross-validasi: bandingkan hasil RSI/MACD/BB dari library lain "
            "dengan section ini sebagai acuan."
        )
        _r = compute_tradingview(f"{_tk_tv}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=True)
            if _r.get("_skipped"):
                st.caption(f"ℹ️ {_r['_skipped']} indikator dilewati (signature tidak cocok)")
except ImportError as _e:
    st.warning(f"tradingview-indicators belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error tradingview-indicators: {_e}")


# [Section TA-BOX disabled — PyPI package TA-Box 0.0.1a1.dev5 broken (Cython build fail)]

# ==================== PORTFOLIO-LIB (129 indicators + risk) ====================
try:
    from utils.analyzer.ext_portfoliolib import compute_portfoliolib
    _tk_pl = st.session_state.get("ev3_last_tk", "")
    if _tk_pl:
        st.divider()
        st.header("💼 Portfolio-Lib — 129 Indikator + Analisis Risiko")
        st.caption(
            "129 indikator teknikal + metrik risiko (VaR, CVaR, Sharpe, drawdown) "
            "+ alat analisis portofolio. API: TechnicalIndicators.sma(prices, 5)."
        )
        _r = compute_portfoliolib(f"{_tk_pl}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=True)
            if _r.get("_skipped"):
                st.caption(f"ℹ️ {_r['_skipped']} indikator dilewati")
except ImportError as _e:
    st.warning(f"portfolio-lib belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error portfolio-lib: {_e}")


# ==================== OPTION PRICING (Black-Scholes via stochastic-engine) ====================
try:
    from utils.analyzer.ext_options import compute_options
    _tk_opt = st.session_state.get("ev3_last_tk", "")
    if _tk_opt:
        st.divider()
        st.header("🎯 Opsi Teoretis — Black-Scholes (Greeks)")
        st.caption(
            "Harga opsi teoretis dan Greeks (Delta, Gamma, Vega, Theta) berdasarkan "
            "harga spot, volatilitas historis (annualized), dan asumsi risk-free 5%. "
            "Gunakan untuk memahami ekspektasi pasar terhadap volatilitas."
        )
        _r = compute_options(f"{_tk_opt}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=False)
except ImportError as _e:
    st.warning(f"stochastic-engine belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error stochastic-engine: {_e}")

# ==================== PRO VOLUME PROFILE (Volume Profile + TPO) ====================
try:
    from utils.analyzer.ext_provolume import compute_provolume
    _tk_pvp = st.session_state.get("ev3_last_tk", "")
    if _tk_pvp:
        st.divider()
        st.header("📊 Pro Volume Profile — POC/VAH/VAL + TPO")
        st.caption(
            "Volume Profile dan Market Profile (TPO) dari OHLCV. "
            "Mendukung 5 model distribusi volume dalam candle. "
            "POC = harga dengan volume tertinggi, VAH/VAL = area 70% volume."
        )
        _r = compute_provolume(f"{_tk_pvp}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=False)
except ImportError as _e:
    st.warning(f"pro-volume-profile belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error pro-volume-profile: {_e}")


# ==================== PYVOLR (Option Pricing, Rust Core) ====================
try:
    from utils.analyzer.ext_pyvolr import compute_pyvolr
    _tk_pv = st.session_state.get("ev3_last_tk", "")
    if _tk_pv:
        st.divider()
        st.header("🎯 Opsi Teoretis — pyvolr (Black-Scholes-Merton)")
        st.caption(
            "Harga opsi teoretis dan Greeks (Delta, Gamma, Vega, Theta) menggunakan "
            "pyvolr (Rust core). Volatilitas diestimasi dari return historis (annualized)."
        )
        _r = compute_pyvolr(f"{_tk_pv}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=False)
except ImportError as _e:
    st.warning(f"pyvolr belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error pyvolr: {_e}")

# ==================== MARKETPROFILE (Volume Profile + TPO) ====================
try:
    from utils.analyzer.ext_marketprofile_tpo import compute_marketprofile_tpo
    _tk_mp = st.session_state.get("ev3_last_tk", "")
    if _tk_mp:
        st.divider()
        st.header("📊 Market Profile — Volume Profile + TPO")
        st.caption(
            "Volume Profile (POC/VAH/VAL) dan Time Price Opportunity (TPO) "
            "menggunakan library marketprofile (py-market-profile)."
        )
        _r = compute_marketprofile_tpo(f"{_tk_mp}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=False)
except ImportError as _e:
    st.warning(f"marketprofile belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error marketprofile: {_e}")

# [Section tradetropy dihapus — tradetropy tidak tersedia di PyPI]

# ==================== MULTI-TICKER MARKET SCREENER ====================
try:
    from utils.analyzer.market_screener import (
        compute_market_screen, PRESETS, FILTER_KEYS
    )
    st.divider()
    st.header("🔍 Market Screener — Scan 950 Saham IDX")
    st.caption(
        "Scan ~950 saham sekaligus dengan filter kombinasi. "
        "Gunakan preset atau custom filter. Klik hasil untuk analisis mendalam."
    )

    _ms_col1, _ms_col2, _ms_col3 = st.columns([3, 1, 1])
    _ms_preset = _ms_col1.selectbox(
        "Preset filter",
        options=[""] + list(PRESETS.keys()),
        format_func=lambda x: PRESETS[x]["label"] if x else "— Custom filter —",
        key="ms_preset"
    )

    if _ms_preset:
        _ms_filter_default = PRESETS[_ms_preset]["filter"]
    else:
        _ms_filter_default = "pe<15,mcap>1T"

    _ms_filter = _ms_col2.text_input(
        "Filter (custom)",
        value=_ms_filter_default,
        key="ms_filter",
        help="Contoh: pe<10,div>5,mcap>5T"
    )
    _ms_top = _ms_col3.number_input("Top N", min_value=5, max_value=100, value=20, step=5, key="ms_top")

    if st.button("🚀 Scan Market", type="primary", key="ms_run", width="stretch"):
        with st.spinner(f"Scanning 950 saham dengan filter '{_ms_filter}'..."):
            _ms_r = compute_market_screen(filter_str=_ms_filter, top_n=int(_ms_top))

        if _ms_r.get("_error"):
            st.error(f"⚠️ {_ms_r['_error']}")
        elif _ms_r.get("count", 0) == 0:
            st.warning("Hasil kosong — coba filter lebih longgar")
        else:
            st.success(f"✅ Ditemukan **{_ms_r['count']}** saham · filter `{_ms_r['filter']}`")
            _df_ms = pd.DataFrame(_ms_r["rows"])
            if not _df_ms.empty:
                st.dataframe(_df_ms, width="stretch", hide_index=True)

                # Klik untuk analisis
                _ms_sel = st.selectbox(
                    "Klik untuk analisis mendalam:",
                    options=[""] + [r["symbol"] for r in _ms_r["rows"]],
                    key="ms_select"
                )
                if _ms_sel:
                    st.session_state["ev3_last_tk"] = _ms_sel
                    st.info(f"✅ **{_ms_sel}** diset sebagai ticker aktif — scroll ke atas untuk analisis penuh")

    with st.expander("📚 Filter keys yang tersedia"):
        st.markdown("""
        **Filter syntax**: `key<value,key>value,...`

        | Key | Arti | Contoh |
        |-----|------|--------|
        | `pe` | PE ratio | `pe<15` |
        | `pbv` | Price/Book | `pbv<2` |
        | `div` | Dividend yield % | `div>3` |
        | `mcap` | Market cap | `mcap>5T` |
        | `roe` | Return on Equity % | `roe>15` |
        | `chg` | Daily change % | `chg>3` |
        | `price` | Harga | `price<5000` |
        | `beta` | Beta | `beta<1` |
        | `vol` | Volume | `vol>10M` |
        """)
except ImportError as _e:
    st.warning(f"Market screener module belum ada: {_e}")
except Exception as _e:
    st.error(f"Error market screener: {_e}")


# ==================== WATCHLIST MANAGER ====================
try:
    from utils.watchlist import (
        add_ticker, remove_ticker, list_watchlist, get_tickers
    )
    st.divider()
    st.header("⭐ Watchlist — Saham Favorit")
    st.caption(
        "Simpan saham favorit. Klik baris untuk set ticker aktif, lalu scroll ke atas "
        "untuk analisis lengkap. Data tersimpan di SQLite (persist antar sesi)."
    )

    _wl_c1, _wl_c2 = st.columns([1, 3])

    with _wl_c1:
        _wl_new_tk = st.text_input("Tambah ticker (misal: BBCA)", key="wl_new_tk")
        _wl_name = st.text_input("Nama (opsional)", key="wl_name")
        if st.button("➕ Tambah", key="wl_add_btn", width="stretch"):
            if _wl_new_tk.strip():
                _ok, _msg = add_ticker(_wl_new_tk, _wl_name)
                if _ok:
                    st.success(_msg)
                    st.rerun()
                else:
                    st.error(_msg)
            else:
                st.warning("Ticker kosong")

    with _wl_c2:
        _wl_list = list_watchlist()
        if _wl_list:
            _wl_df = pd.DataFrame(_wl_list)
            st.dataframe(
                _wl_df[["ticker", "name", "note", "target_price", "stop_loss"]],
                width="stretch", hide_index=True
            )

            _wl_sel = st.selectbox(
                "Klik untuk analisis / hapus:",
                options=[""] + [w["ticker"] for w in _wl_list],
                key="wl_sel"
            )
            if _wl_sel:
                _wl_b1, _wl_b2 = st.columns(2)
                if _wl_b1.button(f"📊 Set sebagai ticker aktif ({_wl_sel})", key="wl_set", width="stretch"):
                    st.session_state["ev3_last_tk"] = _wl_sel
                    st.success(f"✅ Ticker aktif: {_wl_sel} — scroll ke atas untuk analisis")
                    st.rerun()
                if _wl_b2.button(f"🗑️ Hapus {_wl_sel} dari watchlist", key="wl_del", width="stretch"):
                    _ok, _msg = remove_ticker(_wl_sel)
                    st.info(_msg)
                    st.rerun()
        else:
            st.info("📭 Watchlist kosong — tambah ticker untuk mulai")
except ImportError as _e:
    st.warning(f"Watchlist module belum ada: {_e}")
except Exception as _e:
    st.error(f"Error watchlist: {_e}")


# ==================== PORTFOLIO TRACKER ====================
try:
    from utils.portfolio_tracker import (
        add_holding, list_holdings, remove_holding, update_holding
    )
    from utils.portfolio_analytics import (
        compute_portfolio_analytics, compute_portfolio_vs_ihsg
    )
    import pandas as _pd

    st.divider()
    st.header("💼 Portfolio Tracker — Holdings & P/L")
    st.caption(
        "Simpan holding Anda di sini. P/L dihitung otomatis dengan harga terkini. "
        "Compare return vs IHSG untuk tahu apakah outperform pasar."
    )

    # Add form
    with st.expander("➕ Tambah Holding"):
        _pcol1, _pcol2, _pcol3, _pcol4 = st.columns(4)
        _pt_ticker = _pcol1.text_input("Ticker", key="pt_ticker", placeholder="BBCA")
        _pt_qty = _pcol2.number_input("Qty (lembar)", min_value=1.0, step=100.0, key="pt_qty")
        _pt_price = _pcol3.number_input("Avg Price (Rp)", min_value=1.0, step=10.0, key="pt_price")
        _pt_date = _pcol4.text_input("Tgl Beli (YYYY-MM-DD)", key="pt_date",
                                     placeholder="2026-12-01")
        if st.button("💾 Simpan Holding", key="pt_add_btn"):
            if _pt_ticker.strip() and _pt_qty > 0 and _pt_price > 0:
                _ok, _msg = add_holding(_pt_ticker, _pt_qty, _pt_price, _pt_date)
                st.success(_msg) if _ok else st.error(_msg)
                if _ok:
                    st.rerun()
            else:
                st.warning("Lengkapi ticker, qty, dan harga")

    # Load & show holdings
    _pt_holdings = list_holdings()
    if not _pt_holdings:
        st.info("📭 Belum ada holding. Tambah lewat form di atas.")
    else:
        # Analytics
        with st.spinner(f"Loading prices for {len(_pt_holdings)} holdings..."):
            _pt_r = compute_portfolio_analytics(_pt_holdings)

        if _pt_r.get("_error"):
            st.error(f"⚠️ {_pt_r['_error']}")
        else:
            _s = _pt_r["_summary"]

            # Top metrics
            _pm1, _pm2, _pm3, _pm4 = st.columns(4)
            _pm1.metric("Total Cost", f"Rp {_s['POS.Total_Cost']:,.0f}")
            _pm2.metric("Total Value", f"Rp {_s['POS.Total_Value']:,.0f}")
            _pm3.metric(
                "Total P/L",
                f"Rp {_s['POS.Total_PnL']:+,.0f}",
                f"{_s['POS.Total_PnL_%']:+.2f}%",
                delta_color="normal" if _s['POS.Total_PnL'] >= 0 else "inverse"
            )
            _pm4.metric(
                "Holdings",
                f"{_s['POS.Holdings_Count']}",
                f"🏆{_s['POS.Winners']} · 🔻{_s['POS.Losers']}"
            )

            # Best/worst ticker
            _pm5, _pm6 = st.columns(2)
            _pm5.metric(f"🏆 Best: {_s['POS.Best_Ticker']}",
                       f"{_s['POS.Best_PnL_%']:+.2f}%")
            _pm6.metric(f"🔻 Worst: {_s['POS.Worst_Ticker']}",
                       f"{_s['POS.Worst_PnL_%']:+.2f}%")

            # Holdings table
            _pt_df = _pd.DataFrame(_pt_r["_rows"])
            st.subheader("📊 Holdings Detail")
            st.dataframe(_pt_df, width="stretch", hide_index=True)

            # Allocation pie chart (via bar chart if pie not available)
            st.subheader("🎯 Allocation")
            _alloc_df = _pd.DataFrame(_pt_r["_allocation"])
            st.bar_chart(_alloc_df.set_index("ticker")["pct"])

            # Vs IHSG
            _pt_ihsg = compute_portfolio_vs_ihsg(_pt_holdings)
            if not _pt_ihsg.get("_error"):
                _pm7, _pm8, _pm9 = st.columns(3)
                _pm7.metric("Portfolio Return", f"{_pt_ihsg['POS.VS_IHSG.Portfolio_%']:+.2f}%")
                _pm8.metric("IHSG Return", f"{_pt_ihsg['POS.VS_IHSG.IHSG_%']:+.2f}%")
                _pm9.metric(
                    "Relative Strength",
                    f"{_pt_ihsg['POS.VS_IHSG.RS_%']:+.2f}%",
                    _pt_ihsg['POS.VS_IHSG.Status'],
                    delta_color="normal" if _pt_ihsg['POS.VS_IHSG.RS_%'] >= 0 else "inverse"
                )

            # Delete holding form
            with st.expander("🗑️ Hapus Holding"):
                _del_opts = {h["id"]: f"#{h['id']} {h['ticker']} × {h['qty']:,.0f} @ {h['avg_price']:,.0f}"
                             for h in _pt_holdings}
                _del_id = st.selectbox(
                    "Pilih holding:",
                    options=list(_del_opts.keys()),
                    format_func=lambda x: _del_opts[x],
                    key="pt_del_id"
                )
                if st.button("🗑️ Hapus", key="pt_del_btn"):
                    _ok, _msg = remove_holding(_del_id)
                    st.success(_msg) if _ok else st.error(_msg)
                    if _ok:
                        st.rerun()
except ImportError as _e:
    st.warning(f"Portfolio Tracker module belum ada: {_e}")
except Exception as _e:
    st.error(f"Error Portfolio Tracker: {_e}")


# ==================== ALERT SYSTEM ====================
try:
    from utils.alerts import (
        add_alert, list_alerts, remove_alert, toggle_alert,
        reset_trigger, ALERT_TYPES
    )
    from utils.alert_evaluator import evaluate_alerts
    import pandas as _pd

    st.divider()
    st.header("🔔 Alert System — Notifikasi Otomatis")
    st.caption(
        "Set alert untuk kondisi tertentu. Sistem akan cek otomatis saat Anda buka page ini. "
        "Contoh: BBCA < 5,700 (entry point) · BBRI RSI > 70 (overbought) · BMRI PE < 10 (undervalued)."
    )

    # Add form
    with st.expander("➕ Tambah Alert Baru"):
        _al_c1, _al_c2, _al_c3, _al_c4 = st.columns([1, 2, 1, 2])
        _al_ticker = _al_c1.text_input("Ticker", key="al_ticker", placeholder="BBCA")
        _al_type = _al_c2.selectbox(
            "Tipe alert",
            options=list(ALERT_TYPES.keys()),
            format_func=lambda x: f"{ALERT_TYPES[x]}",
            key="al_type"
        )
        _al_value = _al_c3.number_input("Nilai (kosongkan jika tidak perlu)",
                                        min_value=0.0, value=0.0, key="al_value")
        _al_notes = _al_c4.text_input("Catatan (opsional)", key="al_notes")

        if st.button("💾 Simpan Alert", key="al_add_btn"):
            if _al_ticker.strip():
                val_arg = None if _al_type in ("bandar_accumulation", "seasonality_good") else _al_value
                if val_arg == 0.0 and _al_type not in ("bandar_accumulation", "seasonality_good"):
                    st.warning("Isi nilai target")
                else:
                    _ok, _msg = add_alert(_al_ticker, _al_type, val_arg, _al_notes)
                    st.success(_msg) if _ok else st.error(_msg)
                    if _ok:
                        st.rerun()
            else:
                st.warning("Isi ticker")

    # Load & evaluate
    _al_all = list_alerts()
    if not _al_all:
        st.info("📭 Belum ada alert. Tambah lewat form di atas.")
    else:
        _al_active = [a for a in _al_all if a["active"]]

        with st.spinner(f"Evaluating {len(_al_active)} active alerts..."):
            _al_eval = evaluate_alerts(_al_active)

        # Triggered alerts (highlighted)
        _al_triggered = [e for e in _al_eval if e["triggered_now"]]
        if _al_triggered:
            st.success(f"🔔 **{len(_al_triggered)} alert TRIGGERED!**")
            for e in _al_triggered:
                st.warning(
                    f"🔔 **{e['ticker']}** — {e['alert_label']} "
                    f"(target: {e['target_value']}, current: {e['current_value']})"
                    + (f" · _{e['notes']}_" if e['notes'] else "")
                )

        # All alerts table
        st.subheader("📋 Semua Alert")
        _al_df = _pd.DataFrame(_al_eval)
        if not _al_df.empty:
            _al_df_display = _al_df[[
                "status_icon", "ticker", "alert_label", "target_value",
                "current_value", "notes"
            ]].copy()
            _al_df_display.columns = ["Status", "Ticker", "Tipe", "Target", "Current", "Notes"]
            st.dataframe(_al_df_display, width="stretch", hide_index=True)

        # Manage alerts
        with st.expander("⚙️ Kelola Alert"):
            _al_mgmt_opts = {a["id"]: f"#{a['id']} {a['ticker']} — {a['alert_label']} "
                                       f"({_al_eval[i]['status_icon'] if i < len(_al_eval) else '?'})"
                            for i, a in enumerate(_al_active)}
            if _al_mgmt_opts:
                _al_sel = st.selectbox(
                    "Pilih alert:",
                    options=list(_al_mgmt_opts.keys()),
                    format_func=lambda x: _al_mgmt_opts[x],
                    key="al_mgmt_sel"
                )
                _al_b1, _al_b2, _al_b3 = st.columns(3)
                if _al_b1.button("🔄 Reset trigger", key="al_reset", width="stretch"):
                    _ok, _msg = reset_trigger(_al_sel)
                    st.info(_msg)
                    st.rerun()
                if _al_b2.button("⏸️ Nonaktifkan", key="al_toggle", width="stretch"):
                    _ok, _msg = toggle_alert(_al_sel)
                    st.info(_msg)
                    st.rerun()
                if _al_b3.button("🗑️ Hapus", key="al_del", width="stretch"):
                    _ok, _msg = remove_alert(_al_sel)
                    st.info(_msg)
                    st.rerun()
except ImportError as _e:
    st.warning(f"Alert module belum ada: {_e}")
except Exception as _e:
    st.error(f"Error alert: {_e}")


# ==================== WATCHLIST SCORING ====================
try:
    from utils.watchlist_scoring import compute_watchlist_scores
    from utils.watchlist import get_tickers as _wl_get_tickers

    st.divider()
    st.header("🏆 Watchlist Scoring — Rank Semua Favorit")
    st.caption(
        "Composite score 0-100 untuk setiap ticker di watchlist: "
        "Technical 30% · Fundamental 20% · Bandar 25% · Seasonality 10% · RS 15%. "
        "Sort dari best → worst. Cocok untuk prioritas entry."
    )

    _wls_tickers = _wl_get_tickers()
    if not _wls_tickers:
        st.info("📭 Watchlist kosong. Tambah saham ke watchlist dulu (section ⭐ Watchlist di atas).")
    else:
        if st.button(f"🚀 Score {len(_wls_tickers)} saham di watchlist", key="wls_run", width="stretch"):
            with st.spinner(f"Computing scores untuk {len(_wls_tickers)} ticker (bisa 30-60 detik)..."):
                _wls_r = compute_watchlist_scores(_wls_tickers)

            if _wls_r.get("_error"):
                st.error(f"⚠️ {_wls_r['_error']}")
            else:
                _s = _wls_r["_summary"]

                # Summary metrics
                _wls_c1, _wls_c2, _wls_c3, _wls_c4 = st.columns(4)
                _wls_c1.metric("Total Tickers", _s["Total_Tickers"])
                _wls_c2.metric("Valid Scores", _s["Valid_Scores"])
                _wls_c3.metric("Avg Score", f"{_s['Avg_Score']}/100")
                _wls_c4.metric("🔔 Alert Triggered", _s["Alert_Triggered_Count"])

                # Top 3 highlight
                if _s["Top_3"]:
                    st.success(f"🏆 **Top 3 buy candidates**: {' · '.join(_s['Top_3'])}")

                # Full table
                _wls_df = pd.DataFrame(_wls_r["_rows"])

                # Display compact
                _cols_show = [
                    "ticker", "score", "price", "tech_s", "fund_s", "bandar_s",
                    "season_s", "rs_s", "bandar_signal", "rsi", "pe", "alert_triggered"
                ]
                _cols_show = [c for c in _cols_show if c in _wls_df.columns]
                _wls_show = _wls_df[_cols_show].copy()
                _wls_show.columns = [
                    {"ticker": "Ticker", "score": "Composite",
                     "price": "Price", "tech_s": "Tech",
                     "fund_s": "Fund", "bandar_s": "Bandar",
                     "season_s": "Season", "rs_s": "RS",
                     "bandar_signal": "Bandar Signal",
                     "rsi": "RSI", "pe": "PE",
                     "alert_triggered": "🔔"}.get(c, c)
                    for c in _cols_show
                ]

                st.dataframe(_wls_show, width="stretch", hide_index=True)

                # Component detail expander
                with st.expander("🔍 Detail Komponen per Ticker"):
                    for row in _wls_r["_rows"]:
                        if row["score"] is None:
                            continue
                        st.markdown(f"**{row['ticker']}** — Score **{row['score']}/100**")
                        st.markdown(
                            f"- Technical: **{row['tech_s']}** · RSI {row['rsi']} · MA {row['ma_signal']}\n"
                            f"- Fundamental: **{row['fund_s']}** · PE {row['pe']} · PBV {row['pbv']} · ROE {row['roe_pct']}%\n"
                            f"- Bandar: **{row['bandar_s']}** · signal `{row['bandar_signal']}` · net {row['bandar_net_pct']}%\n"
                            f"- Seasonality: **{row['season_s']}** · bulan ini {row['season_ret']}%\n"
                            f"- RS: **{row['rs_s']}** · 3M RS {row['rs_3m']}%\n"
                        )

                # Quick actions
                _wls_sel = st.selectbox(
                    "Klik untuk analisis / set ticker aktif:",
                    options=[""] + [r["ticker"] for r in _wls_r["_rows"] if r["score"] is not None],
                    key="wls_sel"
                )
                if _wls_sel:
                    st.session_state["ev3_last_tk"] = _wls_sel
                    st.info(f"✅ **{_wls_sel}** diset sebagai ticker aktif — scroll ke atas untuk analisis penuh")

except ImportError as _e:
    st.warning(f"Watchlist scoring module belum ada: {_e}")
except Exception as _e:
    st.error(f"Error watchlist scoring: {_e}")


# ==================== MULTI-TICKER SEASONALITY SCANNER ====================
try:
    from utils.analyzer.multi_seasonality import (
        compute_multi_seasonality, get_available_tickers, current_month_info
    )
    import pandas as _pd

    st.divider()
    st.header("📅 Multi-Ticker Seasonality — Saham yang Bulannya Lagi Bagus")
    st.caption(
        "Scan semua saham di DB. Filter: current month avg return > threshold. "
        "Rank by avg return. Cocok untuk cari kandidat berdasarkan pola musiman. "
        "⚠️ Scanning 950 saham bisa 5-15 menit — mulai dari Top 50 dulu."
    )

    _cm_info = current_month_info()
    st.info(f"📅 Bulan ini: **{_cm_info['month_name']} {_cm_info['year']}** — "
            f"kita cari saham yang historisnya positif di bulan ini.")

    _msc1, _msc2, _msc3, _msc4 = st.columns(4)
    _msc_scope = _msc1.selectbox(
        "Scope scan",
        options=["Top 50 (fast)", "Top 200 (medium)", "All 950 (lambat)"],
        index=0,
        key="msc_scope"
    )
    _msc_top_n = _msc2.number_input("Top N results", min_value=5, max_value=100,
                                     value=20, step=5, key="msc_top_n")
    _msc_min_ret = _msc3.number_input("Min avg return %", value=0.0,
                                       step=0.5, format="%.1f", key="msc_min_ret")
    _msc_run = _msc4.button("🚀 Scan", type="primary", key="msc_run", width="stretch")

    if _msc_run:
        _all_tickers = get_available_tickers(min_rows=200)
        if _msc_scope == "Top 50 (fast)":
            _to_scan = _all_tickers[:50]
        elif _msc_scope == "Top 200 (medium)":
            _to_scan = _all_tickers[:200]
        else:
            _to_scan = _all_tickers

        st.info(f"Scanning {len(_to_scan)} ticker... (bisa 5-15 menit untuk 200+)")

        with st.spinner(f"Scanning {len(_to_scan)} ticker untuk seasonality bulan ini..."):
            _msc_r = compute_multi_seasonality(
                _to_scan, top_n=int(_msc_top_n), min_avg_return=float(_msc_min_ret)
            )

        if _msc_r.get("_error"):
            st.error(f"⚠️ {_msc_r['_error']}")
        else:
            _s = _msc_r["_summary"]
            _sc1, _sc2, _sc3, _sc4 = st.columns(4)
            _sc1.metric("Total Scanned", _s["total_scanned"])
            _sc2.metric("Valid", _s["valid"])
            _sc3.metric("Passed Filter", _s["passed_filter"])
            _sc4.metric("Showing", _s["showing"])

            if _msc_r["_rows"]:
                st.success(f"✅ Ditemukan **{_s['passed_filter']}** saham dengan seasonality positif bulan ini")
                _msc_df = _pd.DataFrame(_msc_r["_rows"])
                _msc_df_display = _msc_df[[
                    "ticker", "current_month", "current_ret", "current_wr",
                    "best_month", "best_ret", "years_of_data"
                ]].copy()
                _msc_df_display.columns = [
                    "Ticker", "Bulan Ini", "Avg Return %", "Win Rate %",
                    "Best Month", "Best Return %", "N Tahun"
                ]
                st.dataframe(_msc_df_display, width="stretch", hide_index=True)

                # Klik untuk analisis
                _msc_sel = st.selectbox(
                    "Klik untuk analisis mendalam:",
                    options=[""] + [r["ticker"] for r in _msc_r["_rows"]],
                    key="msc_sel"
                )
                if _msc_sel:
                    st.session_state["ev3_last_tk"] = _msc_sel
                    st.info(f"✅ **{_msc_sel}** diset sebagai ticker aktif — scroll ke atas")
            else:
                st.warning(f"Tidak ada saham dengan avg return > {_msc_min_ret}%. Coba turunkan threshold.")
except ImportError as _e:
    st.warning(f"Multi-Seasonality module belum ada: {_e}")
except Exception as _e:
    st.error(f"Error multi-seasonality: {_e}")


# ==================== PDF MONTHLY REPORT ====================
try:
    from utils.monthly_report import generate_monthly_report

    st.divider()
    st.header("📄 Monthly Report — Export PDF")
    st.caption(
        "Generate PDF report berisi: Portfolio summary + Holdings + Alerts + "
        "Watchlist top 5 + Market context. Berguna untuk arsip atau sharing."
    )

    _rep_c1, _rep_c2 = st.columns([3, 1])
    _rep_c1.info(
        "📋 **Report contents**:\n"
        "- 💼 Portfolio holdings + P/L (dengan perbandingan IHSG)\n"
        "- 🔔 Alert status (yang triggered hari ini)\n"
        "- 🏆 Watchlist top 5 (by composite score)\n"
        "- 🌐 Market context (IHSG, breadth, turnover)\n"
        "- ⚠️ Disclaimer"
    )

    if _rep_c2.button("📄 Generate PDF", type="primary", key="rep_gen", width="stretch"):
        with st.spinner("Generating PDF report..."):
            _rep_bytes = generate_monthly_report()

        if _rep_bytes and len(_rep_bytes) > 1000:
            _rep_fname = f"IDX_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
            st.success(f"✅ PDF generated: {len(_rep_bytes):,} bytes")
            st.download_button(
                label=f"⬇️ Download {_rep_fname}",
                data=_rep_bytes,
                file_name=_rep_fname,
                mime="application/pdf",
                key="rep_dl",
                width="stretch",
            )
        else:
            st.error("❌ PDF generation gagal atau terlalu kecil")

except ImportError as _e:
    st.warning(f"Monthly Report module belum ada: {_e}")
except Exception as _e:
    st.error(f"Error monthly report: {_e}")


# ==================== QUANTQBIT-PATTERNS (47 Chart Patterns) ====================
try:
    from utils.analyzer.ext_quantqbit import compute_quantqbit_patterns
    _tk_qq = st.session_state.get("ev3_last_tk", "")
    if _tk_qq:
        st.divider()
        st.header("📐 Chart Patterns Pro — 47 Patterns + Harmonic + Structure")
        st.caption(
            "Deteksi 47 chart patterns (triangle, wedge, flag, H&S, cup & handle, dll) "
            "dengan geometry points + 8 harmonic patterns + market structure (BOS, trendline, S/R). "
            "Ini melengkapi compute_chart_patterns yang hanya hardcoded 7-8 pola."
        )
        _r = compute_quantqbit_patterns(f"{_tk_qq}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            _c1, _c2, _c3 = st.columns(3)
            _c1.metric("Chart Patterns", _r.get("QQ.Chart_Patterns_Count", 0))
            _c2.metric("Candle Patterns", _r.get("QQ.Candle_Patterns_Count", 0))
            _c3.metric("Harmonic Patterns", _r.get("QQ.Harmonic_Count", 0))

            render_all(_r, include_nan=False)
except ImportError as _e:
    st.warning(f"quantqbit-patterns belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error quantqbit-patterns: {_e}")


# PYNECORE_DISABLED — API exploration needed
# ==================== PYNECORE (Pine Script Runtime) ====================
try:
    from utils.analyzer.ext_pynecore import compute_pynecore_indicators
    _tk_pyne = st.session_state.get("ev3_last_tk", "")
    if _tk_pyne:
        st.divider()
        st.header("🐍 PyneCore — Pine Script Runtime")
        st.caption(
            "Menjalankan Pine Script asli dari TradingView (dengan @pyne marker) "
            "via ScriptRunner. Ini melengkapi pine_ta (26 indikator hardcoded) — "
            "PyneCore bisa jalan script Pine Script penuh dari komunitas."
        )
        _r = compute_pynecore_indicators(f"{_tk_pyne}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=True)
except ImportError as _e:
    st.warning(f"pynecore belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error PyneCore: {_e}")

# ==================== WAVE-ALPHA (Elliott Wave) ====================
try:
    from utils.analyzer.ext_wave_alpha import compute_wave_alpha
    _tk_wa = st.session_state.get("ev3_last_tk", "")
    if _tk_wa:
        st.divider()
        st.header("🌊 Wave-Alpha — Elliott Wave Analysis")
        st.caption(
            "Analisis Elliott Wave dengan 6 template (impulse, zigzag, flat, expanded_flat, "
            "contracting_triangle, ending_diagonal). Memberikan entry/stop/target/R-multiple."
        )
        _r = compute_wave_alpha(f"{_tk_wa}.JK")
        if _r.get("_error"):
            st.warning(f"⚠️ {_r['_error']}")
        else:
            render_all(_r, include_nan=False)
except ImportError as _e:
    st.warning(f"wave-alpha belum terinstal: {_e}")
except Exception as _e:
    st.error(f"Error wave-alpha: {_e}")


# ==================== ALL LIBRARIES COMBINED — ALL_LIBRARIES_COMBINED ====================
try:
    st.divider()
    st.header("🗂️ Semua Indikator — Gabungan Semua Library")
    st.caption(
        "Tabel lengkap semua indikator dari 15+ library yang terinstall. "
        "Tidak ada yang di-disable. Total ~500-1000+ indikator."
    )

    _tk_allind = st.session_state.get("ev3_last_tk", "")
    if _tk_allind:
        if st.button("🚀 Hitung Semua Indikator", key="allind_run", width="stretch"):
            with st.spinner("Menghitung semua indikator dari semua library (bisa 30-60 detik)..."):
                _all_modules = [
                    ("Pine TA", "utils.analyzer.ext_pineta", "compute_pine_ta"),
                    ("numta", "utils.analyzer.ext_numta", "compute_numta"),
                    ("Tulip-RS", "utils.analyzer.ext_tulip", "compute_tulip_full"),
                    ("Wickra", "utils.analyzer.ext_wickra", "compute_wickra"),
                    ("Finkit", "utils.analyzer.ext_finkit", "compute_finkit"),
                    ("Kand", "utils.analyzer.ext_kand", "compute_kand"),
                    ("TechKit", "utils.analyzer.ext_techkit", "compute_techkit"),
                    ("Tecana", "utils.analyzer.ext_tecana", "compute_tecana"),
                    ("Pyita", "utils.analyzer.ext_pyita", "compute_pyita"),
                    ("Wael-Lib", "utils.analyzer.ext_wael", "compute_wael"),
                    ("TradingView", "utils.analyzer.ext_tradingview", "compute_tradingview"),
                    ("Portfolio-Lib", "utils.analyzer.ext_portfoliolib", "compute_portfoliolib"),
                    ("Black-Scholes", "utils.analyzer.ext_pyvolr", "compute_pyvolr"),
                    ("Market Profile TPO", "utils.analyzer.ext_marketprofile_tpo", "compute_marketprofile_tpo"),
                    ("Chart Patterns Pro", "utils.analyzer.ext_quantqbit", "compute_quantqbit_patterns"),
                ]

                _all_rows = []
                _tk_jk = _tk_allind + ".JK"

                for _label, _mod_path, _fn_name in _all_modules:
                    try:
                        _mod = __import__(_mod_path, fromlist=[_fn_name])
                        _fn = getattr(_mod, _fn_name)
                        _result = _fn(_tk_jk)

                        if isinstance(_result, dict):
                            if _result.get("_error"):
                                _all_rows.append({
                                    "Library": _label,
                                    "Indicator": "(section error)",
                                    "Value": _result["_error"][:60],
                                    "Status": "❌"
                                })
                                continue
                            for _k, _v in _result.items():
                                if _k.startswith("_"):
                                    continue
                                _val_str = str(_v)[:50] if _v is not None else "None"
                                _status = "✅" if _v is not None else "⚠️"
                                _all_rows.append({
                                    "Library": _label,
                                    "Indicator": _k,
                                    "Value": _val_str,
                                    "Status": _status
                                })
                    except Exception as _e:
                        _all_rows.append({
                            "Library": _label,
                            "Indicator": "(section error)",
                            "Value": str(_e)[:60],
                            "Status": "❌"
                        })

                if _all_rows:
                    _df_all = pd.DataFrame(_all_rows)
                    _total = len(_df_all)
                    _valid = len(_df_all[_df_all["Status"] == "✅"])
                    _nan = len(_df_all[_df_all["Status"] == "⚠️"])
                    _err = len(_df_all[_df_all["Status"] == "❌"])

                    _c1, _c2, _c3, _c4 = st.columns(4)
                    _c1.metric("Total Indicators", _total)
                    _c2.metric("✅ Valid", _valid)
                    _c3.metric("⚠️ NaN", _nan)
                    _c4.metric("❌ Error", _err)

                    # Filter per library
                    _lib_choice = st.multiselect(
                        "Filter per library:",
                        options=_df_all["Library"].unique().tolist(),
                        default=_df_all["Library"].unique().tolist(),
                        key="allind_filter"
                    )
                    _df_filtered = _df_all[_df_all["Library"].isin(_lib_choice)]
                    st.dataframe(_df_filtered, width="stretch", hide_index=True, height=600)

                    # Export CSV
                    st.download_button(
                        label="⬇️ Download CSV",
                        data=_df_filtered.to_csv(index=False).encode("utf-8"),
                        file_name=f"all_indicators_{_tk_allind}.csv",
                        mime="text/csv",
                        key="allind_dl"
                    )
                else:
                    st.warning("Tidak ada indikator yang berhasil dihitung")
        else:
            st.info("👆 Klik tombol di atas untuk menghitung semua indikator dari semua library")
    else:
        st.info("Masukkan ticker di atas dulu")
except Exception as _e:
    st.error(f"Error ALL_LIBRARIES_COMBINED: {_e}")
