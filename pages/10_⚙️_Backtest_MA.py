import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from curl_cffi import requests as curl_requests
from datetime import date, timedelta

st.title("⚙️ Backtest Strategi MA Crossover")
st.write("Uji strategi Moving Average Crossover (Golden Cross / Death Cross) pada saham IDX.")
st.divider()

# --- PANEL PARAMETER ---
col1, col2 = st.columns([1, 2])
with col1:
    ticker_input = st.text_input("Kode Saham (tanpa .JK):", value="BBCA").upper()

with col2:
    default_start = date.today() - timedelta(days=365*2)
    default_end = date.today()
    date_range = st.date_input(
        "Pilih Rentang Periode Backtest:",
        value=(default_start, default_end),
        max_value=date.today()
    )
    
    if len(date_range) == 2:
        start_date, end_date = date_range
    else:
        start_date, end_date = default_start, default_end
        st.warning("Silakan pilih tanggal mulai dan tanggal selesai.")

c1, c2, c3 = st.columns([1, 1, 1])
with c1:
    ma_fast = st.number_input("MA Cepat (Fast MA):", min_value=5, max_value=100, value=20)
with c2:
    ma_slow = st.number_input("MA Lambat (Slow MA):", min_value=20, max_value=200, value=50)
with c3:
    st.markdown("<br>", unsafe_allow_html=True)
    tombol = st.button("🚀 Jalankan Backtest", type="primary", use_container_width=True)

st.divider()

@st.cache_data(ttl=300)
def get_data(t, start_str, end_str):
    try:
        session = curl_requests.Session(impersonate="chrome")
        end_dt = pd.to_datetime(end_str)
        end_inclusive = (end_dt + timedelta(days=1)).strftime('%Y-%m-%d')
        
        df = pd.DataFrame()
        
        # Metode 1: yf.download
        try:
            df = yf.download(f"{t}.JK", start=start_str, end=end_inclusive, interval="1d", progress=False, threads=False, session=session)
        except Exception:
            pass
            
        # Metode 2: Ticker().history()
        if df.empty:
            try:
                ticker = yf.Ticker(f"{t}.JK", session=session)
                df = ticker.history(start=start_str, end=end_inclusive, interval="1d", timeout=20)
            except Exception:
                pass
                
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
            
        if not df.empty:
            df = df.dropna(subset=['Close'])
            
        return df
    except Exception as e:
        return pd.DataFrame()

if tombol:
    if start_date >= end_date:
        st.error("Tanggal mulai harus lebih awal dari tanggal selesai.")
        st.stop()
    if ma_fast >= ma_slow:
        st.error("MA Cepat harus lebih kecil dari MA Lambat.")
        st.stop()

    start_str = start_date.strftime('%Y-%m-%d')
    end_str = end_date.strftime('%Y-%m-%d')

    with st.spinner(f"Menjalankan backtest {ticker_input}..."):
        df = get_data(ticker_input, start_str, end_str)

        if df.empty:
            st.error("Data tidak ditemukan. Kemungkinan IP diblokir Yahoo atau kode saham salah.")
            st.info("💡 Saran: Coba pilih rentang tanggal yang lebih lebar (misal 1 tahun terakhir).")
            st.stop()

        if len(df) < ma_slow:
            st.error(f"Data historis terlalu pendek ({len(df)} hari). Untuk menggunakan MA {ma_slow}, Anda butuh minimal {ma_slow} hari data.")
            st.stop()

        # --- HITUNG INDIKATOR & SINYAL ---
        df[f'MA_{ma_fast}'] = df['Close'].rolling(window=ma_fast).mean()
        df[f'MA_{ma_slow}'] = df['Close'].rolling(window=ma_slow).mean()
        
        df['Signal'] = np.where(df[f'MA_{ma_fast}'] > df[f'MA_{ma_slow}'], 1, 0)
        df['Position'] = df['Signal'].shift(1)
        
        df['Market_Return'] = df['Close'].pct_change().fillna(0)
        df['Strategy_Return'] = (df['Position'] * df['Market_Return']).fillna(0)
        
        df['Market_Equity'] = (1 + df['Market_Return']).cumprod() * 100
        df['Strategy_Equity'] = (1 + df['Strategy_Return']).cumprod() * 100
        
        df['Cross'] = df['Signal'].diff()
        golden_cross = df[df['Cross'] == 1]
        death_cross = df[df['Cross'] == -1]

        # --- METRIK PERFORMA ---
        total_strategy_return = (df['Strategy_Equity'].iloc[-1] - 100)
        total_market_return = (df['Market_Equity'].iloc[-1] - 100)
        
        st.subheader(f"📊 Hasil Backtest: {ticker_input}")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Return Strategi", f"{total_strategy_return:.2f}%")
        m2.metric("Return Buy & Hold", f"{total_market_return:.2f}%")
        m3.metric("Jumlah Trade", f"{len(golden_cross)} Kali")
        
        rolling_max = df['Strategy_Equity'].cummax()
        drawdown = (df['Strategy_Equity'] - rolling_max) / rolling_max
        max_dd = drawdown.min() * 100
        m4.metric("Max Drawdown", f"{max_dd:.2f}%")

        st.divider()

        # --- GRAFIK HARGA & SINYAL ---
        st.subheader("📈 Grafik Sinyal (Golden Cross / Death Cross)")
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(x=df.index, y=df['Close'], name="Harga Close", line=dict(color='white', width=1)))
        fig.add_trace(go.Scatter(x=df.index, y=df[f'MA_{ma_fast}'], name=f"MA {ma_fast}", line=dict(color='orange', width=1.5)))
        fig.add_trace(go.Scatter(x=df.index, y=df[f'MA_{ma_slow}'], name=f"MA {ma_slow}", line=dict(color='cyan', width=1.5)))
        
        if not golden_cross.empty:
            fig.add_trace(go.Scatter(x=golden_cross.index, y=golden_cross['Close'] * 0.98, mode='markers', name='Golden Cross (Beli)', 
                                     marker=dict(color='lime', size=12, symbol='triangle-up')))
        if not death_cross.empty:
            fig.add_trace(go.Scatter(x=death_cross.index, y=death_cross['Close'] * 1.02, mode='markers', name='Death Cross (Jual)', 
                                     marker=dict(color='red', size=12, symbol='triangle-down')))

        fig.update_layout(height=500, xaxis_rangeslider_visible=False, margin=dict(l=20, r=20, t=20, b=20))
        st.plotly_chart(fig, use_container_width=True)

        # --- GRAFIK EQUITY CURVE ---
        st.subheader("📉 Equity Curve (Pertumbuhan Modal)")
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(x=df.index, y=df['Strategy_Equity'], name="Strategi MA Crossover", line=dict(color='lime', width=2)))
        fig2.add_trace(go.Scatter(x=df.index, y=df['Market_Equity'], name="Buy & Hold", line=dict(color='gray', width=2, dash='dash')))
        fig2.update_layout(height=400, margin=dict(l=20, r=20, t=20, b=20), yaxis_title="Nilai Aset (Awal = 100)")
        st.plotly_chart(fig2, use_container_width=True)
