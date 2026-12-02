import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas_ta_classic as ta
from curl_cffi import requests as curl_requests
from datetime import date, timedelta

st.title("🕵️ Big Money Tracker (Bandarmology)")
st.write("Lacak akumulasi/distribusi bandar via On-Balance Volume (OBV) & Volume Spike.")
st.divider()

# --- PANEL PARAMETER ---
col1, col2 = st.columns([1, 2])
with col1:
    ticker_input = st.text_input("Kode Saham (tanpa .JK):", value="BBCA").upper()

with col2:
    default_start = date.today() - timedelta(days=365) - timedelta(days=180) # Default 6 bulan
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
        
        # Gunakan Ticker().history() agar lebih stabil
        ticker = yf.Ticker(f"{t}.JK", session=session)
        df = ticker.history(start=start, end=end_inclusive, interval="1d", timeout=20)
        
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
            df = df.dropna(subset=["Close"])
        return df
    except Exception as e:
        return pd.DataFrame()

if start_date >= end_date:
    st.error("Tanggal mulai harus lebih awal dari tanggal selesai.")
    st.stop()

with st.spinner(f"Menganalisis {ticker_input} dari {start_date} s/d {end_date}..."):
    df = get_data(ticker_input, start_date, end_date)

    if df.empty:
        st.error("Gagal menarik data. Kemungkinan IP diblokir Yahoo atau kode saham salah.")
        st.stop()

    # --- HITUNG INDIKATOR BANDARMOLOGY ---
    # 1. On-Balance Volume (OBV)
    df.ta.obv(append=True)
    obv_col = [c for c in df.columns if c.startswith('OBV')][0]

    # 2. Volume MA & Volume Spike (Volume > 2x rata-rata 20 hari)
    df.ta.sma(length=20, append=True) # Ini akan membuat kolom SMA_20 untuk harga
    # Kita buat SMA untuk Volume secara manual
    df['Vol_MA20'] = df['Volume'].rolling(window=20).mean()
    df['Vol_Spike'] = df['Volume'] > (df['Vol_MA20'] * 2) # True jika volume > 2x rata-rata

    # 3. Deteksi Akumulasi/Distribusi
    # Jika harga naik dan OBV naik = Akumulasi
    # Jika harga turun dan OBV turun = Distribusi
    df['Price_Change'] = df['Close'].diff()
    df['OBV_Change'] = df[obv_col].diff()
    
    def get_status(row):
        if pd.isna(row['Price_Change']) or pd.isna(row['OBV_Change']): return "Netral"
        if row['Price_Change'] > 0 and row['OBV_Change'] > 0: return "Akumulasi"
        if row['Price_Change'] < 0 and row['OBV_Change'] < 0: return "Distribusi"
        return "Netral"
        
    df['Status'] = df.apply(get_status, axis=1)

    # --- VISUALISASI ---
    st.subheader(f"📊 Analisis Big Money: {ticker_input}")
    
    # Ringkasan Data
    total_akum = len(df[df['Status'] == "Akumulasi"])
    total_dist = len(df[df['Status'] == "Distribusi"])
    total_spike = len(df[df['Vol_Spike'] == True])
    
    c1, c2, c3 = st.columns(3)
    c1.metric("Hari Akumulasi 🟢", f"{total_akum} Hari")
    c2.metric("Hari Distribusi 🔴", f"{total_dist} Hari")
    c3.metric("Volume Spike 🚀", f"{total_spike} Kali")

    # Grafik Subplots (Harga + Volume + OBV)
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, 
                        vertical_spacing=0.05, 
                        row_heights=[0.5, 0.25, 0.25],
                        subplot_titles=("Harga & SMA 20", "Volume & Spike", "On-Balance Volume (OBV)"))

    # 1. Grafik Harga (Baris 1)
    fig.add_trace(go.Candlestick(x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'].dropna(), name="Harga"), row=1, col=1)
    if 'SMA_20' in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df['SMA_20'], name="SMA 20", line=dict(color='orange', width=1.5)), row=1, col=1)

    # 2. Grafik Volume (Baris 2)
    colors = ['red' if row['Open'] > row['Close'] else 'green' for index, row in df.iterrows()]
    fig.add_trace(go.Bar(x=df.index, y=df['Volume'], name="Volume", marker_color=colors), row=2, col=1)
    
    # Tandai Volume Spike
    spikes = df[df['Vol_Spike'] == True]
    if not spikes.empty:
        fig.add_trace(go.Scatter(x=spikes.index, y=spikes['Volume'], mode='markers', name='Volume Spike', 
                                 marker=dict(color='yellow', size=10, symbol='star')), row=2, col=1)

    # 3. Grafik OBV (Baris 3)
    fig.add_trace(go.Scatter(x=df.index, y=df[obv_col], name="OBV", line=dict(color='purple')), row=3, col=1)

    fig.update_layout(height=800, xaxis_rangeslider_visible=False, showlegend=True, margin=dict(l=20, r=20, t=40, b=20))
    st.plotly_chart(fig, width="stretch")

    # Tabel Data Terakhir
    st.divider()
    st.write("### 10 Hari Terakhir (Deteksi Bandarmology)")
    
    # Filter kolom yang ditampilkan
    display_cols = ['Close', 'Volume', 'Vol_Spike', obv_col, 'Status']
    display_df = df[display_cols].tail(10).copy()
    display_df.columns = ['Harga Close', 'Volume', 'Volume Spike?', 'Nilai OBV', 'Status Bandar']
    
    # Format angka
    display_df['Harga Close'] = display_df['Harga Close'].map('Rp {:,.0f}'.format)
    display_df['Volume'] = display_df['Volume'].map('{:,.0f}'.format)
    display_df['Nilai OBV'] = display_df['Nilai OBV'].map('{:,.0f}'.format)
    
    st.dataframe(display_df, width="stretch")
