import streamlit as st
import subprocess
import os
import pandas as pd

PROJECT_DIR = "/home/server/Bulk-Download-Table-From-IDX"
OUTPUT_DIR = os.path.join(PROJECT_DIR, "Stock Summary Folder")
# Path ke python di dalam venv proyek tersebut (jika ada)
PYTHON_EXE = os.path.join(PROJECT_DIR, "venv", "bin", "python")
if not os.path.exists(PYTHON_EXE):
    PYTHON_EXE = "python" # Fallback ke python global

st.set_page_config(page_title="IDX Bulk Download", layout="wide")
st.title("📥 IDX Bulk Data Downloader")
st.markdown("""
Unduh data ringkasan perdagangan (Stock Summary) langsung dari website resmi IDX.
*Menggunakan `cloudscraper` untuk menembus proteksi Cloudflare.*
""")

tab1, tab2 = st.tabs(["🚀 Jalankan Scraper", "📁 Lihat File Hasil Download"])

with tab1:
    st.subheader("Tarik Data dari IDX")
    
    # Input form
    days = st.number_input("Berapa hari bursa ke belakang yang ingin ditarik?", min_value=1, max_value=30, value=1)
    
    if st.button("Mulai Download", type="primary"):
        with st.spinner(f"Menarik data untuk {days} hari bursa ke belakang... (Mohon tunggu)"):
            
            # Perintah untuk menjalankan skrip
            cmd = [PYTHON_EXE, "idx-download.py"]
            
            try:
                # Jalankan proses dan kirimkan input 'days' ke terminal
                result = subprocess.run(
                    cmd,
                    cwd=PROJECT_DIR,
                    input=str(days), # Mengirim input "How many trading days back?"
                    capture_output=True,
                    text=True,
                    timeout=120 # Timeout 2 menit
                )
                
                if result.returncode == 0:
                    st.success("✅ Proses download selesai!")
                    with st.expander("Lihat Log Terminal", expanded=True):
                        st.code(result.stdout, language="text")
                else:
                    st.error("❌ Terjadi kesalahan saat menjalankan skrip:")
                    st.code(result.stderr, language="text")
                    
            except subprocess.TimeoutExpired:
                st.error("Waktu habis! Koneksi ke IDX mungkin terputus atau diblokir.")
            except Exception as e:
                st.error(f"Error: {e}")

with tab2:
    st.subheader("File Hasil Download")
    st.write("Berikut adalah file Excel yang berhasil diunduh dari IDX.")
    
    if os.path.exists(OUTPUT_DIR):
        files = [f for f in os.listdir(OUTPUT_DIR) if f.endswith('.xlsx')]
        
        if files:
            # Urutkan dari yang terbaru
            files.sort(reverse=True)
            selected_file = st.selectbox("Pilih file untuk dilihat:", files)
            
            if selected_file:
                file_path = os.path.join(OUTPUT_DIR, selected_file)
                
                # Tombol Download
                with open(file_path, "rb") as f:
                    st.download_button(
                        label=f"📥 Download {selected_file}",
                        data=f,
                        file_name=selected_file,
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )
                
                # Preview Data
                try:
                    df = pd.read_excel(file_path)
                    st.dataframe(df.head(20), use_container_width=True)
                    st.caption(f"Menampilkan 20 baris pertama dari {len(df)} total baris.")
                except Exception as e:
                    st.error(f"Gagal membaca file Excel: {e}")
        else:
            st.info("Belum ada file Excel yang diunduh. Jalankan Scraper di tab sebelah.")
    else:
        st.warning("Folder hasil download belum dibuat. Jalankan Scraper terlebih dahulu.")
