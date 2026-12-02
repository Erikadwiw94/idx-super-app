import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from curl_cffi import requests as curl_requests
from datetime import date, timedelta, datetime

st.set_page_config(page_title="Bandar Accumulation", page_icon="🕵️", layout="wide")
st.title("🕵️ Bandar Accumulation (Live)")
st.write("Analisis akumulasi/distribusi bandar berdasarkan data harga dan volume (OBV).")
st.divider()

# --- PANEL PARAMETER ---
col1, col2 = st.columns([1, 2])
with col1:
    ticker_input = st.text_input("Kode Saham (tanpa .JK):", value="BBCA").upper()

with col2:
    default_start = date.today() - timedelta(days=180)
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
    
    st.caption(f"📅 Data ditarik dari **{start_date.strftime('%d %b %Y')}** s/d **{end_date.strftime('%d %b %Y')}** (Hari ini)")

st.divider()

# --- PARAMETER SINYAL ---
st.markdown("⚙️ **Parameter Sinyal**")
c1, c2 = st.columns(2)
with c1:
    vol_multiplier = st.slider("Volume Spike Multiplier (× rata-rata)", min_value=1.0, max_value=3.0, value=1.5, step=0.1)
with c2:
    ma_period = st.number_input("Periode MA Volume", min_value=5, max_value=50, value=20)

st.divider()

@st.cache_data(ttl=300)
def get_data(t, start_str, end_str):
    try:
        session = curl_requests.Session(impersonate="chrome")
        df = pd.DataFrame()
        
        # Trik: Yahoo `end` bersifat eksklusif, tambah 1 hari
        end_dt = datetime.strptime(end_str, "%Y-%m-%d")
        end_inclusive = (end_dt + timedelta(days=1)).strftime("%Y-%m-%d")
        
        # METODE 1: Ticker().history() (lebih stabil)
        try:
            ticker_obj = yf.Ticker(f"{t}.JK", session=session)
            df = ticker_obj.history(start=start_str, end=end_inclusive, interval="1d", timeout=20)
        except Exception:
            pass
        
        # METODE 2: Fallback yf.download
        if df.empty:
            try:
                df = yf.download(f"{t}.JK", start=start_str, end=end_inclusive, interval="1d", progress=False, threads=False, session=session)
            except Exception:
                pass
        
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        
        # PENTING: Buang baris NaN
        if not df.empty:
            df = df.dropna(subset=['Close'])
            
        return df
    except Exception as e:
        st.error(f"Error fetching data: {e}")
        return pd.DataFrame()

if start_date >= end_date:
    st.error("Tanggal mulai harus lebih awal dari tanggal selesai.")
    st.stop()

start_str = start_date.strftime('%Y-%m-%d')
end_str = end_date.strftime('%Y-%m-%d')

with st.spinner(f"Menganalisis {ticker_input} dari {start_str} s/d {end_str}..."):
    df = get_data(ticker_input, start_str, end_str)

    if df.empty:
        st.error(f"❌ Tidak ada data untuk {ticker_input} pada rentang tersebut.")
        st.info("💡 Coba: (1) Perlebar rentang tanggal, (2) Ganti saham lain, (3) Tunggu 5 menit jika Yahoo sedang rate-limit.")
        st.stop()
    
    # Info data terakhir
    latest_date = df.index[-1].strftime('%d %b %Y')
    st.success(f"✅ Data berhasil ditarik! Data terakhir: **{latest_date}** ({len(df)} baris)")

    # --- KALKULASI INDIKATOR ---
    df['Vol_MA'] = df['Volume'].rolling(window=ma_period).mean()
    df['Vol_Spike'] = df['Volume'] > (df['Vol_MA'] * vol_multiplier)
    
    # OBV (On-Balance Volume)
    df['OBV'] = (np.sign(df['Close'].diff()) * df['Volume']).fillna(0).cumsum()

    # Deteksi Akumulasi / Distribusi
    df['Price_Change'] = df['Close'].diff()
    df['Status'] = "Netral"
    df.loc[(df['Price_Change'] > 0) & (df['Vol_Spike']), 'Status'] = "Akumulasi"
    df.loc[(df['Price_Change'] < 0) & (df['Vol_Spike']), 'Status'] = "Distribusi"

    # --- RINGKASAN ---
    total_akum = len(df[df['Status'] == "Akumulasi"])
    total_dist = len(df[df['Status'] == "Distribusi"])
    total_spike = len(df[df['Vol_Spike'] == True])
    
    st.subheader(f"📊 Hasil Analisis: {ticker_input}")
    c1, c2, c3 = st.columns(3)
    c1.metric("Hari Akumulasi 🟢", f"{total_akum} Hari")
    c2.metric("Hari Distribusi 🔴", f"{total_dist} Hari")
    c3.metric("Volume Spike 🚀", f"{total_spike} Kali")

    st.divider()

    # --- VISUALISASI (SUBPLOTS) ---
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, 
                        vertical_spacing=0.05, 
                        row_heights=[0.5, 0.25, 0.25],
                        subplot_titles=("Harga Close", f"Volume (MA {ma_period}) & Spike", "On-Balance Volume (OBV)"))

    # 1. Harga
    fig.add_trace(go.Scatter(x=df.index, y=df['Close'], name="Harga", line=dict(color='white', width=2)), row=1, col=1)
    
    akum_days = df[df['Status'] == "Akumulasi"]
    dist_days = df[df['Status'] == "Distribusi"]
    
    if not akum_days.empty:
        fig.add_trace(go.Scatter(x=akum_days.index, y=akum_days['Close'] * 0.98, mode='markers', name='Akumulasi', 
                                 marker=dict(color='lime', size=10, symbol='triangle-up')), row=1, col=1)
    if not dist_days.empty:
        fig.add_trace(go.Scatter(x=dist_days.index, y=dist_days['Close'] * 1.02, mode='markers', name='Distribusi', 
                                 marker=dict(color='red', size=10, symbol='triangle-down')), row=1, col=1)

    # 2. Volume
    colors = ['red' if row['Open'] > row['Close'] else 'green' for index, row in df.iterrows()]
    fig.add_trace(go.Bar(x=df.index, y=df['Volume'], name="Volume", marker_color=colors), row=2, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df['Vol_MA'], name="MA Vol", line=dict(color='orange', width=1.5)), row=2, col=1)

    # 3. OBV
    fig.add_trace(go.Scatter(x=df.index, y=df['OBV'], name="OBV", line=dict(color='cyan')), row=3, col=1)

    fig.update_layout(height=800, xaxis_rangeslider_visible=False, showlegend=True, margin=dict(l=20, r=20, t=40, b=20))
    st.plotly_chart(fig, use_container_width=True)

    # --- TABEL DETAIL ---
    st.write("### 📅 Detail Sinyal (10 Hari Terakhir)")
    display_df = df[['Close', 'Volume', 'Vol_Spike', 'OBV', 'Status']].tail(10).copy()
    display_df.columns = ['Harga', 'Volume', 'Volume Spike?', 'OBV', 'Status Bandar']
    display_df['Harga'] = display_df['Harga'].map('Rp {:,.0f}'.format)
    display_df['Volume'] = display_df['Volume'].map('{:,.0f}'.format)
    display_df['OBV'] = display_df['OBV'].map('{:,.0f}'.format)
    
    st.dataframe(display_df, use_container_width=True)
