import streamlit as st
import yfinance as yf
import pandas as pd
import pandas_ta_classic as ta
from curl_cffi import requests as curl_requests
from datetime import date, timedelta

st.title("🔢 Dashboard Indikator (Mode Angka)")
st.write("Melihat nilai terkini dari puluhan indikator tanpa membaca grafik.")
st.divider()

# --- PANEL PARAMETER ---
col1, col2 = st.columns([1, 2])
with col1:
    ticker_input = st.text_input("Kode Saham (tanpa .JK):", value="BBCA").upper()

with col2:
    default_start = date(2024, 11, 28) - timedelta(days=365)
    default_end = date(2026, 11, 28)
    
    date_range = st.date_input(
        "Pilih Rentang Periode:",
        value=(default_start, default_end),
        max_value=date(2026, 11, 28)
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
        
        # Tentukan interval berdasarkan panjang rentang hari
        days_diff = (end - start).days
        if days_diff <= 30:
            interval = "1d" # Harian
        elif days_diff <= 365:
            interval = "1d" # Tetap harian agar akurat
        else:
            interval = "1d" # Tetap harian, yfinance sanggup handle data panjang
            
        # Tambah 1 hari agar tanggal akhir inklusif
        end_inclusive = end + timedelta(days=1)
        
        ticker = yf.Ticker(f"{t}.JK", session=session)
        df = ticker.history(start=start, end=end_inclusive, interval=interval, timeout=20)
        
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return df, interval
    except Exception as e:
        return pd.DataFrame(), "1d"

if start_date >= end_date:
    st.error("Tanggal mulai harus lebih awal dari tanggal selesai.")
    st.stop()

with st.spinner(f"Menarik data {ticker_input} dari {start_date} s/d {end_date}..."):
    df, interval_used = get_data(ticker_input, start_date, end_date)

    if df.empty:
        st.error("Gagal menarik data. Kemungkinan IP diblokir Yahoo atau kode saham salah.")
        st.stop()
        
    if len(df) < 200:
        st.warning(f"Data historis hanya {len(df)} baris. Indikator jangka panjang (SMA 200) mungkin tidak akurat atau kosong. Coba rentang tanggal yang lebih lebar.")

    # Hitung Indikator
    df.ta.sma(length=20, append=True)
    df.ta.sma(length=50, append=True)
    df.ta.sma(length=200, append=True)
    df.ta.ema(length=20, append=True)
    df.ta.rsi(length=14, append=True)
    df.ta.macd(append=True)
    df.ta.bbands(length=20, std=2, append=True)
    df.ta.atr(length=14, append=True)
    
    # Ambil baris terakhir (nilai terkini)
    latest = df.iloc[-1]
    prev = df.iloc[-2] if len(df) > 1 else latest

    st.subheader(f"📊 Nilai Indikator Terkini: {ticker_input}")
    st.caption(f"Periode: {start_date.strftime('%d %b %Y')} - {end_date.strftime('%d %b %Y')} | Interval: {interval_used}")

    # Tampilkan dalam bentuk metrik
    c1, c2, c3, c4 = st.columns(4)
    
    # Harga
    price = latest['Close']
    change = ((price - prev['Close']) / prev['Close']) * 100
    c1.metric("Harga Penutupan", f"Rp {price:,.0f}", f"{change:.2f}%")
    
    # RSI
    rsi_col = [c for c in df.columns if c.startswith('RSI_')]
    if rsi_col:
        rsi_val = latest[rsi_col[0]]
        status = "Overbought" if rsi_val > 70 else "Oversold" if rsi_val < 30 else "Netral"
        c2.metric("RSI (14)", f"{rsi_val:.2f}", status)

    # SMA 20 & 50
    if 'SMA_20' in df.columns and pd.notna(latest['SMA_20']):
        c3.metric("SMA 20", f"Rp {latest['SMA_20']:,.0f}")
    if 'SMA_50' in df.columns and pd.notna(latest['SMA_50']):
        c4.metric("SMA 50", f"Rp {latest['SMA_50']:,.0f}")

    c5, c6, c7, c8 = st.columns(4)
    if 'SMA_200' in df.columns and pd.notna(latest['SMA_200']):
        c5.metric("SMA 200", f"Rp {latest['SMA_200']:,.0f}")
    if 'EMA_20' in df.columns and pd.notna(latest['EMA_20']):
        c6.metric("EMA 20", f"Rp {latest['EMA_20']:,.0f}")
    if 'ATRr_14' in df.columns and pd.notna(latest['ATRr_14']):
        c7.metric("ATR (14)", f"{latest['ATRr_14']:.2f}")

    # MACD
    macd_col = [c for c in df.columns if c.startswith('MACD_')]
    macds_col = [c for c in df.columns if c.startswith('MACDs_')]
    if macd_col and macds_col:
        c8.metric("MACD", f"{latest[macd_col[0]]:.2f}", f"Sig: {latest[macds_col[0]]:.2f}")

    st.divider()
    st.write("### Tabel Lengkap Indikator (5 Baris Terakhir)")
    # Tampilkan tabel dataframe agar rapi
    st.dataframe(df.tail(5).style.format(precision=2), width="stretch")
