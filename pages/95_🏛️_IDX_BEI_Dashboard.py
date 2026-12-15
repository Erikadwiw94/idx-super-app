import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="IDX-BEI Dashboard",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.title("🏛️ IDX-BEI Smart Money Dashboard")
st.markdown("""
Dashboard interaktif dari **idx-bei toolkit** — analisis bandarmology, 
broker flow, dan smart money dalam satu tampilan.
""")

# URL dashboard (ganti localhost → 192.168.161.1 agar bisa diakses dari browser Windows)
DASHBOARD_URL = "http://192.168.161.1:8080/dashboard/"

# Tombol cadangan (jika iframe diblokir)
st.link_button("🔗 Buka Dashboard di Tab Baru", DASHBOARD_URL, type="primary")

st.info(
    "💡 Jika layar di bawah ini kosong, klik tombol di atas. "
    "Pastikan server `uv run idx dashboard` sudah berjalan di port 8080."
)

# Iframe dengan tinggi maksimal
components.iframe(DASHBOARD_URL, height=1000, scrolling=True)
