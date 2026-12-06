import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="ArgusIDX - Market Intelligence", layout="wide")
st.title("🛡️ ArgusIDX — Market Intelligence")
st.markdown("""
**Fact-checking tips saham dengan data historis IDX.**
Aplikasi ini tidak memberikan rekomendasi beli/jual, melainkan menguji keyakinan populer (seperti "asing borong" atau "oversold") terhadap data masa lalu bursa.
""")

# URL Live dari Vercel
app_url = "https://argusidx.vercel.app"

# Tombol cadangan jika iframe diblokir oleh browser
st.link_button("Buka ArgusIDX di Tab Baru ↗️", app_url, type="primary")

st.subheader("Aplikasi Interaktif")
st.info("Jika layar di bawah ini kosong karena proteksi keamanan browser, silakan klik tombol di atas.")

# Tampilkan menggunakan iframe
components.iframe(app_url, height=950, scrolling=True)
