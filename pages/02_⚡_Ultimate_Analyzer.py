import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import feedparser, urllib.parse
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from curl_cffi import requests as curl_requests
from datetime import date, timedelta

st.title("🧠 Ultimate AI Analyzer")
st.write("Analisis komprehensif: Teknikal + Fundamental + Bandarmology + Sentimen.")
st.divider()

# --- PANEL PARAMETER ---
col1, col2, col3 = st.columns([2, 3, 1])
with col1:
    ticker_input = st.text_input("Kode Saham (tanpa .JK):", value="BBCA").upper()

with col2:
    default_start = date.today() - timedelta(days=365)
    default_end = date.today()
    date_range = st.date_input(
        "Pilih Rentang Tanggal (Mulai - Selesai):",
        value=(default_start, default_end),
        max_value=date.today()
    )
    
    if len(date_range) == 2:
        start_date, end_date = date_range
    else:
        start_date, end_date = default_start, default_end
        st.warning("Silakan pilih tanggal mulai dan tanggal selesai.")

with col3:
    st.markdown("<br>", unsafe_allow_html=True)
    tombol = st.button("🔍 Analisis", type="primary", use_container_width=True)

st.divider()

@st.cache_data(ttl=300)
def get_stock_data(t, start_str, end_str):
    try:
        session = curl_requests.Session(impersonate="chrome")
        start_dt = pd.to_datetime(start_str)
        end_dt = pd.to_datetime(end_str)
        days_diff = (end_dt - start_dt).days

        # Tentukan interval: Gunakan data harian (1d) untuk rentang > 7 hari agar tidak diblokir Yahoo
        interval = "1d"
        if days_diff <= 7:
            interval = "60m" # Yahoo lebih stabil dengan 60m dibanding 15m
            
        df = pd.DataFrame()
        
        # --- METODE 1: Coba dengan interval yang ditentukan ---
        try:
            df = yf.download(f"{t}.JK", start=start_str, end=end_str, interval=interval, progress=False, threads=False, session=session)
        except Exception:
            pass

        # --- METODE 2: Jika kosong dan interval bukan '1d', fallback ke '1d' ---
        if df.empty and interval != "1d":
            try:
                df = yf.download(f"{t}.JK", start=start_str, end=end_str, interval="1d", progress=False, threads=False, session=session)
                interval = "1d"
            except Exception:
                pass
                
        # --- METODE 3: Jika masih kosong, coba ambil dari Ticker().history() ---
        if df.empty:
            try:
                ticker = yf.Ticker(f"{t}.JK", session=session)
                df = ticker.history(start=start_str, end=end_str, interval="1d", timeout=20)
                interval = "1d"
            except Exception:
                pass

        if isinstance(df.columns, pd.MultiIndex): 
            df.columns = df.columns.get_level_values(0)
            
        return df, interval
    except Exception as e:
        st.error(f"Gagal mengambil data: {e}")
        return pd.DataFrame(), "1d"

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
        st.error("Tanggal mulai harus lebih awal dari tanggal selesai.")
        st.stop()

    start_str = start_date.strftime('%Y-%m-%d')
    end_str = end_date.strftime('%Y-%m-%d')

    with st.spinner(f"AI menganalisis {ticker_input} dari {start_str} s/d {end_str}..."):
        try:
            df, interval_used = get_stock_data(ticker_input, start_str, end_str)
            
            if df.empty: 
                st.error(f"Data harga {ticker_input} tidak ditemukan pada rentang tanggal tersebut.")
                st.info("💡 Saran: Coba pilih rentang tanggal yang lebih pendek (misal 1 bulan terakhir) atau pastikan koneksi internet stabil.")
                st.stop()
            
            try:
                session_info = curl_requests.Session(impersonate="chrome")
                info = yf.Ticker(f"{ticker_input}.JK", session=session_info).info
                if not info: info = {}
            except:
                info = {}

            close = df['Close'].squeeze()
            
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

            vol = df['Volume'].squeeze()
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
                st.info(f"PE: {pe} | PB: {pb} | RSI: {rsi:.1f} | Interval Data: {interval_used}")

            st.divider()
            st.subheader(f"📈 Grafik Harga ({start_date.strftime('%d %b %Y')} - {end_date.strftime('%d %b %Y')})")
            fig2 = go.Figure(data=[go.Candlestick(x=df.index, open=df['Open'].squeeze(), high=df['High'].squeeze(), low=df['Low'].squeeze(), close=close)])
            fig2.update_layout(xaxis_rangeslider_visible=False, height=500)
            st.plotly_chart(fig2, use_container_width=True)

        except Exception as e:
            st.error(f"Terjadi kesalahan sistem: {e}")
