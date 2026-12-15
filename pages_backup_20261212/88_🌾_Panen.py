import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Panen - IDX Decision Engine", layout="wide")
st.title("🌾 Panen - Desktop Decision Engine")
st.markdown("""
**Desktop decision engine for Indonesian Stock Exchange (IDX) investors.**
Aplikasi ini aslinya adalah aplikasi Desktop (Go + Wails + Svelte). 
Halaman ini menampilkan *Static UI Showcase* dari aplikasi tersebut. 
*(Tombol mungkin tidak berfungsi karena backend Go tidak berjalan di web).*
""")

# URL ke server statis frontend
app_url = "http://192.168.161.1:8080"

# Tombol cadangan
st.link_button("Buka UI Panen di Tab Baru ↗️", app_url, type="primary")

st.subheader("Aplikasi Interaktif (UI Showcase)")
st.info("Jika layar di bawah ini kosong, pastikan server `python3 -m http.server 8080` sudah berjalan.")

# Tampilkan iframe
components.iframe(app_url, height=950, scrolling=True)
