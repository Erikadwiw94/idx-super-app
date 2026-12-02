import streamlit as st
import yfinance as yf
import pandas as pd
import pandas_ta_classic as ta
import plotly.graph_objects as go
from curl_cffi import requests as curl_requests
from datetime import date, timedelta

st.set_page_config(layout="wide", page_title="Saham Analyze", page_icon="📈")

st.title("📈 Saham Analyze (Deep Dive)")
st.write("Analisis komprehensif: Fundamental, Teknikal, dan Sinyal Trading.")
st.divider()

# --- PANEL PARAMETER ---
col1, col2 = st.columns([1, 2])
with col1:
    ticker_input = st.text_input("Kode Saham (tanpa .JK):", value="BBCA").upper()

with col2:
    default_start = date.today() - timedelta(days=365) - timedelta(days=365)
    default_end = date.today()
    
    date_range = st.date_input(
        "Pilih Rentang Periode:",
        value=(default_start, default_end),
        max_value=date.today()
    )
    
    if len(date_range) == 2:
        start_date, end_date = date_range
    else:
        start_date, end_date = default_start, default_end
        st.warning("Silakan pilih tanggal mulai dan tanggal selesai.")

st.divider()

@st.cache_data(ttl=300)
def get_data(t, start, end):
    try:
        session = curl_requests.Session(impersonate="chrome")
        end_inclusive = end + timedelta(days=1)
        
        # Ambil harga historis
        ticker = yf.Ticker(f"{t}.JK", session=session)
        df = ticker.history(start=start, end=end_inclusive, interval="1d", timeout=20)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
            
            df = df.dropna(subset=["Close"])
        # Ambil info fundamental
        info = ticker.info
        if not info: info = {}
        
        return df, info
    except Exception as e:
        return pd.DataFrame(), {}

if start_date >= end_date:
    st.error("Tanggal mulai harus lebih awal dari tanggal selesai.")
    st.stop()

with st.spinner(f"Menganalisis {ticker_input}..."):
    df, info = get_data(ticker_input, start_date, end_date)

    if df.empty:
        st.error("Data tidak ditemukan. Kemungkinan IP diblokir Yahoo atau kode saham salah.")
        st.stop()

    # --- 1. RINGKASAN FUNDAMENTAL ---
    st.subheader(f"🏢 Profil Perusahaan: {info.get('longName', ticker_input)}")
    
    f1, f2, f3, f4 = st.columns(4)
    f1.metric("Sektor", info.get('sector', 'N/A'))
    f2.metric("Industri", info.get('industry', 'N/A'))
    f3.metric("Market Cap", f"Rp {info.get('marketCap', 0)/1e12:.2f} T" if info.get('marketCap') else "N/A")
    f4.metric("Dividend Yield", f"{info.get('dividendYield', 0)*100:.2f}%" if info.get('dividendYield') else "N/A")

    val1, val2, val3, val4 = st.columns(4)
    val1.metric("PER (Valuasi)", f"{info.get('trailingPE', 0):.2f}" if info.get('trailingPE') else "N/A")
    val2.metric("PBV", f"{info.get('priceToBook', 0):.2f}" if info.get('priceToBook') else "N/A")
    val3.metric("ROE", f"{info.get('returnOnEquity', 0)*100:.2f}%" if info.get('returnOnEquity') else "N/A")
    val4.metric("DER", f"{info.get('debtToEquity', 0):.2f}" if info.get('debtToEquity') else "N/A")

    st.divider()

    # --- 2. ANALISIS TEKNIKAL ---
    st.subheader("📊 Analisis Teknikal & Sinyal")
    
    # Hitung Indikator
    df.ta.sma(length=20, append=True)
    df.ta.sma(length=50, append=True)
    df.ta.rsi(length=14, append=True)
    df.ta.macd(append=True)
    
    latest = df.iloc[-1]
    prev = df.iloc[-2] if len(df) > 1 else latest
    
    # Sinyal Sederhana
    close = latest['Close']
    ma20 = latest.get('SMA_20', close)
    ma50 = latest.get('SMA_50', close)
    rsi = latest.get('RSI_14', 50)
    
    t1, t2, t3, t4 = st.columns(4)
    t1.metric("Harga Terakhir", f"Rp {close:,.0f}", f"{((close-prev['Close'])/prev['Close']*100):.2f}%")
    t2.metric("RSI (14)", f"{rsi:.1f}", "Overbought" if rsi > 70 else "Oversold" if rsi < 30 else "Netral")
    t3.metric("SMA 20", f"Rp {ma20:,.0f}", "Bullish" if close > ma20 else "Bearish")
    t4.metric("SMA 50", f"Rp {ma50:,.0f}", "Bullish" if close > ma50 else "Bearish")

    # Kesimpulan Sinyal
    st.write("### 📡 Kesimpulan Sinyal")
    if close > ma20 and ma20 > ma50 and rsi < 70:
        st.success("🟢 **STRONG BUY / BULLISH**: Harga di atas MA20 & MA50, tren naik kuat. RSI belum overbought.")
    elif close > ma20 and rsi > 70:
        st.warning("🟡 **HOLD / WAIT**: Tren naik, tetapi RSI sudah Overbought (rawan koreksi).")
    elif close < ma20 and ma20 < ma50:
        st.error("🔴 **SELL / BEARISH**: Harga di bawah MA20 & MA50, tren turun.")
    else:
        st.info("⚪ **NETRAL**: Pasar sedang konsolidasi / sideways.")

    st.divider()

    # --- 3. GRAFIK HARGA ---
    st.subheader("📈 Grafik Pergerakan Harga")
    fig = go.Figure()
    
    # Candlestick
    fig.add_trace(go.Candlestick(x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'].dropna(), name="Harga"))
    
    # Moving Averages
    if 'SMA_20' in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df['SMA_20'], name="SMA 20", line=dict(color='orange', width=1.5)))
    if 'SMA_50' in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df['SMA_50'], name="SMA 50", line=dict(color='cyan', width=1.5)))

    fig.update_layout(height=500, xaxis_rangeslider_visible=False, margin=dict(l=20, r=20, t=20, b=20))
    st.plotly_chart(fig, width="stretch")
