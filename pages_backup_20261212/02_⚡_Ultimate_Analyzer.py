import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import feedparser, urllib.parse
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from curl_cffi import requests as curl_requests
from datetime import date, timedelta, datetime
import time

st.set_page_config(page_title="Ultimate AI Analyzer", page_icon="🧠", layout="wide")
st.title("🧠 Ultimate AI Analyzer")
st.write("Analisis komprehensif: Teknikal + Fundamental + Bandarmology + Sentimen.")
st.divider()

col1, col2, col3 = st.columns([2, 3, 1])
with col1:
    ticker_input = st.text_input("Kode Saham (tanpa .JK):", value="BBCA").upper()
with col2:
    default_start = date.today() - timedelta(days=365)
    default_end = date.today()
    date_range = st.date_input("Pilih Rentang Tanggal:", value=(default_start, default_end), max_value=date.today())
    if len(date_range) == 2:
        start_date, end_date = date_range
    else:
        start_date, end_date = default_start, default_end
with col3:
    st.markdown("<br>", unsafe_allow_html=True)
    tombol = st.button("🔍 Analisis", type="primary", use_container_width=True)

st.divider()

@st.cache_data(ttl=300)
def get_stock_data(t, start_str, end_str):
    """Mencoba 5 metode untuk mengambil data dari Yahoo Finance."""
    session = curl_requests.Session(impersonate="chrome")
    end_dt = datetime.strptime(end_str, "%Y-%m-%d")
    end_inclusive = (end_dt + timedelta(days=1)).strftime("%Y-%m-%d")
    
    # --- METODE 1: Ticker.history() dengan start/end ---
    try:
        ticker = yf.Ticker(f"{t}.JK", session=session)
        df = ticker.history(start=start_str, end=end_inclusive, interval="1d", timeout=15)
        if not df.empty:
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            df = df.dropna(subset=['Close'])
            if len(df) > 5:
                return df, "Ticker.history()"
    except Exception:
        pass
    
    # --- METODE 2: Ticker.history() dengan period="1y" ---
    # (Rate-limit Yahoo berbeda untuk period vs start/end)
    try:
        ticker = yf.Ticker(f"{t}.JK", session=session)
        df = ticker.history(period="1y", interval="1d", timeout=15)
        if not df.empty:
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            df = df.dropna(subset=['Close'])
            if len(df) > 5:
                return df, "Ticker.history(period=1y)"
    except Exception:
        pass
    
    # --- METODE 3: yf.download dengan start/end ---
    try:
        df = yf.download(f"{t}.JK", start=start_str, end=end_inclusive, interval="1d", 
                         progress=False, threads=False, session=session)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.dropna(subset=['Close'])
        if len(df) > 5:
            return df, "yf.download(start/end)"
    except Exception:
        pass
    
    # --- METODE 4: yf.download dengan period ---
    try:
        df = yf.download(f"{t}.JK", period="1y", interval="1d", 
                         progress=False, threads=False, session=session)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.dropna(subset=['Close'])
        if len(df) > 5:
            return df, "yf.download(period=1y)"
    except Exception:
        pass
    
    # --- METODE 5: Tanpa session (mungkin curl_cffi yang bermasalah) ---
    try:
        df = yf.download(f"{t}.JK", period="6mo", interval="1d", progress=False, threads=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.dropna(subset=['Close'])
        if len(df) > 5:
            return df, "yf.download(no session)"
    except Exception:
        pass
    
    return pd.DataFrame(), "GAGAL"

def hitung_rsi(s, p=14):
    d = s.diff(1)
    g = (d.where(d > 0, 0)).rolling(p).mean()
    l = (-d.where(d < 0, 0)).rolling(p).mean()
    return 100 - (100 / (1 + g/l))

def get_sentiment(t):
    try:
        q = urllib.parse.quote(f"{t} Indonesia stock IDX")
        feed = feedparser.parse(f"https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en")
        if not feed.entries: return 50
        an = SentimentIntensityAnalyzer()
        score = sum(an.polarity_scores(e.title)['compound'] for e in feed.entries[:5])
        return (score/5)*50 + 50
    except:
        return 50

if tombol:
    if start_date >= end_date:
        st.error("Tanggal mulai harus lebih awal.")
        st.stop()

    start_str = start_date.strftime('%Y-%m-%d')
    end_str = end_date.strftime('%Y-%m-%d')

    with st.spinner(f"AI menganalisis {ticker_input}..."):
        df, method = get_stock_data(ticker_input, start_str, end_str)
        
        if df.empty or len(df) < 2:
            st.error(f"❌ Data harga {ticker_input} tidak ditemukan (0 baris).")
            st.warning(f"**Penyebab:** IP server Anda kemungkinan sedang di-rate-limit oleh Yahoo Finance karena terlalu banyak request hari ini.")
            st.info("""
            **Solusi:**
            1. **Tunggu 10-30 menit**, lalu coba lagi.
            2. Ganti dengan saham lain (misal `BBRI`, `TLKM`, `ASII`).
            3. Jika urgent, gunakan halaman **📊 Fundamental UI** (data Excel lokal) atau **🚀 Potential Gainers** (data sudah tersimpan).
            4. Restart server dengan `pkill -f streamlit` lalu jalankan ulang (kadang membantu).
            """)
            st.stop()
        
        st.success(f"✅ Data berhasil ditarik! Metode: **{method}** | Baris: **{len(df)}** | Terakhir: **{df.index[-1].strftime('%d %b %Y')}**")
        
        # Ambil info fundamental
        try:
            session_info = curl_requests.Session(impersonate="chrome")
            info = yf.Ticker(f"{ticker_input}.JK", session=session_info).info
            if not info: info = {}
        except:
            info = {}

        close = df['Close']
        if isinstance(close, pd.DataFrame):
            close = close.iloc[:, 0]
        close = close.dropna()
        
        ma20 = close.rolling(20).mean().iloc[-1] if len(close) >= 20 else close.iloc[-1]
        ma50 = close.rolling(50).mean().iloc[-1] if len(close) >= 50 else close.iloc[-1]
        rsi = hitung_rsi(close).iloc[-1] if len(close) > 14 else 50
        harga = close.iloc[-1]

        s_t = 50
        if harga > ma20: s_t += 15
        if ma20 > ma50: s_t += 15
        if 40 < rsi < 70: s_t += 20
        elif rsi < 30: s_t += 10

        s_f = 50
        pe, pb = info.get('trailingPE', 0), info.get('priceToBook', 0)
        if 0 < pe < 15: s_f += 25
        elif 15 < pe < 25: s_f += 10
        if 0 < pb < 2: s_f += 25

        vol = df['Volume']
        if isinstance(vol, pd.DataFrame):
            vol = vol.iloc[:, 0]
        obv = (np.sign(close.diff()) * vol).fillna(0).cumsum()
        slope = obv.iloc[-1] - obv.iloc[-20] if len(obv) > 20 else 0
        s_b = 50 + (30 if slope > 0 else 0) + (20 if len(close) > 1 and close.iloc[-1] > close.iloc[-2] else 0)

        s_s = get_sentiment(ticker_input)
        skor = min(100, max(0, s_t*0.4 + s_f*0.3 + s_b*0.2 + s_s*0.1))

        cg, cs = st.columns([1, 2])
        with cg:
            fig = go.Figure(go.Indicator(mode="gauge+number", value=skor,
                title={'text': "SKOR AKHIR"},
                gauge={'axis': {'range': [None, 100]}, 'bar': {'color': "white"},
                    'steps': [{'range': [0,40], 'color': "#ff4b4b"},
                              {'range': [40,65], 'color': "#ffa726"},
                              {'range': [65,100], 'color': "#66bb6a"}]}))
            fig.update_layout(height=300, margin=dict(t=30, b=0, l=10, r=10))
            st.plotly_chart(fig, use_container_width=True)
        
        with cs:
            if len(close) > 1:
                pct_change = ((harga - close.iloc[-2]) / close.iloc[-2]) * 100
                st.metric("Harga Terakhir", f"Rp {harga:,.0f}", f"{pct_change:.2f}%")
            else:
                st.metric("Harga Terakhir", f"Rp {harga:,.0f}")
            st.write(f"**Teknikal:** {s_t}/100 | **Fundamental:** {s_f}/100")
            st.write(f"**Bandarmology (OBV):** {s_b}/100 | **Sentimen:** {s_s:.1f}/100")
            st.info(f"PE: {pe} | PB: {pb} | RSI: {rsi:.1f}")

        st.divider()
        st.subheader(f"📈 Grafik Harga")
        fig2 = go.Figure(data=[go.Candlestick(x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=close)])
        fig2.update_layout(xaxis_rangeslider_visible=False, height=500)
        st.plotly_chart(fig2, use_container_width=True)
