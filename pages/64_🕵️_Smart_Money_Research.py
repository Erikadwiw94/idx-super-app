import streamlit as st
import os
import pandas as pd

# Path absolut ke folder proyek
PROJECT_DIR = "/home/server/smart-money-idx"

st.set_page_config(page_title="Smart Money Research", layout="wide")
st.title("🕵️ Bandar Accumulation Analysis (Research)")
st.markdown("""
**Pendekatan Data Driven Berbasis Aktivitas Perdagangan 7 Hari.**
Proyek riset yang mengidentifikasi aktivitas akumulasi dan distribusi bandar di pasar saham Indonesia menggunakan data resmi IDX.
""")

# Layout tab
tab1, tab2, tab3 = st.tabs(["📊 Visualisasi Hasil", "📄 Laporan Lengkap (PDF)", "🗄️ Data Mentah (Excel)"])

with tab1:
    st.subheader("Hasil Visualisasi Analisis")
    st.write("Grafik ini dihasilkan dari skrip Python `Src/visualization.py`.")
    
    figures = [
        ("High Bandar vs Others", "high_vs_others.png"),
        ("Quantile vs Return", "quantile_vs_return.png"),
        ("Distribusi Bandar Score", "distribution_bandar_score.png"),
        ("Contoh Pergerakan Harga", "sample_price_movement.png")
    ]
    
    cols = st.columns(2)
    for i, (title, filename) in enumerate(figures):
        filepath = os.path.join(PROJECT_DIR, "Figures", filename)
        with cols[i % 2]:
            st.markdown(f"**{title}**")
            if os.path.exists(filepath):
                st.image(filepath, use_container_width=True)
            else:
                st.warning(f"File `{filename}` tidak ditemukan di folder Figures.")

with tab2:
    st.subheader("Laporan Penelitian Lengkap")
    st.write("Laporan disusun menggunakan LaTeX, berisi metodologi lengkap, tabel, rumus, dan visualisasi.")
    
    report_dir = os.path.join(PROJECT_DIR, "Report")
    pdf_files = [f for f in os.listdir(report_dir) if f.endswith('.pdf')] if os.path.exists(report_dir) else []
    
    if pdf_files:
        for pdf in pdf_files:
            pdf_path = os.path.join(report_dir, pdf)
            with open(pdf_path, "rb") as f:
                pdf_bytes = f.read()
            
            st.download_button(
                label=f"📥 Download Laporan: {pdf}",
                data=pdf_bytes,
                file_name=pdf,
                mime="application/pdf",
                type="primary"
            )
            st.info("Laporan dapat diunduh dan dibaca secara offline.")
    else:
        st.warning("File PDF tidak ditemukan di folder Report/.")

with tab3:
    st.subheader("Eksplorasi Data Mentah (IDX 7 Hari)")
    st.write("Data diambil dari *Daily Trading Summary* Bursa Efek Indonesia.")
    
    data_dir = os.path.join(PROJECT_DIR, "Data")
    if os.path.exists(data_dir):
        excel_files = [f for f in os.listdir(data_dir) if f.endswith('.xlsx')]
        if excel_files:
            selected_file = st.selectbox("Pilih Hari Data (R1 - R7):", excel_files)
            file_path = os.path.join(data_dir, selected_file)
            
            try:
                df = pd.read_excel(file_path)
                st.dataframe(df.head(100), use_container_width=True)
                st.caption(f"Menampilkan 100 baris pertama dari {len(df)} total baris.")
            except Exception as e:
                st.error(f"Gagal membaca file Excel: {e}")
        else:
            st.warning("File Excel tidak ditemukan di folder Data/.")
    else:
        st.warning("Folder Data tidak ditemukan.")
