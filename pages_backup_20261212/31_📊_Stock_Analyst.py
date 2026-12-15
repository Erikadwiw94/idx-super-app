import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from curl_cffi import requests as curl_requests
from datetime import date, timedelta, datetime
import os

st.set_page_config(page_title="Stock Analyst", page_icon="📊", layout="wide")

st.title("📊 Stock Analyst (Native Streamlit)")
st.write("Analisis komprehensif untuk Investasi Jangka Panjang & Trading.")
st.divider()

col1, col2, col3 = st.columns([2, 2, 1])
with col1:
    ticker_input = st.text_input("Kode Saham (tanpa .JK):", value="BBCA").upper().replace(".JK", "").strip()
with col2:
    mode = st.selectbox("Analysis Mode:", ["Investasi Jangka Panjang", "Trading"])
with col3:
    st.markdown("<br>", unsafe_allow_html=True)
    tombol = st.button("🔍 Analyze", type="primary", use_container_width=True)

st.divider()

EXCEL_PATH = "/home/server/idx-fundamental-analysis/Fundamental_IDX_Full.xlsx"

@st.cache_data(ttl=300)
def get_local_fundamental(ticker):
    if os.path.exists(EXCEL_PATH):
        try:
            df_fund = pd.read_excel(EXCEL_PATH)
            row = df_fund[df_fund['Ticker'] == ticker]
            if not row.empty:
                return row.iloc[0].to_dict()
        except Exception:
            pass
    return None

@st.cache_data(ttl=300)
def get_data(t):
    try:
        session = curl_requests.Session(impersonate="chrome")
        df = pd.DataFrame()
        info = {}
        
        try:
            df = yf.download(f"{t}.JK", period="2y", interval="1d", progress=False, threads=False, session=session)
        except Exception:
            pass
            
        if df.empty:
            try:
                ticker = yf.Ticker(f"{t}.JK", session=session)
                df = ticker.history(period="2y", interval="1d", timeout=10)
            except Exception:
                pass

        if not df.empty:
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            try:
                ticker_info = yf.Ticker(f"{t}.JK", session=session)
                info = ticker_info.info
                if not info: info = {}
            except Exception:
                pass
                
        return df, info
    except Exception as e:
        return pd.DataFrame(), {}

if tombol:
    if not ticker_input:
        st.error("Silakan masukkan kode saham.")
        st.stop()

    with st.spinner(f"Menganalisis {ticker_input}..."):
        # 1. Coba ambil dari Yahoo Finance
        df, info = get_data(ticker_input)
        
        # 2. Jika Yahoo gagal, fallback ke data lokal untuk Fundamental
        local_fund = None
        if df.empty or not info:
            local_fund = get_local_fundamental(ticker_input)
            if local_fund:
                st.warning("⚠️ Koneksi ke Yahoo Finance terputus. Menampilkan data fundamental dari database lokal (Excel).")
            else:
                st.error(f"Data untuk {ticker_input} tidak ditemukan di Yahoo Finance maupun database lokal.")
                st.stop()
        else:
            st.success("✅ Data berhasil diambil dari Yahoo Finance.")

        # Tentukan harga terakhir
        if not df.empty:
            df = df.dropna(subset=['Close'])
            close = df['Close'].dropna().squeeze()
            latest_price = close.iloc[-1]
        else:
            latest_price = local_fund.get('Harga', 0) if local_fund else 0

        # --- 1. HEADER PROFIL ---
        nama_perusahaan = info.get('longName') if info else local_fund.get('Nama', ticker_input)
        st.subheader(f"🏢 {nama_perusahaan}")
        
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Harga Terakhir", f"Rp {latest_price:,.0f}" if latest_price else "N/A")
        
        sektor = info.get('sector') if info else local_fund.get('Sektor', 'N/A')
        c2.metric("Sektor", sektor if sektor else 'N/A')
        
        mcap = info.get('marketCap', 0) if info else local_fund.get('Market Cap', 0)
        c3.metric("Market Cap", f"Rp {mcap/1e12:.2f} T" if mcap else "N/A")
        
        div_yield = info.get('dividendYield', 0) if info else local_fund.get('Dividend Yield', 0)
        c4.metric("Dividend Yield", f"{div_yield*100:.2f}%" if div_yield else "N/A")

        st.divider()

        # --- 2. LOGIKA ANALISIS ---
        if mode == "Investasi Jangka Panjang":
            st.subheader("📈 Analisis Fundamental (Value Investing)")
            
            pe = info.get('trailingPE', 0) if info else local_fund.get('PER', 0)
            pbv = info.get('priceToBook', 0) if info else local_fund.get('PBV', 0)
            roe = info.get('returnOnEquity', 0) if info else local_fund.get('ROE', 0)
            der = info.get('debtToEquity', 0) if info else local_fund.get('DER', 0)
            
            f1, f2, f3, f4 = st.columns(4)
            f1.metric("PER (Valuasi)", f"{pe:.2f}" if pe else "N/A")
            f2.metric("PBV", f"{pbv:.2f}" if pbv else "N/A")
            f3.metric("ROE (Profitabilitas)", f"{roe*100:.2f}%" if roe else "N/A")
            f4.metric("DER (Utang)", f"{der:.2f}" if der else "N/A")
            
            st.write("### 📡 Kesimpulan Investasi")
            if pe and pbv and roe:
                if 0 < pe < 15 and 0 < pbv < 2 and roe > 0.1:
                    st.success("🟢 **UNDERVALUED & BERKUALITAS**: Valuasi murah (PER/PBV rendah) dengan profitabilitas bagus (ROE > 10%). Cocok untuk jangka panjang.")
                elif pe > 25 or pbv > 3:
                    st.warning("🟡 **OVERVALUED**: Harga saham relatif mahal dibandingkan laba dan ekuitasnya.")
                else:
                    st.info("⚪ **FAIR VALUE**: Valuasi saham berada di kisaran wajar.")
            else:
                st.info("Data fundamental tidak lengkap untuk menarik kesimpulan.")

        else:
            if df.empty:
                st.error("Analisis teknikal tidak dapat dilakukan tanpa data historis dari Yahoo Finance.")
                st.info("Silakan ganti ke mode 'Investasi Jangka Panjang' untuk melihat data dari lokal.")
                st.stop()
                
            st.subheader("📉 Analisis Teknikal (Trading)")
            
            df['SMA_20'] = df['Close'].rolling(20).mean()
            df['SMA_50'] = df['Close'].rolling(50).mean()
            
            delta = df['Close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            df['RSI'] = 100 - (100 / (1 + rs))
            
            latest = df.iloc[-1]
            rsi = latest['RSI']
            sma20 = latest['SMA_20']
            sma50 = latest['SMA_50']
            
            t1, t2, t3 = st.columns(3)
            t1.metric("RSI (14)", f"{rsi:.1f}", "Overbought" if rsi > 70 else "Oversold" if rsi < 30 else "Netral")
            t2.metric("SMA 20", f"Rp {sma20:,.0f}", "Bullish" if latest_price > sma20 else "Bearish")
            t3.metric("SMA 50", f"Rp {sma50:,.0f}", "Bullish" if latest_price > sma50 else "Bearish")
            
            st.write("### 📡 Kesimpulan Trading")
            if latest_price > sma20 and sma20 > sma50 and rsi < 70:
                st.success("🟢 **BUY / BULLISH**: Tren naik kuat. Harga di atas MA20 & MA50. RSI belum overbought.")
            elif latest_price < sma20 and sma20 < sma50:
                st.error("🔴 **SELL / BEARISH**: Tren turun. Harga di bawah MA20 & MA50.")
            else:
                st.warning("🟡 **WAIT & SEE**: Pasar sedang konsolidasi atau tidak ada tren yang jelas.")

        # --- 3. GRAFIK ---
        if not df.empty:
            st.divider()
            st.subheader("📊 Grafik Pergerakan Harga")
            fig = go.Figure()
            fig.add_trace(go.Candlestick(x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'].dropna(), name="Harga"))
            
            if mode == "Trading":
                fig.add_trace(go.Scatter(x=df.index, y=df['SMA_20'], name="SMA 20", line=dict(color='orange', width=1.5)))
                fig.add_trace(go.Scatter(x=df.index, y=df['SMA_50'], name="SMA 50", line=dict(color='cyan', width=1.5)))

            fig.update_layout(height=500, xaxis_rangeslider_visible=False, margin=dict(l=20, r=20, t=20, b=20))
            st.plotly_chart(fig, use_container_width=True)
