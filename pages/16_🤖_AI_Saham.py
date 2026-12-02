import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
import feedparser
import urllib.parse
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from curl_cffi import requests as curl_requests

st.set_page_config(page_title="AI Saham", page_icon="🤖", layout="wide")
st.title("🤖 AI Saham - Analisis Fundamental, Teknikal & Sentimen")
st.write("Analisis menyeluruh dalam satu halaman.")

ticker = st.text_input("Kode Saham (tanpa .JK):", value="BBCA").upper()

@st.cache_data(ttl=300)
def get_data(t):
    session = curl_requests.Session(impersonate="chrome")
    df = yf.download(f"{t}.JK", period="1y", interval="1d", progress=False, threads=False, session=session)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
            df = df.dropna(subset=["Close"])
    return df

@st.cache_data(ttl=600)
def get_news_sentiment(t):
    q = urllib.parse.quote(f"{t} Indonesia stock IDX")
    feed = feedparser.parse(f"https://news.google.com/rss/search?q={q}&hl=id-ID&gl=ID&ceid=ID:id")
    if not feed.entries:
        return 50, []
    analyzer = SentimentIntensityAnalyzer()
    scores = []
    news_list = []
    for entry in feed.entries[:10]:
        score = analyzer.polarity_scores(entry.title)['compound']
        scores.append(score)
        news_list.append({"title": entry.title, "score": score, "link": entry.link})
    avg = sum(scores) / len(scores)
    sentiment_score = (avg + 1) * 50  # map -1..1 to 0..100
    return sentiment_score, news_list

if st.button("🔍 Analisis Lengkap", type="primary"):
    with st.spinner("Mengambil data dan menganalisis..."):
        df = get_data(ticker)
        if df.empty:
            st.error("Data harga tidak ditemukan. Coba lagi nanti.")
            st.stop()

        close = df['Close'].dropna().squeeze()
        # Indikator Teknikal
        sma20 = close.rolling(20).mean()
        sma50 = close.rolling(50).mean()
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))

        harga = close.dropna().iloc[-1]
        rsi_val = rsi.iloc[-1] if not pd.isna(rsi.iloc[-1]) else 50
        sma20_val = sma20.iloc[-1] if not pd.isna(sma20.iloc[-1]) else harga
        sma50_val = sma50.iloc[-1] if not pd.isna(sma50.iloc[-1]) else harga

        # Fundamental (via yfinance info)
        try:
            session_info = curl_requests.Session(impersonate="chrome")
            info = yf.Ticker(f"{ticker}.JK", session=session_info).info
            if not info:
                info = {}
        except:
            info = {}
        pe = info.get('trailingPE', 0)
        pb = info.get('priceToBook', 0)

        # Sentimen
        sentiment_score, news_list = get_news_sentiment(ticker)

        # Skor Komposit (0-100)
        tech_score = 0
        if harga > sma20_val: tech_score += 25
        if sma20_val > sma50_val: tech_score += 25
        if 30 < rsi_val < 70: tech_score += 25
        if rsi_val < 30: tech_score += 25

        fund_score = 0
        if 0 < pe < 15: fund_score += 50
        elif 15 < pe < 25: fund_score += 25
        if 0 < pb < 2: fund_score += 50

        total_score = (tech_score * 0.5) + (fund_score * 0.3) + (sentiment_score * 0.2)

        # Layout
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Harga", f"Rp {harga:,.0f}")
            st.metric("RSI", f"{rsi_val:.1f}")
        with col2:
            st.metric("SMA20", f"Rp {sma20_val:,.0f}")
            st.metric("SMA50", f"Rp {sma50_val:,.0f}")
        with col3:
            st.metric("PE", f"{pe:.2f}" if pe else "N/A")
            st.metric("PB", f"{pb:.2f}" if pb else "N/A")

        st.divider()
        st.subheader("📊 Skor Komposit")
        st.progress(int(total_score))
        st.write(f"**{total_score:.1f} / 100**")
        if total_score >= 70:
            st.success("✅ Sinyal BUY Kuat")
        elif total_score >= 50:
            st.info("ℹ️ Sinyal HOLD / Netral")
        else:
            st.warning("⚠️ Sinyal SELL / Hindari")

        st.divider()
        st.subheader("📈 Grafik Harga & Moving Average")
        fig = go.Figure()
        fig.add_trace(go.Candlestick(x=df.index, open=df['Open'].squeeze(), high=df['High'].squeeze(),
                                     low=df['Low'].squeeze(), close=close, name="Harga"))
        fig.add_trace(go.Scatter(x=df.index, y=sma20, name="SMA20", line=dict(color='orange')))
        fig.add_trace(go.Scatter(x=df.index, y=sma50, name="SMA50", line=dict(color='blue')))
        fig.update_layout(xaxis_rangeslider_visible=False, height=400)
        st.plotly_chart(fig, width="stretch")

        st.divider()
        st.subheader("📰 Sentimen Berita Terkini")
        st.metric("Skor Sentimen (0-100)", f"{sentiment_score:.1f}")
        for news in news_list[:5]:
            emoji = "🟢" if news['score'] > 0.05 else ("🔴" if news['score'] < -0.05 else "⚪")
            st.markdown(f"{emoji} [{news['title']}]({news['link']}) (skor: {news['score']:.2f})")
