import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Niskava Agent", layout="wide")
st.title("🧠 Niskava Autonomous Market Intelligence")
st.markdown("Platform riset kuantitatif otonom untuk pasar saham Indonesia (IDX).")

# URL diarahkan ke Nginx (Port 20129), yang akan meneruskan ke Niskava (20128)
niskava_proxy_url = "http://localhost:20129"

st.subheader("Niskava Web UI")
st.info("Jika layar kosong, pastikan Niskava berjalan di port 20128 dan Nginx berjalan di port 20129.")

components.iframe(niskava_proxy_url, height=850, scrolling=True)
