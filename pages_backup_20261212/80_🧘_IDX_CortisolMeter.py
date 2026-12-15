import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="IDX Cortisol Meter", layout="wide")
st.title("🧘 IDX Cortisol Meter")
st.markdown("""
**Ngitung dulu, panik belakangan.**
Ukur tingkat volatilitas (stres) saham pilihanmu di BEI dalam bentuk **Cortisol Score**.
Pilih saham (dari 956 emiten), pilih periode (7/14/30/60 hari), dan lihat seberapa "deg-degan" saham tersebut.
""")

# URL Live dari Vercel (sesuai README)
app_url = "https://idx-cortisol-meter.vercel.app"

# Tombol cadangan (jika iframe diblokir oleh browser)
st.link_button("Buka IDX Cortisol Meter di Tab Baru ↗️", app_url, type="primary")

st.subheader("Aplikasi Interaktif")
st.info("Jika layar di bawah ini kosong karena proteksi keamanan browser, silakan klik tombol di atas.")

# Tampilkan aplikasi menggunakan iframe
components.iframe(app_url, height=900, scrolling=True)
