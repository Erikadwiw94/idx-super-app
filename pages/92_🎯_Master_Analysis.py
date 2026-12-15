import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

st.set_page_config(page_title="Master Analysis", layout="wide")
st.title("🎯 Master Analysis — One Ticker, All Insights")

with st.sidebar:
    st.header("⚙️ Parameter Global")
    ticker = st.text_input("Kode Saham IDX (tanpa .JK):", value="BBCA", key="master_ticker").upper()
    periode = st.selectbox("Periode:", ["1mo", "3mo", "6mo", "1y"], index=2)
    run_btn = st.button("🚀 Analisis Semua", type="primary")

if not run_btn:
    st.info("👈 Masukkan kode saham, lalu klik **Analisis Semua**.")
    st.stop()

# ===== Helper: ambil data harga dengan aman =====
@st.cache_data(ttl=300)
def get_price_data(ticker, periode):
    import yfinance as yf
    df = yf.download(f"{ticker}.JK", period=periode, progress=False, auto_adjust=True)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📈 Harga & Chart", "🔢 Indikator", "🕵️ Bandarmology",
    "📊 Fundamental", "📰 Berita", "🤖 AI Insight"
])

# ===== TAB 1: Harga & Chart =====
with tab1:
    st.subheader(f"Harga {ticker}")
    try:
        data = get_price_data(ticker, periode)
        if not data.empty:
            close = data["Close"].dropna()
            col1, col2, col3 = st.columns(3)
            col1.metric("Harga Terakhir", f"Rp {float(close.iloc[-1]):,.0f}")
            col2.metric("Tertinggi", f"Rp {float(data['High'].max()):,.0f}")
            col3.metric("Terendah", f"Rp {float(data['Low'].min()):,.0f}")
            st.line_chart(close)
            with st.expander("Lihat Data Mentah"):
                st.dataframe(data.tail(20), width="stretch")
        else:
            st.warning(f"Data tidak tersedia untuk {ticker}.JK")
    except Exception as e:
        st.error(f"Error: {e}")

# ===== TAB 2: Indikator Teknikal =====
with tab2:
    st.subheader("Indikator Teknikal")
    try:
        import ta
        data = get_price_data(ticker, periode)
        if not data.empty and len(data) > 50:
            close = data["Close"].dropna()
            rsi = ta.momentum.rsi(close, window=14).iloc[-1]
            macd = ta.trend.macd_diff(close).iloc[-1]
            sma20 = close.rolling(20).mean().iloc[-1]
            sma50 = close.rolling(50).mean().iloc[-1]
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("RSI (14)", f"{rsi:.1f}")
            c2.metric("MACD", f"{macd:.2f}")
            c3.metric("SMA 20", f"Rp {sma20:,.0f}")
            c4.metric("SMA 50", f"Rp {sma50:,.0f}")
            if rsi > 70: st.warning("⚠️ RSI > 70: Overbought")
            elif rsi < 30: st.success("✅ RSI < 30: Oversold (potensi bounce)")
        else:
            st.warning("Data kurang dari 50 baris, tidak bisa hitung SMA50.")
    except ImportError:
        st.error("Library `ta` belum terinstal. Jalankan: `pip install ta`")
    except Exception as e:
        st.error(f"Error: {e}")

# ===== TAB 3: Bandarmology =====
with tab3:
    st.subheader("Bandarmology (Broker Summary)")
    st.caption("Sumber: `jv-idx-mcp` di port 8000")
    if st.button("🔍 Cek Broker Summary", key="btn_broker"):
        with st.spinner("Memanggil MCP server..."):
            try:
                import httpx
                resp = httpx.post(
                    "http://localhost:8000/mcp",
                    json={
                        "jsonrpc": "2.0", "id": 1,
                        "method": "tools/call",
                        "params": {
                            "name": "get_broker_summary",
                            "arguments": {
                                "code": ticker,
                                "start_date": (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d"),
                                "end_date": datetime.now().strftime("%Y-%m-%d"),
                            }
                        }
                    },
                    timeout=30
                )
                data = resp.json()
                if "error" in data:
                    st.error(f"MCP error: {data['error']}")
                else:
                    st.json(data)
            except Exception as e:
                st.error(f"Error: {e}")
                st.info("💡 Pastikan container `jv-idx-mcp` jalan: `docker ps | grep jv-idx-mcp`")

# ===== TAB 4: Fundamental =====
with tab4:
    st.subheader(f"Fundamental {ticker}")
    try:
        import yfinance as yf
        info = yf.Ticker(f"{ticker}.JK").info
        if info:
            c1, c2, c3 = st.columns(3)
            c1.metric("P/E Ratio", info.get("trailingPE", "N/A"))
            c2.metric("P/B Ratio", info.get("priceToBook", "N/A"))
            c3.metric("Market Cap", f"Rp {info.get('marketCap', 0)/1e12:,.2f} T")
            c1.metric("ROE", f"{(info.get('returnOnEquity', 0) or 0)*100:.2f}%")
            c2.metric("Dividend Yield", f"{(info.get('dividendYield', 0) or 0)*100:.2f}%")
            c3.metric("Sektor", info.get("sector", "N/A"))
        else:
            st.warning("Data fundamental tidak tersedia.")
    except Exception as e:
        st.error(f"Error: {e}")

# ===== TAB 5: Berita =====
with tab5:
    st.subheader(f"Berita {ticker}")
    try:
        import yfinance as yf
        news = yf.Ticker(f"{ticker}.JK").news
        if news:
            for item in news[:10]:
                st.markdown(f"**{item.get('title', 'Tanpa judul')}**")
                st.caption(f"{item.get('publisher', '')} · {item.get('link', '')}")
                st.divider()
        else:
            st.info("Tidak ada berita terbaru.")
    except Exception as e:
        st.error(f"Error: {e}")

# ===== TAB 6: AI Insight =====
with tab6:
    st.subheader(f"AI Insight {ticker}")
    st.caption("Sumber: Hermes Agent CLI")
    if st.button("🤖 Tanya AI", key="btn_ai"):
        with st.spinner("Hermes sedang menganalisis... (bisa 1-2 menit)"):
            try:
                import subprocess, os
                env = os.environ.copy()
                env_file = "/home/server/hermes-agent/.env"
                if os.path.exists(env_file):
                    with open(env_file) as f:
                        for line in f:
                            if "=" in line and not line.startswith("#"):
                                k, v = line.strip().split("=", 1)
                                env[k.strip()] = v.strip()
                result = subprocess.run(
                    ["/home/server/hermes-agent/.venv/bin/python", "-m", "hermes_cli.main",
                     "-z", f"Analisis singkat saham {ticker} dalam 3 kalimat", "--yolo"],
                    cwd="/home/server/hermes-agent",
                    capture_output=True, text=True, timeout=180, env=env
                )
                st.markdown(result.stdout or f"⚠️ {result.stderr[:500]}")
            except Exception as e:
                st.error(f"Error: {e}")
