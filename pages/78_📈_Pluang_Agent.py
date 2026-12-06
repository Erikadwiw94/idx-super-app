import streamlit as st
import subprocess
import os

PROJECT_DIR = "/home/server/pluang-investing-agent"

st.set_page_config(page_title="Pluang Investing Agent", layout="wide")
st.title("📈 Pluang Investing Agent (v3.2)")
st.markdown("""
**Execution-Safe, Long-Term Wealth Compounding System.**
Menjalankan mesin deterministik Python untuk audit portofolio, screening pasar, dan telemetri performa.
""")

tab1, tab2, tab3 = st.tabs(["📊 Portfolio Dashboard", "🔍 Market Screener", "📈 Performance Telemetry"])

# TAB 1: DASHBOARD
with tab1:
    st.subheader("Portfolio Health & Risk Audit")
    st.write("Menjalankan `dashboard.py` untuk melihat alokasi aset, batasan (caps), dan skenario stres.")
    
    if st.button("Jalankan Dashboard", key="btn_dash"):
        with st.spinner("Menjalankan audit portofolio..."):
            try:
                result = subprocess.run(
                    ["python3", "dashboard.py"],
                    cwd=PROJECT_DIR,
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                if result.returncode == 0:
                    st.success("✅ Audit Selesai")
                    st.code(result.stdout, language="text")
                else:
                    st.error("❌ Gagal menjalankan dashboard:")
                    st.code(result.stderr, language="text")
            except Exception as e:
                st.error(f"Error: {e}")

# TAB 2: SCREENER
with tab2:
    st.subheader("Zero-Token Market Screener")
    st.write("Memindai 2.200+ saham US dan ~950 saham IDX tanpa memakan token LLM.")
    
    col1, col2 = st.columns(2)
    with col1:
        limit = st.number_input("Batas Jumlah Saham", min_value=1, max_value=50, value=5)
    with col2:
        use_idx = st.checkbox("Sertakan Saham IDX", value=True)
        
    if st.button("Jalankan Screener", key="btn_screen"):
        with st.spinner("Memindai pasar... (Proses ini mungkin memakan waktu 1-2 menit)"):
            cmd = ["python3", "market_screener.py", "--limit", str(limit)]
            if use_idx:
                cmd.append("--idx")
                
            try:
                result = subprocess.run(
                    cmd,
                    cwd=PROJECT_DIR,
                    capture_output=True,
                    text=True,
                    timeout=180
                )
                if result.returncode == 0:
                    st.success("✅ Screening Selesai")
                    st.code(result.stdout, language="text")
                else:
                    st.error("❌ Gagal menjalankan screener:")
                    st.code(result.stderr, language="text")
            except subprocess.TimeoutExpired:
                st.error("Waktu habis! Pasar mungkin terlalu luas untuk dipindai saat ini.")
            except Exception as e:
                st.error(f"Error: {e}")

# TAB 3: PERFORMANCE
with tab3:
    st.subheader("Performance Telemetry")
    st.write("Menghitung TWR, XIRR, CAGR, Max Drawdown, dan dampak nilai tukar (USD/IDR).")
    
    if st.button("Hitung Performa", key="btn_perf"):
        with st.spinner("Menghitung metrik performa..."):
            try:
                result = subprocess.run(
                    ["python3", "performance.py"],
                    cwd=PROJECT_DIR,
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                if result.returncode == 0:
                    st.success("✅ Perhitungan Selesai")
                    st.code(result.stdout, language="text")
                else:
                    st.error("❌ Gagal menjalankan performance.py:")
                    st.code(result.stderr, language="text")
            except Exception as e:
                st.error(f"Error: {e}")

st.divider()
st.info("💡 **Catatan:** Skrip ini berjalan dalam mode READ-ONLY (default) untuk keamanan. Tidak ada eksekusi order nyata yang dilakukan dari dashboard ini.")
