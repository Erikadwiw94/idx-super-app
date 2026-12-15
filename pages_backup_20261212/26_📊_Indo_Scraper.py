import streamlit as st
import os
import pandas as pd

st.set_page_config(page_title="Indo Scraper", page_icon="📊", layout="wide")
st.title("📊 Indo Scraper - Data Saham Indonesia")
st.write("Menampilkan hasil scraping dari proyek `indonesia-stocks-scraper`.")

base_dir = "/home/server/indonesia-stocks-scraper"

if not os.path.exists(base_dir):
    st.error(f"Folder {base_dir} tidak ditemukan.")
    st.stop()

# Cek apakah app.py ada
app_file = os.path.join(base_dir, "app.py")
if os.path.exists(app_file):
    st.info(f"ℹ️ Proyek Indo Scraper memiliki aplikasi Streamlit sendiri di `{app_file}`.")
    st.write("Jika ingin menjalankan aplikasi aslinya secara terpisah, jalankan:")
    st.code(f"cd {base_dir}\nsource venv/bin/activate\nstreamlit run app.py --server.port 8510", language="bash")

# Cari file data di folder
st.divider()
st.subheader("📂 File Data Lokal")
data_files = []
for root, dirs, files in os.walk(base_dir):
    for f in files:
        if f.endswith(('.csv', '.xlsx', '.json')):
            data_files.append(os.path.join(root, f))

if not data_files:
    st.warning("Tidak ada file data (CSV/Excel/JSON) di folder ini.")
    st.info("Jalankan scraper terlebih dahulu untuk menghasilkan data.")
else:
    selected = st.selectbox("Pilih file:", [os.path.relpath(f, base_dir) for f in data_files])
    file_path = os.path.join(base_dir, selected)
    
    if st.button("📄 Tampilkan", type="primary"):
        try:
            if file_path.endswith('.csv'):
                df = pd.read_csv(file_path)
            elif file_path.endswith(('.xlsx', '.xls')):
                df = pd.read_excel(file_path)
            else:
                import json
                with open(file_path, 'r') as f:
                    df = pd.DataFrame(json.load(f))
            st.success(f"✅ {len(df)} baris dimuat")
            st.dataframe(df, width="stretch", hide_index=True)
        except Exception as e:
            st.error(f"Gagal membaca: {e}")
