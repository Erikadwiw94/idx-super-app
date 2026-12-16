"""All-in-One Stock Analyzer — satu input ticker, semua kategori indikator."""
import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import sqlite3
from datetime import datetime
from curl_cffi import requests as curl_requests

st.set_page_config(page_title="All-in-One Analyzer", page_icon="🎯", layout="wide")
st.title("🎯 All-in-One Stock Analyzer")
st.caption("Satu input → semua kategori: Teknikal, Fundamental, Bandarmology, Sentiment, Risk, Context")

DB = "/home/server/idx-super-app/stock_data.db"

col1, col2 = st.columns([3, 1])
ticker = col1.text_input("Kode Saham (tanpa .JK):", value="BBCA", key="aio_tk").upper()
analyze = col2.button("🚀 Analisis Semua", type="primary", width="stretch")

if not analyze and "aio_last_tk" not in st.session_state:
    st.info("👆 Masukkan kode saham lalu klik **Analisis Semua**")
    st.stop()

if analyze:
    st.session_state.aio_last_tk = ticker
else:
    ticker = st.session_state.get("aio_last_tk", ticker)

tk_jk = f"{ticker}.JK"

@st.cache_data(ttl=300, show_spinner=False)
def fetch_prices(tk):
    try:
        df = yf.Ticker(tk).history(period="1y", auto_adjust=False)
        if df is not None and len(df) > 0:
            return df
    except Exception:
        pass
    try:
        df = yf.download(tk, period="1y", progress=False, auto_adjust=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return df
    except Exception:
        return pd.DataFrame()

@st.cache_data(ttl=300, show_spinner=False)
def fetch_info(tk):
    try:
        return yf.Ticker(tk).info or {}
    except Exception:
        return {}

@st.cache_data(ttl=300, show_spinner=False)
def fetch_news(tk):
    try:
        return yf.Ticker(tk).news or []
    except Exception:
        return []

@st.cache_data(ttl=300, show_spinner=False)
def fetch_db_latest(ticker):
    try:
        conn = sqlite3.connect(DB)
        df = pd.read_sql(
            "SELECT * FROM uploaded_prices WHERE ticker = ? ORDER BY date DESC LIMIT 1",
            conn, params=(ticker,)
        )
        conn.close()
        if not df.empty:
            return df.iloc[0].to_dict()
    except Exception:
        pass
    return {}

with st.spinner(f"Mengambil data {tk_jk}..."):
    df_p = fetch_prices(tk_jk)
    info = fetch_info(tk_jk)
    news = fetch_news(tk_jk)
    db_row = fetch_db_latest(ticker)

if df_p is None or df_p.empty:
    st.error(f"❌ Tidak ada data harga untuk {tk_jk}.")
    st.stop()

close = df_p["Close"].dropna()
if len(close) < 2:
    st.error("Data harga kurang.")
    st.stop()

last = float(close.iloc[-1])
prev = float(close.iloc[-2])
change_pct = (last - prev) / prev * 100 if prev else 0

# ===== TEKNIKAL =====
indicators = {}
try:
    import ta
    def safe(fn, *args):
        try:
            v = fn(*args)
            if hasattr(v, "iloc"): v = v.iloc[-1]
            return float(v) if v is not None and not pd.isna(v) else None
        except Exception:
            return None

    indicators["RSI_14"] = safe(ta.momentum.rsi, close, 14)
    indicators["MACD_line"] = safe(ta.trend.macd, close)
    indicators["MACD_signal"] = safe(ta.trend.macd_signal, close)
    indicators["MACD_hist"] = safe(ta.trend.macd_diff, close)
    indicators["MA5"]   = float(close.rolling(5).mean().iloc[-1]) if len(close) >= 5 else None
    indicators["MA20"]  = float(close.rolling(20).mean().iloc[-1]) if len(close) >= 20 else None
    indicators["MA50"]  = float(close.rolling(50).mean().iloc[-1]) if len(close) >= 50 else None
    indicators["MA60"]  = float(close.rolling(60).mean().iloc[-1]) if len(close) >= 60 else None
    indicators["MA200"] = float(close.rolling(200).mean().iloc[-1]) if len(close) >= 200 else None
    indicators["ADX_14"] = safe(ta.trend.adx, df_p["High"], df_p["Low"], close, 14)
    indicators["BB_upper"] = safe(ta.volatility.bollinger_hband, close, 20)
    indicators["BB_mid"]   = safe(ta.volatility.bollinger_mavg, close, 20)
    indicators["BB_lower"] = safe(ta.volatility.bollinger_lband, close, 20)
    indicators["ATR_14"] = safe(ta.volatility.average_true_range, df_p["High"], df_p["Low"], close, 14)
    indicators["Stoch_K"] = safe(ta.momentum.stoch, df_p["High"], df_p["Low"], close, 14, 3)
    indicators["Stoch_D"] = safe(ta.momentum.stoch_signal, df_p["High"], df_p["Low"], close, 14, 3, 3)
    indicators["Williams_R"] = safe(ta.momentum.williams_r, df_p["High"], df_p["Low"], close, 14)
    indicators["CCI_14"] = safe(ta.trend.cci, df_p["High"], df_p["Low"], close, 14)
    indicators["ROC_10"] = safe(ta.momentum.roc, close, 10)
    indicators["MFI_14"] = safe(ta.volume.money_flow_index, df_p["High"], df_p["Low"], close, df_p["Volume"], 14)
    indicators["OBV"]    = safe(ta.volume.on_balance_volume, close, df_p["Volume"])
    if len(df_p) >= 20:
        vol_avg = float(df_p["Volume"].rolling(20).mean().iloc[-1])
        indicators["Vol_Ratio_20d"] = float(df_p["Volume"].iloc[-1] / vol_avg) if vol_avg > 0 else None
        indicators["Donchian_H_20"] = float(df_p["High"].rolling(20).max().iloc[-1])
        indicators["Donchian_L_20"] = float(df_p["Low"].rolling(20).min().iloc[-1])
        indicators["Support_20d"]    = float(df_p["Low"].rolling(20).min().iloc[-1])
        indicators["Resistance_20d"] = float(df_p["High"].rolling(20).max().iloc[-1])
    returns = close.pct_change().dropna()
    if len(returns) > 20:
        indicators["Volatility_annual_%"] = float(returns.std() * np.sqrt(252) * 100)
        indicators["Sharpe_approx"] = float(returns.mean() / returns.std() * np.sqrt(252)) if returns.std() > 0 else None
    cummax = close.cummax()
    indicators["Max_Drawdown_%"] = float(((close - cummax) / cummax).min() * 100)
except ImportError:
    st.warning("⚠️ Library `ta` belum terinstall. Jalankan: `pip install ta`")

# ===== FUNDAMENTAL =====
fundamentals = {}
def gi(k):
    if not isinstance(info, dict):
        return None
    v = info.get(k)
    if v is None: return None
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

fundamentals["PER"] = gi("trailingPE")
fundamentals["PBV"] = gi("priceToBook")
fundamentals["ROE_%"] = gi("returnOnEquity") * 100 if gi("returnOnEquity") else None
fundamentals["ROA_%"] = gi("returnOnAssets") * 100 if gi("returnOnAssets") else None
fundamentals["EPS"] = gi("trailingEps")
fundamentals["DER"] = gi("debtToEquity")
fundamentals["Market_Cap"] = gi("marketCap")
fundamentals["Dividend_Yield_%"] = gi("dividendYield") * 100 if gi("dividendYield") else None
fundamentals["Payout_Ratio"] = gi("payoutRatio")
fundamentals["Revenue_Growth_%"] = gi("revenueGrowth") * 100 if gi("revenueGrowth") else None
fundamentals["Profit_Margin_%"] = gi("profitMargins") * 100 if gi("profitMargins") else None
fundamentals["Current_Ratio"] = gi("currentRatio")
fundamentals["FCF"] = gi("freeCashflow")
fundamentals["Sector"] = info.get("sector")
fundamentals["Industry"] = info.get("industry")

eps = gi("trailingEps")
bvps = gi("bookValue")
if eps and bvps and eps > 0 and bvps > 0:
    fundamentals["Graham_Number"] = (22.5 * eps * bvps) ** 0.5

# ===== BANDARMOLOGY (dari DB) =====
bandar = {}
if db_row:
    fb = db_row.get("foreign_buy")
    fs = db_row.get("foreign_sell")
    bid = db_row.get("bid")
    off = db_row.get("offer")
    bandar["Foreign_Buy"] = fb
    bandar["Foreign_Sell"] = fs
    bandar["Foreign_Net"] = (fb - fs) if (fb is not None and fs is not None) else None
    bandar["Bid"] = bid
    bandar["Offer"] = off
    bandar["Bid_Volume"] = db_row.get("bid_volume")
    bandar["Offer_Volume"] = db_row.get("offer_volume")
    bandar["Spread_%"] = ((off - bid) / bid * 100) if (bid and off) else None
    bandar["Frequency"] = db_row.get("frequency")
    bandar["Non_Regular_Volume"] = db_row.get("non_regular_volume")
    bandar["DB_Date"] = db_row.get("date")

# ===== SENTIMENT =====
sentiment = {"News_Count": len(news)}
if news:
    pos_words = {"naik", "growth", "positive", "profit", "bullish", "up", "menguat", "rally", "surge", "gain"}
    neg_words = {"turun", "down", "loss", "bearish", "weak", "meleset", "fall", "decline", "crash", "drop"}
    scores = []
    for n in news[:20]:
        title = (n.get("title") or "").lower()
        if title:
            pos = sum(1 for w in pos_words if w in title)
            neg = sum(1 for w in neg_words if w in title)
            scores.append(pos - neg)
    if scores:
        total = sum(scores)
        sentiment["News_Sentiment_Score"] = total
        sentiment["News_Sentiment_Label"] = "Bullish" if total > 0 else ("Bearish" if total < 0 else "Neutral")

# ===== SCORING =====
def score_technical():
    s = 50
    if indicators.get("RSI_14"):
        r = indicators["RSI_14"]
        if 30 <= r <= 70: s += 15
        elif r < 30: s += 10
        else: s -= 10
    if indicators.get("MACD_hist"):
        s += 15 if indicators["MACD_hist"] > 0 else -10
    if indicators.get("MA20") and last > indicators["MA20"]: s += 10
    if indicators.get("MA50") and last > indicators["MA50"]: s += 10
    return max(0, min(100, s))

def score_fundamental():
    s = 50
    if fundamentals.get("PER"):
        p = fundamentals["PER"]
        if 0 < p < 15: s += 20
        elif p < 25: s += 10
        else: s -= 15
    if fundamentals.get("ROE_%"):
        r = fundamentals["ROE_%"]
        if r > 15: s += 15
        elif r > 10: s += 5
        else: s -= 10
    if fundamentals.get("PBV") and 0 < fundamentals["PBV"] < 2: s += 10
    if fundamentals.get("DER") and fundamentals["DER"] < 1: s += 10
    return max(0, min(100, s))

def score_bandar():
    s = 50
    if bandar.get("Foreign_Net"):
        s += 20 if bandar["Foreign_Net"] > 0 else -15
    if bandar.get("Spread_%"):
        s += 15 if bandar["Spread_%"] < 0.5 else -5
    if bandar.get("Bid_Volume") and bandar.get("Offer_Volume"):
        s += 15 if bandar["Bid_Volume"] > bandar["Offer_Volume"] else -10
    return max(0, min(100, s))

def score_sentiment():
    s = 50
    sc = sentiment.get("News_Sentiment_Score", 0)
    if sc > 2: s += 20
    elif sc < -2: s -= 20
    return max(0, min(100, s))

s_tech = score_technical()
s_fund = score_fundamental()
s_band = score_bandar()
s_sent = score_sentiment()
score_final = int(s_tech * 0.4 + s_fund * 0.3 + s_band * 0.2 + s_sent * 0.1)

# ===== DISPLAY =====
m = st.columns(5)
m[0].metric("💰 Harga", f"Rp {last:,.0f}", f"{change_pct:+.2f}%")
m[1].metric("🎯 Skor Total", f"{score_final}/100")
m[2].metric("📊 Teknikal", f"{int(s_tech)}/100")
m[3].metric("💼 Fundamental", f"{int(s_fund)}/100")
m[4].metric("🕵️ Bandar", f"{int(s_band)}/100")

st.progress(score_final / 100)

data_date = df_p.index[-1].strftime("%Y-%m-%d")
ci = st.columns(3)
ci[0].caption(f"📅 Harga terakhir: {data_date}")
ci[1].caption(f"🗄️ Data DB: {'✅ Ada' if db_row else '❌ Tidak ada'}")
ci[2].caption(f"📰 Berita: {len(news)} artikel")

tabs = st.tabs(["📊 Teknikal", "💰 Fundamental", "🕵️ Bandarmology",
                "📰 Sentiment", "⚠️ Risk", "🌐 Context", "🔢 All 113", "📋 Semua"])

def render_table(data, status_fn=None):
    rows = []
    for k, v in data.items():
        if v is None: continue
        if isinstance(v, (int, float)) and not pd.isna(v):
            val = f"{v:,.2f}" if abs(v) < 1e6 else f"{v:,.0f}"
        else:
            val = str(v)
        status = status_fn(k, v) if status_fn else "—"
        rows.append({"Indicator": k, "Value": val, "Status": status})
    if not rows:
        st.info("Tidak ada data.")
        return
    st.dataframe(pd.DataFrame(rows), use_container_width=True, width="stretch", height=400)

with tabs[0]:
    def tech_s(k, v):
        if "RSI" in k and v:
            if v > 70: return "⚠️ Overbought"
            if v < 30: return "✅ Oversold"
            return "✅ Normal"
        if "MACD_hist" in k and v: return "✅ Bullish" if v > 0 else "❌ Bearish"
        if "ADX" in k and v: return "✅ Trend kuat" if v > 20 else "⚠️ Lemah"
        if "Stoch_K" in k and v: return ("⚠️ Overbought" if v > 80 else ("✅ Oversold" if v < 20 else "✅ Normal"))
        if "Williams_R" in k and v: return ("⚠️ Overbought" if v > -20 else ("✅ Oversold" if v < -80 else "✅ Normal"))
        return "—"
    render_table(indicators, tech_s)

with tabs[1]:
    def fund_s(k, v):
        if k == "PER" and v: return "✅ Murah" if 0 < v < 15 else ("⚠️ Sedang" if v < 25 else "❌ Mahal")
        if k == "PBV" and v: return "✅ Murah" if 0 < v < 2 else "⚠️ Sedang"
        if k == "ROE_%" and v: return "✅ Bagus (>15%)" if v > 15 else ("⚠️ Cukup" if v > 10 else "❌ Rendah")
        if k == "DER" and v: return "✅ Sehat (<1)" if v < 1 else "⚠️ Tinggi"
        if k == "Dividend_Yield_%" and v: return "✅ Menarik (>3%)" if v > 3 else "—"
        return "—"
    render_table(fundamentals, fund_s)

with tabs[2]:
    def band_s(k, v):
        if k == "Foreign_Net" and v: return "✅ Net Buy" if v > 0 else "❌ Net Sell"
        if k == "Spread_%" and v: return "✅ Ketat" if v < 0.5 else "⚠️ Lebar"
        return "—"
    if bandar: render_table(bandar, band_s)
    else: st.warning("⚠️ Data bandarmology tidak ada. Import via 📥 Import Data.")

with tabs[3]:
    st.write("**Sentiment dari berita terkini**")
    render_table(sentiment)
    if news:
        st.subheader("📰 Berita Terbaru")
        for n in news[:10]:
            st.markdown(f"**{n.get('title','?')}**")
            st.caption(f"{n.get('publisher','')} · [link]({n.get('link','#')})")

with tabs[4]:
    risk = {k: v for k, v in indicators.items() if any(x in k for x in ["Volatility", "Drawdown", "Sharpe", "ATR"])}
    render_table(risk)

with tabs[5]:
    st.write("**Harga vs Moving Averages**")
    cs = st.columns(4)
    for col, key in zip(cs, ["MA5", "MA20", "MA50", "MA200"]):
        ma = indicators.get(key)
        if ma:
            diff = (last - ma) / ma * 100
            col.metric(f"vs {key}", f"Rp {ma:,.0f}", f"{diff:+.2f}%")
    st.markdown("---")
    st.write("**Range Support/Resistance (20d)**")
    c1, c2 = st.columns(2)
    if indicators.get("Support_20d"):
        c1.metric("Support 20d", f"Rp {indicators['Support_20d']:,.0f}",
                  f"{(last - indicators['Support_20d'])/indicators['Support_20d']*100:+.2f}%")
    if indicators.get("Resistance_20d"):
        c2.metric("Resistance 20d", f"Rp {indicators['Resistance_20d']:,.0f}",
                  f"{(indicators['Resistance_20d'] - last)/last*100:+.2f}%")

with tabs[6]:
    st.subheader("🔢 Semua Indikator Teknikal (113)")
    st.caption("Menghitung semua indikator dari library `pandas_ta_classic`")
    
    @st.cache_data(ttl=300)
    def all_ta_indicators(tk):
        """Hitung semua indikator pandas_ta_classic."""
        try:
            import pandas_ta_classic as ta
        except ImportError:
            return None, "Library pandas_ta_classic belum terinstall. Jalankan: pip install pandas_ta_classic"
        import yfinance as yf
        df = yf.Ticker(tk).history(period="1y", auto_adjust=False)
        if df.empty:
            return None, "Data kosong"
        try:
            all_ind = ta.Strategy(
                name="All",
                ta=[
                    {"kind": "sma", "length": 20},
                    {"kind": "sma", "length": 50},
                    {"kind": "sma", "length": 200},
                    {"kind": "ema", "length": 12},
                    {"kind": "ema", "length": 26},
                    {"kind": "rsi"},
                    {"kind": "macd"},
                    {"kind": "bbands"},
                    {"kind": "adx"},
                    {"kind": "stoch"},
                    {"kind": "willr"},
                    {"kind": "cci"},
                    {"kind": "roc"},
                    {"kind": "mfi"},
                    {"kind": "obv"},
                    {"kind": "atr"},
                    {"kind": "kst"},
                    {"kind": "trix"},
                    {"kind": "dpo"},
                    {"kind": "aroon"},
                    {"kind": "ui"},
                    {"kind": "vortex"},
                    {"kind": "massi"},
                    {"kind": "eom"},
                    {"kind": "cmf"},
                ]
            )
            df.ta.strategy(all_ind)
            return df, None
        except Exception as e:
            return None, f"Error: {e}"
    
    df_all, err_all = all_ta_indicators(tk_jk)
    if err_all:
        st.error(f"⚠️ {err_all}")
    else:
        last_row = df_all.iloc[-1]
        n_total = len(last_row) - 5  # kurangi OHLCV
        st.metric("Total Indikator Dihitung", f"{n_total}")
        tbl = pd.DataFrame({
            "Indicator": last_row.index[5:],
            "Value": [f"{v:,.4f}" if isinstance(v, (int, float)) and not pd.isna(v) else "—" for v in last_row.iloc[5:]],
        })
        st.dataframe(tbl, use_container_width=True, width="stretch", height=600)
    
    st.markdown("---")
    st.info("💡 Untuk 113 indikator lengkap dengan kategori, buka halaman **39_All_Indicators** atau **40_All_Indicators_Table**.")

with tabs[7]:
    st.subheader("📋 Semua Indikator (Gabungan)")
    combined = {}
    for k, v in indicators.items(): combined[f"[Tech] {k}"] = v
    for k, v in fundamentals.items(): combined[f"[Fund] {k}"] = v
    for k, v in bandar.items(): combined[f"[Bandar] {k}"] = v
    for k, v in sentiment.items(): combined[f"[Sent] {k}"] = v
    render_table(combined)

st.markdown("---")
export = {**{f"TECH_{k}": v for k, v in indicators.items()},
          **{f"FUND_{k}": v for k, v in fundamentals.items()},
          **{f"BANDAR_{k}": v for k, v in bandar.items()},
          **{f"SENT_{k}": v for k, v in sentiment.items()}}
export["_ticker"] = ticker
export["_price"] = last
export["_score"] = score_final
export["_date"] = data_date
exp_df = pd.DataFrame([{"key": k, "value": str(v)} for k, v in export.items()])
st.download_button(
    "📥 Download Analisis (CSV)",
    data=exp_df.to_csv(index=False).encode("utf-8"),
    file_name=f"analyzer_{ticker}_{datetime.now().strftime('%Y%m%d')}.csv",
    mime="text/csv",
)
st.caption("💡 Cache 5 menit. Refresh halaman untuk data terbaru.")
