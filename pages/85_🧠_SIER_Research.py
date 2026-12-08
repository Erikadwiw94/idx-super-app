import streamlit as st
import os

PROJECT_DIR = "/home/server/SIER"

st.set_page_config(page_title="SIER - Equity Research", layout="wide")
st.title("🧠 SIER - Systematic Indonesian Equity Research")
st.markdown("""
**Foundation-model forecasting and systematic stock ranking for the Indonesian equity market.**
Proyek riset yang menggunakan model **Kronos** (Time-Series Foundation Model) untuk memprediksi pergerakan harga saham IDX dan menghasilkan *ranking* saham.
""")

tab1, tab2, tab3 = st.tabs(["📊 Temuan Utama (Findings)", "🏗️ Arsitektur Sistem", "⚙️ Cara Menjalankan"])

with tab1:
    st.subheader("Live Observations (15-Minute Timeframe)")
    st.write("Model 15 menit terbukti paling efektif untuk mendeteksi saham yang berpotensi menyentuh ARA (Auto Rejection Atas).")
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric(label="GTSI (3 Aug 2026)", value="≥15%", delta="TF15 Top 5")
    with col2:
        st.metric(label="CBPE (4 Aug 2026)", value="25% ARA", delta="TF15 Rank 7")
        
    st.info("""
    **Catatan Penting:** 
    *Screener ini dijalankan setelah sesi bursa sebelumnya ditutup (menggunakan bar 15:45 WIB) dan sebelum sesi berikutnya dibuka. 
    Ini adalah observasi live, bukan jaminan performa masa depan.*
    """)
    
    st.subheader("Backtest Performance (Pattern Reranking)")
    st.markdown("""
    | Checkpoint | Base Top-5 Precision | With Technical Reranking | Change |
    |---|---|---|---|
    | Validated no-refit E15 | 49.27% | **54.15%** | **+4.88 pp** |
    | Production refit E4 | 52.68% | **55.61%** | **+2.93 pp** |
    """)

with tab2:
    st.subheader("System Architecture")
    st.markdown("""
    Alur pemrosesan data dari IDX hingga menjadi *ranking* saham:
    1. **IDX Universe & OHLCV Data:** Mengambil data 958 saham IDX (Daily, 30m, 15m).
    2. **Kronos Fine-tuning:** Melatih model *foundation* (menggunakan NVIDIA A100, 800K training windows).
    3. **Probabilistic Forecasts:** Menghasilkan prediksi arah harga dan volume.
    4. **Cross-sectional Ranking:** Memeringkat saham berdasarkan kekuatan prediksi.
    5. **Optional Technical Experiments:** Uji coba sinyal teknikal (breakout, reversal).
    6. **Risk Filters:** Filter likuiditas, volatilitas, dan anomali pasar.
    """)
    
    # Tampilkan gambar jika ada (misal arsitektur)
    st.info("Proyek ini menggunakan PyTorch dan model Kronos yang di-fine-tune.")

with tab3:
    st.subheader("Panduan Menjalankan (Daily Screener)")
    st.write("Proyek ini membutuhkan environment Python 3.11 dan library `uv`. Berikut adalah perintah untuk menjalankan *screener* harian:")
    
    st.code("""
# 1. Masuk ke folder Daily Screener
cd "/home/server/SIER/Daily Screener"

# 2. Sinkronisasi environment (menggunakan uv)
uv sync

# 3. Update data Parquet (jalankan setelah bursa tutup)
uv run python update_tf15_parquet.py

# 4. Proyeksi untuk sesi berikutnya (jalankan sebelum bursa buka)
uv run python project_tf15_next_session.py
    """, language="bash")
    
    st.warning("⚠️ **Catatan:** Menjalankan model PyTorch ini membutuhkan GPU dan resource memori yang sangat besar. Sangat disarankan untuk menjalankannya di server terpisah, bukan di dalam Streamlit.")
