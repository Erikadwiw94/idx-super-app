import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Angkasaham - ML Screener", layout="wide")
st.title("🚀 Angkasaham - ML Stock Screener")
st.markdown("""
**Screener saham gratis berbasis Machine Learning untuk 900+ emiten BEI.**
Menilai saham berdasarkan sektor dan subsektornya sendiri, lengkap dengan Skor Fundamental, Skor Return, dan estimasi Harga Wajar.
*Catatan: Ini adalah aplikasi eksternal (bukan open source) yang diintegrasikan via Web.*
""")

# URL Live dari Angkasaham
app_url = "https://angkasaham.id"

# Tombol cadangan
st.link_button("Buka Angkasaham di Tab Baru ↗️", app_url, type="primary")

st.subheader("Aplikasi Interaktif")
st.info("Jika layar di bawah ini kosong karena proteksi browser, silakan klik tombol di atas.")

# Tampilkan di iframe
components.iframe(app_url, height=950, scrolling=True)
