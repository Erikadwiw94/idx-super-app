import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="AMAQDE - Quant Engine", layout="wide")
st.title("🧮 AMAQDE - Auditable Quant Decision Engine")
st.markdown("""
**IDX SWRT Engine.** Mesin keputusan kuantitatif multi-agen yang menggunakan matematika tingkat lanjut (Sinkhorn, Rough Paths, Topological Sheaf) untuk menganalisis pasar IDX.
*Berjalan di atas arsitektur microservices Docker (Rust + Python + Next.js).*
""")

# URL ke UI Next.js (Port 3005 yang sudah kita ubah)
app_url = "http://192.168.161.1:3005"

# Tombol cadangan
st.link_button("Buka AMAQDE di Tab Baru ↗️", app_url, type="primary")

st.subheader("3D Pentagon Tensegrity Cockpit")
st.info("Jika layar di bawah ini kosong, pastikan Docker container `swrt-web-ui` sudah berjalan di port 3005.")

# Tampilkan iframe
components.iframe(app_url, height=950, scrolling=True)
