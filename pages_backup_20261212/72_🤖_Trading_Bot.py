import streamlit as st
import subprocess
import os
import time

PROJECT_DIR = "/home/server/stock-trading-bot"
LOG_FILE = os.path.join(PROJECT_DIR, "bot.log")
PID_FILE = os.path.join(PROJECT_DIR, "bot.pid")

st.set_page_config(page_title="Trading Bot Control", layout="wide")
st.title("🤖 AI Trading Bot Control Center")
st.markdown("Pantau dan kendalikan bot trading intraday berbasis AI kamu secara langsung.")

# Cek status bot
def is_bot_running():
    return os.path.exists(PID_FILE)

# Layout tombol kontrol
col1, col2, col3 = st.columns([1, 1, 2])

with col1:
    if st.button("▶️ Nyalakan Bot", type="primary", disabled=is_bot_running()):
        with st.spinner("Menyalakan bot..."):
            subprocess.run(["bash", "start_bot.sh"], cwd=PROJECT_DIR)
            st.success("Bot berhasil dinyalakan di background!")
            time.sleep(1)
            st.rerun()

with col2:
    if st.button("⏹️ Matikan Bot", type="secondary", disabled=not is_bot_running()):
        with st.spinner("Mematikan bot..."):
            subprocess.run(["bash", "stop_bot.sh"], cwd=PROJECT_DIR)
            st.warning("Bot telah dimatikan.")
            time.sleep(1)
            st.rerun()

with col3:
    status_text = "🟢 **BOT AKTIF BERJALAN**" if is_bot_running() else "🔴 **BOT MATI**"
    st.markdown(f"### Status: {status_text}")

st.divider()

# Tampilkan Log
st.subheader("📄 Live Log Aktivitas Bot")
if os.path.exists(LOG_FILE):
    with open(LOG_FILE, "r") as f:
        log_content = f.read()
    
    # Tampilkan log di dalam kotak hitam (terminal style)
    st.code(log_content if log_content else "Menunggu log...", language="text")
    
    # Tombol refresh manual
    if st.button("🔄 Refresh Log"):
        st.rerun()
else:
    st.info("Belum ada log. Nyalakan bot terlebih dahulu.")
