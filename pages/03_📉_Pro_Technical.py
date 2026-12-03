import streamlit as st
import pandas as pd
import pandas_ta_classic as ta
import plotly.graph_objects as go
from datetime import date, timedelta, datetime
import requests
import time

st.set_page_config(page_title="Pro Technical", page_icon="📉", layout="wide")
st.title("📉 Pro Technical Indicators")
st.write("Analisis teknikal lanjutan menggunakan library `pandas_ta_classic` (Setara Stockbit Pro).")
st.divider()

# --- PANEL PARAMETER ---
with st.container():
    col1, col2, col3 = st.columns([2, 2, 3])
    with col1:
        ticker_input = st.text_input("Kode Saham (tanpa .JK)", value="BBCA").upper()
    with col2:
        default_start = date.today() - timedelta(days=365)
        default_end = date.today()
        date_range = st.date_input("Pilih Rentang Periode", value=(default_start, default_end), max_value=date.today())
        if len(date_range) == 2:
            start_date, end_date = date_range
        else:
            start_date, end_date = default_start, default_end
        st.caption(f"📅 Data ditarik dari **{start_date.strftime('%d %b %Y')}** s/d **{end_date.strftime('%d %b %Y')}**")
    with col3:
        pilihan_indikator = st.multiselect("Pilih Indikator", ["MACD", "RSI", "SMA 20", "SMA 50", "Bollinger Bands", "Volume"], default=["MACD", "RSI", "SMA 20"])

st.divider()

@st.cache_data(ttl=300)
def fetch_yahoo_chart(ticker, start_dt, end_dt):
    """
    Menembak API Chart Yahoo Finance langsung (tanpa library yfinance).
    Ini 100% kebal dari monkey patch dan blokir library.
    """
    # Konversi tanggal ke Unix timestamp
    start_ts = int(datetime.combine(start_dt, datetime.min.time()).timestamp())
    end_ts = int(datetime.combine(end_dt, datetime.min.time()).timestamp()) + 86400  # +1 hari
    
    # Coba beberapa endpoint Yahoo (query1, query2)
    endpoints = [
        f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}.JK?period1={start_ts}&period2={end_ts}&interval=1d",
        f"https://query2.finance.yahoo.com/v8/finance/chart/{ticker}.JK?period1={start_ts}&period2={end_ts}&interval=1d",
    ]
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
    }
    
    for url in endpoints:
        try:
            r = requests.get(url, headers=headers, timeout=15)
            if r.status_code != 200:
                continue
            
            data = r.json()
            if "chart" not in data or "result" not in data["chart"] or not data["chart"]["result"]:
                continue
            
            result = data["chart"]["result"][0]
            timestamps = result.get("timestamp", [])
            quotes = result.get("indicators", {}).get("quote", [{}])[0]
            
            if not timestamps or not quotes.get("close"):
                continue
            
            df = pd.DataFrame({
                "Open": quotes.get("open"),
                "High": quotes.get("high"),
                "Low": quotes.get("low"),
                "Close": quotes.get("close"),
                "Volume": quotes.get("volume"),
            }, index=pd.to_datetime(timestamps, unit="s"))
            
            df = df.dropna(subset=['Close'])
            
            if len(df) > 0:
                return df, f"Yahoo Chart API ({url.split('//')[1].split('/')[0]})"
        except Exception:
            continue
    
    return pd.DataFrame(), "GAGAL"

if start_date >= end_date:
    st.error("Tanggal mulai harus lebih awal dari tanggal selesai.")
    st.stop()

with st.spinner(f"Menarik data {ticker_input} dari {start_date} s/d {end_date}..."):
    df, method = fetch_yahoo_chart(ticker_input, start_date, end_date)

    if df.empty:
        st.error("❌ Data tidak ditemukan dari Yahoo Finance Chart API.")
        st.warning("**Kemungkinan Penyebab:**")
        st.markdown("""
        1. **Kode saham salah** (misal: `BBCA` bukan `BBCA.JK`).
        2. **Yahoo Finance benar-benar memblokir IP server Anda** (rate-limit ekstrem).
        3. **Saham tidak aktif / delisting**.
        
        **Solusi:**
        - Ganti ke saham lain: `BBRI`, `TLKM`, `ASII`, `BMRI`.
        - Tunggu 10-30 menit jika IP diblokir.
        - Gunakan halaman **📊 Fundamental UI** (data Excel lokal).
        - Gunakan **🚀 Potential Gainers** (data hasil scan tersimpan).
        """)
        st.stop()
        
    if len(df) < 2:
        st.warning(f"Data historis sangat sedikit ({len(df)} baris).")

    st.success(f"✅ Data terakhir: **{df.index[-1].strftime('%d %b %Y')}** ({len(df)} baris) | Sumber: {method}")

    # --- HITUNG INDIKATOR ---
    if "MACD" in pilihan_indikator:
        df.ta.macd(append=True)
    if "RSI" in pilihan_indikator:
        df.ta.rsi(length=14, append=True)
    if "SMA 20" in pilihan_indikator:
        df.ta.sma(length=20, append=True)
    if "SMA 50" in pilihan_indikator:
        df.ta.sma(length=50, append=True)
    if "Bollinger Bands" in pilihan_indikator:
        df.ta.bbands(length=20, std=2, append=True)

    # --- GRAFIK UTAMA ---
    st.subheader(f"📊 Grafik {ticker_input} ({start_date.strftime('%d %b %Y')} - {end_date.strftime('%d %b %Y')})")
    
    fig = go.Figure()
    fig.add_trace(go.Candlestick(x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'], name="Harga"))

    if "SMA 20" in pilihan_indikator and 'SMA_20' in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df['SMA_20'], name="SMA 20", line=dict(color='orange', width=1.5)))
    if "SMA 50" in pilihan_indikator and 'SMA_50' in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df['SMA_50'], name="SMA 50", line=dict(color='blue', width=1.5)))
    if "Bollinger Bands" in pilihan_indikator:
        bbu_col = [c for c in df.columns if c.startswith('BBU_')]
        bbl_col = [c for c in df.columns if c.startswith('BBL_')]
        if bbu_col and bbl_col:
            fig.add_trace(go.Scatter(x=df.index, y=df[bbu_col[0]], name="Upper BB", line=dict(color='rgba(173, 216, 230, 0.5)', width=1)))
            fig.add_trace(go.Scatter(x=df.index, y=df[bbl_col[0]], name="Lower BB", line=dict(color='rgba(173, 216, 230, 0.5)', width=1), fill='tonexty'))

    fig.update_layout(
        xaxis_rangeslider_visible=False,
        height=500,
        margin=dict(l=20, r=20, t=20, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig, use_container_width=True)

    # --- GRAFIK INDIKATOR TAMBAHAN ---
    if "RSI" in pilihan_indikator:
        st.subheader("📉 Relative Strength Index (RSI)")
        fig_rsi = go.Figure()
        rsi_col = [c for c in df.columns if c.startswith('RSI_')]
        if rsi_col:
            fig_rsi.add_trace(go.Scatter(x=df.index, y=df[rsi_col[0]], name="RSI", line=dict(color='purple')))
            fig_rsi.add_hline(y=70, line_dash="dash", line_color="red", annotation_text="Overbought (70)")
            fig_rsi.add_hline(y=30, line_dash="dash", line_color="green", annotation_text="Oversold (30)")
            fig_rsi.update_layout(height=250, margin=dict(l=20, r=20, t=20, b=20))
            st.plotly_chart(fig_rsi, use_container_width=True)

    if "MACD" in pilihan_indikator:
        st.subheader("📊 MACD (Moving Average Convergence Divergence)")
        fig_macd = go.Figure()
        macd_col = [c for c in df.columns if c.startswith('MACD_') and 'MACDs' not in c and 'MACDh' not in c]
        signal_col = [c for c in df.columns if c.startswith('MACDs_')]
        hist_col = [c for c in df.columns if c.startswith('MACDh_')]
        
        if macd_col and signal_col and hist_col:
            fig_macd.add_trace(go.Scatter(x=df.index, y=df[macd_col[0]], name="MACD Line", line=dict(color='blue')))
            fig_macd.add_trace(go.Scatter(x=df.index, y=df[signal_col[0]], name="Signal Line", line=dict(color='orange')))
            fig_macd.add_trace(go.Bar(x=df.index, y=df[hist_col[0]], name="Histogram", marker_color='gray'))
            fig_macd.update_layout(height=250, margin=dict(l=20, r=20, t=20, b=20))
            st.plotly_chart(fig_macd, use_container_width=True)

    if "Volume" in pilihan_indikator:
        st.subheader("📊 Volume Transaksi")
        fig_vol = go.Figure()
        colors = ['red' if row['Open'] > row['Close'] else 'green' for index, row in df.iterrows()]
        fig_vol.add_trace(go.Bar(x=df.index, y=df['Volume'], name="Volume", marker_color=colors))
        fig_vol.update_layout(height=250, margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig_vol, use_container_width=True)
