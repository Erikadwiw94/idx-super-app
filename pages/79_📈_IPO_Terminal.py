import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="IPO Terminal BEI 2026", layout="wide")
st.title("📈 IPO Terminal — BEI 2026")
st.markdown("""
**Interactive research terminal** yang mengubah data prospektus IPO Indonesia menjadi analisis valuasi, risiko, alokasi, dan skenario trading yang dapat dibandingkan.
""")

# GUNAKAN IP 192.168.161.1, BUKAN localhost
ipo_url = "http://192.168.161.1:8000"

# Tombol cadangan
st.link_button("Buka IPO Terminal di Tab Baru ↗️", ipo_url, type="primary")

st.subheader("Terminal Interaktif")
st.info("Jika layar di bawah ini kosong karena proteksi browser, silakan klik tombol di atas.")

# Tampilkan di iframe
components.iframe(ipo_url, height=950, scrolling=True)
