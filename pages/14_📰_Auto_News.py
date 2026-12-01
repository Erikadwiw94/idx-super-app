import streamlit as st
import os

st.set_page_config(page_title="Auto News", page_icon="📰", layout="wide")
st.title("📰 Auto News - Laporan Harian & Berita Lokal")
st.write("Menampilkan laporan yang dihasilkan oleh proyek `auto-news` di server.")

base_dir = "/home/server/auto-news"
report_file = os.path.join(base_dir, "daily_report.md")

# Cek apakah folder ada
if not os.path.exists(base_dir):
    st.error(f"Folder {base_dir} tidak ditemukan. Pastikan proyek auto-news sudah di-clone.")
    st.stop()

# Pilihan tampilan
opsi = st.radio("Pilih tampilan:", ["Laporan Harian (daily_report.md)", "File Lain di Folder auto-news"])

if opsi == "Laporan Harian (daily_report.md)":
    target_file = report_file
else:
    files = [f for f in os.listdir(base_dir) if os.path.isfile(os.path.join(base_dir, f))]
    if not files:
        st.warning("Tidak ada file di folder auto-news.")
        st.stop()
    selected_file = st.selectbox("Pilih file:", files)
    target_file = os.path.join(base_dir, selected_file)

if st.button("📄 Tampilkan", type="primary"):
    if not os.path.exists(target_file):
        st.error(f"File tidak ditemukan: {target_file}")
        st.info("Jalankan script `run_daily_analysis.sh` di folder auto-news untuk menghasilkan laporan.")
        st.stop()

    with open(target_file, "r", encoding="utf-8") as f:
        content = f.read()

    st.success(f"Menampilkan: {os.path.basename(target_file)}")
    if target_file.endswith(".md"):
        st.markdown(content)
    elif target_file.endswith(".json"):
        import json
        try:
            data = json.loads(content)
            st.json(data)
        except:
            st.code(content, language="json")
    else:
        st.code(content, language="text")
