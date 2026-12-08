import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Dellmology Pro", layout="wide")
st.title("🐋 Dellmology Pro — IDX Market Intelligence")
st.markdown("""
**Platform analisis saham IDX terpadu** yang menggabungkan *quantitative analysis*, *deep broker flow detection*, dan *AI-powered reasoning* (Chat Oracle).
""")

# URL aplikasi Next.js
app_url = "http://192.168.161.1:3002"

# Tombol cadangan
st.link_button("Buka Dellmology di Tab Baru ↗️", app_url, type="primary")

st.subheader("Aplikasi Interaktif")
st.info("Jika layar di bawah ini kosong, pastikan server `npm run dev` sudah berjalan di port 3002, atau klik tombol di atas.")

# Tampilkan iframe
components.iframe(app_url, height=950, scrolling=True)

st.divider()
st.markdown("""
**💡 Catatan Fitur:**
- **Chat Oracle:** Membutuhkan Ollama yang berjalan di `localhost:11434`.
- **Whale Mode:** Membutuhkan Stockbit Auth Token yang valid.
- **Telegram Bot:** Membutuhkan Bot Token dari @BotFather.
""")
