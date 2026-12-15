import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Indo Scraper", layout="wide")
st.title("📊 Indo Scraper - Data Saham Indonesia")
st.markdown("Hasil scraping dari proyek **indonesia-stocks-scraper**.")

APP_URL = "http://192.168.161.1:8510"

st.link_button("🔗 Buka Indo Scraper di Tab Baru", APP_URL, type="primary")
st.info("Jika layar di bawah kosong, pastikan app jalan di port 8510, atau klik tombol di atas.")

components.iframe(APP_URL, height=900, scrolling=True)
