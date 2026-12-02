import streamlit as st
import yfinance as yf
import pandas as pd
import pandas_ta_classic as ta
import plotly.graph_objects as go
from datetime import date, timedelta, datetime
from curl_cffi import requests as curl_requests

st.title("📉 Pro Technical Indicators")
st.write("Analisis teknikal lanjutan menggunakan library `pandas_ta_classic` (Setara Stockbit Pro).")
st.divider()

# --- PANEL PARAMETER ---
with st.container():
    col1, col2, col3 = st.columns([2, 2, 3])
    
    with col1:
        ticker_input = st.text_input("Kode Saham (tanpa .JK)", value="BBCA").upper()
    
    with col2:
        # Default: 1 Tahun terakhir s/d HARI INI
        default_start = date.today() - timedelta(days=365)
        default_end = date.today()
        
        date_range = st.date_input(
            "Pilih Rentang Periode",
            value=(default_start, default_end),
            max_value=date.today() # Batasi sampai hari ini
        )
        
        if len(date_range) == 2:
            start_date, end_date = date_range
        else:
            start_date, end_date = default_start, default_end
            st.warning("Silakan pilih tanggal mulai dan tanggal selesai.")
            
        st.caption(f"📅 Data ditarik dari **{start_date.strftime('%d %b %Y')}** s/d **{end_date.strftime('%d %b %Y')}** (Hari ini)")

    with col3:
        pilihan_indikator = st.multiselect(
            "Pilih Indikator",
            ["MACD", "RSI", "SMA 20", "SMA 50", "Bollinger Bands", "Volume"],
            default=["MACD", "RSI", "SMA 20"]
        )

st.divider()

@st.cache_data(ttl=300)
def get_data(ticker, start, end):
    try:
        session = curl_requests.Session(impersonate="chrome")
        # Trik: Yahoo `end` bersifat eksklusif, tambah 1 hari
        end_dt = datetime.strptime(end.strftime("%Y-%m-%d"), "%Y-%m-%d")
        end_inclusive = (end_dt + timedelta(days=1)).strftime("%Y-%m-%d")
        
        # Coba metode Ticker().history() (lebih stabil untuk rentang spesifik)
        ticker_obj = yf.Ticker(f"{ticker}.JK", session=session)
        df = ticker_obj.history(start=start.strftime("%Y-%m-%d"), end=end_inclusive, interval="1d", timeout=20)
        
        # Fallback jika kosong
        if df.empty:
            df = yf.download(f"{ticker}.JK", start=start.strftime("%Y-%m-%d"), end=end_inclusive, interval="1d", progress=False, threads=False, session=session)

        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
            
        # PENTING: Buang baris NaN (hari libur / data kosong)
        df = df.dropna(subset=['Close'])
        return df
    except Exception as e:
        st.error(f"Gagal mengambil data: {e}")
        return pd.DataFrame()

if start_date >= end_date:
    st.error("Tanggal mulai harus lebih awal dari tanggal selesai.")
    st.stop()

with st.spinner(f"Menarik data {ticker_input} dari {start_date} sampai {end_date}..."):
    df = get_data(ticker_input, start_date, end_date)

    if df.empty:
        st.error("Data tidak ditemukan. Pastikan kode saham benar dan koneksi internet stabil.")
        st.stop()
        
    if len(df) < 2:
        st.warning(f"Data historis terlalu sedikit ({len(df)} baris). Grafik mungkin tidak muncul sempurna.")

    st.success(f"✅ Berhasil! Data terakhir: **{df.index[-1].strftime('%d %b %Y')}** ({len(df)} baris)")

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
    fig.add_trace(go.Candlestick(x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'].dropna(), name="Harga"))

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
