import streamlit as st
import os
import pandas as pd
import streamlit.components.v1 as components

PROJECT_DIR = "/home/server/discounted-cash-flow"

st.set_page_config(page_title="DCF Valuation", layout="wide")
st.title("💸 Discounted Cash Flow (DCF) Analysis")
st.markdown("""
**Valuasi intrinsik menggunakan metode DCF.** 
Proyek ini menghitung nilai wajar saham berdasarkan proyeksi arus kas masa depan yang didiskon ke nilai sekarang.
""")

tab1, tab2, tab3 = st.tabs(["📊 Hasil Perhitungan (Output)", "📓 Notebook Analisis", "🗄️ Data Mentah (Input)"])

with tab1:
    st.subheader("Hasil Valuasi DCF")
    result_file = os.path.join(PROJECT_DIR, "output", "discounted-cash-flow-result.csv")
    
    if os.path.exists(result_file):
        df_result = pd.read_csv(result_file)
        st.dataframe(df_result, use_container_width=True)
        st.info(f"Total baris data: {len(df_result)}")
    else:
        st.warning("File hasil perhitungan tidak ditemukan.")

with tab2:
    st.subheader("Jupyter Notebook Analisis")
    st.write("Berikut adalah dokumentasi lengkap (kode dan penjelasan) dari notebook aslinya.")
    
    html_file = os.path.join(PROJECT_DIR, "discounted-cash-flow.html")
    if os.path.exists(html_file):
        with open(html_file, 'r', encoding='utf-8') as f:
            html_content = f.read()
        # Tampilkan HTML di dalam iframe Streamlit
        components.html(html_content, height=800, scrolling=True)
    else:
        st.warning("File HTML notebook tidak ditemukan. Pastikan kamu sudah menjalankan perintah `jupyter nbconvert` di Tahap 1.")

with tab3:
    st.subheader("Data Mentah Keuangan (2017-2018)")
    st.write("Data laporan keuangan yang dijadikan dasar perhitungan DCF.")
    
    input_dir = os.path.join(PROJECT_DIR, "input")
    if os.path.exists(input_dir):
        csv_files = [f for f in os.listdir(input_dir) if f.endswith('.csv')]
        selected_csv = st.selectbox("Pilih File Data:", csv_files)
        
        if selected_csv:
            file_path = os.path.join(input_dir, selected_csv)
            try:
                df = pd.read_csv(file_path)
                st.dataframe(df.head(50), use_container_width=True)
            except Exception as e:
                st.error(f"Gagal membaca CSV: {e}")
    else:
        st.warning("Folder input tidak ditemukan.")
