import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Adimology - Target Calculator", layout="wide")
st.title("📊 Adimology - IDX Target Calculator")
st.markdown("""
**Kalkulator Target Saham IDX (Self-Hosted).**
Menghitung target R1/max berdasarkan Avg Bandar, tracking hit rate, AI Story Analysis (Gemini), dan integrasi Stockbit.
*Catatan: Fitur AI dan Stockbit membutuhkan API Key yang valid di file `.env.local`.*
""")

# URL aplikasi Next.js
app_url = "http://192.168.161.1:3003"

# Tombol cadangan
st.link_button("Buka Adimology di Tab Baru ↗️", app_url, type="primary")

st.subheader("Aplikasi Interaktif")
st.info("Jika layar di bawah ini kosong, pastikan server `npm run dev` sudah berjalan di port 3003, atau klik tombol di atas.")

# Tampilkan iframe
components.iframe(app_url, height=950, scrolling=True)
