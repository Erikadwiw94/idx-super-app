import streamlit as st
import os
import sqlite3
import pandas as pd
import subprocess

PROJECT_DIR = "/home/server/sahamku"
DB_PATH = os.path.join(PROJECT_DIR, "data", "sahamku.db")

st.set_page_config(page_title="Sahamku Bot Command Center", layout="wide")
st.title("🤖 Sahamku Telegram Bot (Command Center)")
st.markdown("""
Bot Telegram cerdas (`@sahamku_id_bot`) untuk scan saham IDX. 
Dashboard ini memantau database bot dan menjalankan tugas manual.
""")

tab1, tab2, tab3 = st.tabs(["🚀 Akses Bot", "🗄️ Database Monitor", "⚙️ Jalankan Job Manual"])

with tab1:
    st.subheader("Buka Bot di Telegram")
    st.write("Klik tombol di bawah ini untuk membuka bot di aplikasi Telegram kamu (HP/Desktop).")
    st.link_button("Buka @sahamku_id_bot di Telegram", "https://t.me/sahamku_id_bot", type="primary")
    
    st.info("""
    **Fitur Bot:**
    - `/scan` : Laporan after-market
    - `/stock BBCA` : Snapshot harga & chart
    - `/ask kenapa BBCA turun?` : Tanya AI (Claude)
    - `/screener rsi<35` : Filter saham
    - ...dan masih banyak lagi.
    """)

with tab2:
    st.subheader("Database Monitor (SQLite)")
    if os.path.exists(DB_PATH):
        try:
            conn = sqlite3.connect(DB_PATH)
            # Cek tabel yang ada
            tables = pd.read_sql_query("SELECT name FROM sqlite_master WHERE type='table';", conn)
            st.write("**Tabel yang tersedia:**", tables['name'].tolist())
            
            selected_table = st.selectbox("Pilih Tabel untuk dilihat:", tables['name'].tolist())
            if selected_table:
                df = pd.read_sql_query(f"SELECT * FROM {selected_table} LIMIT 100", conn)
                st.dataframe(df, use_container_width=True)
                st.caption(f"Menampilkan 100 baris pertama dari tabel `{selected_table}`.")
            conn.close()
        except Exception as e:
            st.error(f"Gagal membaca database: {e}")
    else:
        st.warning("Database `sahamku.db` belum ada. Jalankan `python scripts/backfill.py` di folder `sahamku` untuk membuatnya.")

with tab3:
    st.subheader("Jalankan Job Manual (CLI)")
    st.write("Jalankan perintah bot secara manual dan lihat output terminalnya di sini.")
    
    venv_python = os.path.join(PROJECT_DIR, ".venv", "bin", "python")
    # Fallback ke venv global jika .venv tidak ada
    if not os.path.exists(venv_python):
        venv_python = "python" 

    job_option = st.selectbox(
        "Pilih Job:",
        ["aftermarket", "premarket", "compute", "global"]
    )
    
    if st.button("▶️ Jalankan Job", type="primary"):
        with st.spinner(f"Menjalankan job `{job_option}`... (Mohon tunggu)"):
            cmd = [venv_python, "scripts/run_job.py", job_option]
            try:
                result = subprocess.run(cmd, cwd=PROJECT_DIR, capture_output=True, text=True, timeout=120)
                if result.returncode == 0:
                    st.success(f"Job `{job_option}` selesai!")
                    st.code(result.stdout, language="text")
                else:
                    st.error("Terjadi error:")
                    st.code(result.stderr, language="text")
            except Exception as e:
                st.error(f"Error: {e}")
