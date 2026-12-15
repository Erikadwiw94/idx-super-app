import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
from curl_cffi import requests as curl_requests
import pandas as pd
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

# Konfigurasi halaman dasar
st.set_page_config(page_title="Live Price", page_icon="⚡", layout="wide")

# Auto-refresh setiap 15.000 milidetik (15 detik)
st_autorefresh(interval=15 * 1000, key="live_price_refresh")

st.title("⚡ Live Price Monitor (Real-Time)")
st.write("Data harga intraday yang terus diperbarui secara otomatis setiap 15 detik.")
st.divider()

# --- PARAMETER ---
col1, col2 = st.columns([1, 3])
with col1:
    ticker = st.text_input("Kode Saham (tanpa .JK):", value="BBCA").upper()
with col2:
    st.markdown("<br>", unsafe_allow_html=True)
    st.info(f"⏱️ Terakhir diperbarui: **{datetime.now().strftime('%H:%M:%S')}**")

# --- FUNGSI AMBIL DATA (CACHE 10 DETIK) ---
@st.cache_data(ttl="10s") # Caching sangat singkat agar data selalu segar
def get_live_data(t):
    try:
        session = curl_requests.Session(impersonate="chrome")
        # Mengambil data intraday (1 menit) selama 1 hari terakhir
        df = yf.download(f"{t}.JK", period="1d", interval="1m", progress=False, threads=False, session=session)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
            df = df.dropna(subset=["Close"])
        return df
    except Exception as e:
        return pd.DataFrame()

# --- LOGIKA UTAMA ---
with st.spinner(f"Menarik data live untuk {ticker}..."):
    df = get_live_data(ticker)

if df.empty:
    st.error(f"Data live untuk {ticker} tidak ditemukan. Kemungkinan pasar sedang tutup, atau Yahoo Finance memblokir koneksi.")
else:
    # Ambil harga terakhir
    latest = df.iloc[-1]
    prev_close = df.iloc[0]['Close']
    current_price = latest['Close']
    
    change = current_price - prev_close
    pct_change = (change / prev_close) * 100
    
    # Tampilkan Metrik
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Harga Terakhir", f"Rp {current_price:,.0f}", f"{pct_change:.2f}%")
    c2.metric("Tertinggi Hari Ini", f"Rp {df['High'].max():,.0f}")
    c3.metric("Terendah Hari Ini", f"Rp {df['Low'].min():,.0f}")
    c4.metric("Total Volume", f"{df['Volume'].sum():,.0f}")
    
    st.divider()
    
    # Tampilkan Grafik Intraday
    st.markdown(f"### 📈 Grafik Intraday ({ticker})")
    
    fig = go.Figure()
    # Area Chart untuk Close Price
    fig.add_trace(go.Scatter(
        x=df.index, 
        y=df['Close'], 
        mode='lines',
        name='Harga',
        line=dict(color='#00CC96', width=2),
        fill='tozeroy',
        fillcolor='rgba(0, 204, 150, 0.1)'
    ))
    
    fig.update_layout(
        height=400,
        margin=dict(l=0, r=0, t=10, b=0),
        xaxis_title="Waktu",
        yaxis_title="Harga (Rp)",
        yaxis=dict(tickformat=",.0f")
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Tabel Data Mentah
    with st.expander("Lihat Data Mentah (1 Menit)"):
        st.dataframe(df.sort_index(ascending=False), use_container_width=True)
