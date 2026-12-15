import streamlit as st
import feedparser
import urllib.parse
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import pandas as pd

st.set_page_config(page_title="News Sentiment", page_icon="📰", layout="wide")
st.title("📰 News Sentiment Analyzer")
st.write("Analisis sentimen berita saham terkini dari Google News.")

ticker = st.text_input("Kode Saham (tanpa .JK):", value="BBCA").upper()

@st.cache_data(ttl=600)
def get_news(t):
    q = urllib.parse.quote(f"{t} Indonesia stock IDX")
    feed = feedparser.parse(f"https://news.google.com/rss/search?q={q}&hl=id-ID&gl=ID&ceid=ID:id")
    return feed.entries

if st.button("🔍 Ambil Berita & Analisis", type="primary"):
    with st.spinner("Mengambil berita..."):
        entries = get_news(ticker)
        if not entries:
            st.warning("Tidak ada berita ditemukan untuk saham ini.")
            st.stop()

        analyzer = SentimentIntensityAnalyzer()
        data = []
        total_score = 0
        for entry in entries[:15]:
            title = entry.title
            score = analyzer.polarity_scores(title)
            compound = score['compound']
            total_score += compound

            if compound >= 0.05:
                sentimen = "🟢 Positif"
            elif compound <= -0.05:
                sentimen = "🔴 Negatif"
            else:
                sentimen = "⚪ Netral"

            data.append({
                "Judul Berita": title,
                "Sentimen": sentimen,
                "Skor": f"{compound:.2f}",
                "Link": entry.link
            })

        avg_score = total_score / len(entries[:15])
        if avg_score >= 0.05:
            overall = "🟢 **POSITIF** (Berita cenderung mendukung kenaikan harga)"
        elif avg_score <= -0.05:
            overall = "🔴 **NEGATIF** (Berita cenderung menekan harga)"
        else:
            overall = "⚪ **NETRAL** (Berita seimbang)"

        st.subheader("📊 Kesimpulan Sentimen Keseluruhan")
        st.markdown(overall)
        st.metric("Rata-rata Skor Sentimen", f"{avg_score:.3f}")

        st.divider()
        st.subheader("📋 Detail Berita")
        df = pd.DataFrame(data)
        st.dataframe(df, width="stretch", hide_index=True)

        with st.expander("Lihat Link Berita"):
            for item in data:
                st.markdown(f"- [{item['Judul Berita']}]({item['Link']})")
