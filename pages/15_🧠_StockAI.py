import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from curl_cffi import requests as curl_requests

st.set_page_config(page_title="StockAI", page_icon="🧠", layout="wide")
st.title("🧠 StockAI - Analisis Teknikal & Rekomendasi")
st.write("Analisis teknikal otomatis dengan rekomendasi BUY/SELL/HOLD.")

ticker = st.text_input("Kode Saham (tanpa .JK):", value="BBCA").upper()
periode = st.selectbox("Periode:", ["1 Bulan", "3 Bulan", "6 Bulan", "1 Tahun"], index=3)

periode_map = {"1 Bulan": "1mo", "3 Bulan": "3mo", "6 Bulan": "6mo", "1 Tahun": "1y"}

@st.cache_data(ttl=300)
def get_data(t, p):
    session = curl_requests.Session(impersonate="chrome")
    df = yf.download(f"{t}.JK", period=p, interval="1d", progress=False, threads=False, session=session)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
            df = df.dropna(subset=["Close"])
    return df

if st.button("🔍 Analisis", type="primary"):
    with st.spinner("Mengambil data..."):
        df = get_data(ticker, periode_map[periode])
        if df.empty:
            st.error("Data tidak ditemukan. Coba lagi nanti atau gunakan kode saham lain.")
            st.stop()

        close = df['Close'].dropna().squeeze()
        sma20 = close.rolling(20).mean()
        sma50 = close.rolling(50).mean()
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))

        harga = close.dropna().iloc[-1]
        rsi_val = rsi.iloc[-1] if not pd.isna(rsi.iloc[-1]) else 50
        sma20_val = sma20.iloc[-1] if not pd.isna(sma20.iloc[-1]) else harga
        sma50_val = sma50.iloc[-1] if not pd.isna(sma50.iloc[-1]) else harga

        sinyal = []
        if harga > sma20_val:
            sinyal.append("Harga di atas SMA20 (Bullish)")
        else:
            sinyal.append("Harga di bawah SMA20 (Bearish)")

        if sma20_val > sma50_val:
            sinyal.append("SMA20 > SMA50 (Golden Cross)")
        else:
            sinyal.append("SMA20 < SMA50 (Death Cross)")

        if rsi_val < 30:
            sinyal.append("RSI Oversold (Potensi Rebound)")
        elif rsi_val > 70:
            sinyal.append("RSI Overbought (Potensi Koreksi)")
        else:
            sinyal.append(f"RSI Netral ({rsi_val:.1f})")

        skor = 0
        if harga > sma20_val:
            skor += 1
        if sma20_val > sma50_val:
            skor += 1
        if 30 < rsi_val < 70:
            skor += 1
        if rsi_val < 30:
            skor += 1

        col1, col2 = st.columns([1, 2])
        with col1:
            st.metric("Harga Terakhir", f"Rp {harga:,.0f}")
            st.metric("RSI (14)", f"{rsi_val:.1f}")
            st.metric("SMA 20", f"Rp {sma20_val:,.0f}")
            st.metric("SMA 50", f"Rp {sma50_val:,.0f}")

            if skor >= 3:
                st.success("✅ Rekomendasi: **BUY** (Sinyal Bullish Kuat)")
            elif skor == 2:
                st.info("ℹ️ Rekomendasi: **HOLD** (Sinyal Campuran)")
            else:
                st.warning("⚠️ Rekomendasi: **SELL / AVOID** (Sinyal Bearish)")

            st.write("**Detail Sinyal:**")
            for s in sinyal:
                st.write(f"- {s}")

        with col2:
            fig = go.Figure()
            fig.add_trace(go.Candlestick(
                x=df.index,
                open=df['Open'].squeeze(),
                high=df['High'].squeeze(),
                low=df['Low'].squeeze(),
                close=close,
                name="Harga"
            ))
            fig.add_trace(go.Scatter(x=df.index, y=sma20, name="SMA 20", line=dict(color='orange')))
            fig.add_trace(go.Scatter(x=df.index, y=sma50, name="SMA 50", line=dict(color='blue')))
            fig.update_layout(title=f"{ticker} - {periode}", xaxis_rangeslider_visible=False, height=500)
            st.plotly_chart(fig, width="stretch")
