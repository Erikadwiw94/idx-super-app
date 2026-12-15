import streamlit as st
import sys
sys.path.insert(0, "/home/server/idx-super-app")
from utils.idx_bei_helper import run_idx

st.set_page_config(page_title="IDX-BEI Toolkit", layout="wide")
st.title("🏛️ IDX-BEI Toolkit")
st.markdown("Akses **26 command** dari idx-bei CLI langsung di Streamlit.")

tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Status", "📥 Data Scraper", "🕵️ Bandarmology", "⚙️ Advanced"
])

with tab1:
    st.subheader("Status Dataset")
    if st.button("🔄 Cek Status", key="btn_status"):
        with st.spinner("Mengambil status..."):
            out, err, code = run_idx(["status"])
            if code == 0:
                st.code(out, language="text")
            else:
                st.error(f"Error: {err}")

with tab2:
    st.subheader("Scrape Data")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("📈 Daily Ingestion", key="btn_daily"):
            with st.spinner("Scrape data hari ini..."):
                out, err, code = run_idx(["daily"])
                st.code(out if code == 0 else err, language="text")
    with col2:
        if st.button("💰 Financial Ratios", key="btn_financial"):
            with st.spinner("Scrape financial ratios..."):
                out, err, code = run_idx(["financial"])
                st.code(out if code == 0 else err, language="text")
    
    st.divider()
    st.markdown("**Custom Backfill**")
    c1, c2 = st.columns(2)
    start = c1.text_input("Start (YYYYMMDD)", "20250101")
    end = c2.text_input("End (YYYYMMDD)", "20251231")
    if st.button("🚀 Jalankan Backfill", key="btn_backfill"):
        with st.spinner(f"Backfill {start} → {end}... (bisa 2-5 menit)"):
            out, err, code = run_idx(
                ["backfill", "--start", start, "--end", end, "--concurrency", "4"],
                timeout=600,
            )
            st.code(out if code == 0 else err, language="text")

with tab3:
    st.subheader("Bandarmology Analyzer")
    st.caption("Analisis konsentrasi broker & flow")
    ticker = st.text_input("Kode Saham IDX (tanpa .JK):", "BBCA", key="bandar_ticker")
    top_n = st.slider("Top N Broker:", 5, 20, 10)
    if st.button("🔍 Analisis Bandarmology", key="btn_bandar"):
        with st.spinner(f"Menganalisis {ticker}..."):
            out, err, code = run_idx(
                ["bandarmology", ticker, "--top", str(top_n)]
            )
            if code == 0:
                st.code(out, language="text")
            else:
                st.error(err)

with tab4:
    st.subheader("Advanced Commands")
    cmd = st.selectbox("Pilih Command:", [
        "signals", "parquet", "compact", "query", "drift", "dividend"
    ])
    if st.button(f"▶️ Run `{cmd}`", key="btn_advanced"):
        with st.spinner(f"Menjalankan `{cmd}`..."):
            out, err, code = run_idx([cmd], timeout=600)
            st.code(out if code == 0 else err, language="text")
    
    st.divider()
    st.markdown("**🚀 Jalankan Dashboard Web Server**")
    st.code("""
# Di terminal (bukan Streamlit):
cd /home/server/idx-bei
uv run idx dashboard --port 8080
# Buka: http://192.168.161.1:8080
    """, language="bash")
    st.info("Dashboard web interaktif tersedia di port 8080 — bisa di-iframe-kan ke Streamlit.")
