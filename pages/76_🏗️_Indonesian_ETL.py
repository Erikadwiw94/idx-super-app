import streamlit as st
import os

# Path ke folder proyek
PROJECT_DIR = "/home/server/Indonesian-Stock-Data-ETL"

st.set_page_config(page_title="Indonesian Stock Data ETL", layout="wide")
st.title("🏗️ Indonesian Stock Data ETL Pipeline")
st.markdown("""
Proyek **ETL (Extract, Transform, Load)** untuk mengumpulkan data saham dari IDN Financials, 
memprosesnya dengan Pandas, dan menyimpannya ke database relasional PostgreSQL.
""")

tab1, tab2, tab3 = st.tabs(["📊 Dashboard Visualisasi", "🗄️ Skema Database (ERD)", "⚙️ Cara Menjalankan ETL"])

with tab1:
    st.subheader("Dashboard Overview")
    st.write("Visualisasi hasil dari data yang telah berhasil diekstrak dan dimuat ke database.")
    
    # Path ke gambar dashboard
    dashboard_img = os.path.join(PROJECT_DIR, "Data Visualization", "dashboard.png")
    
    if os.path.exists(dashboard_img):
        st.image(dashboard_img, caption="Dashboard Analisis Saham IDN Financials", use_container_width=True)
    else:
        st.warning("File gambar `dashboard.png` tidak ditemukan di folder `Data Visualization`.")

with tab2:
    st.subheader("Entity Relationship Diagram (ERD)")
    st.markdown("""
    Proyek ini menggunakan PostgreSQL dengan skema relasional yang terdiri dari 4 tabel utama:
    *   **companies**: Menyimpan data emiten (kode, nama, market cap).
    *   **sectors**: Menyimpan daftar sektor industri.
    *   **profit**: Menyimpan data profitabilitas tahunan.
    *   **pricehistory**: Menyimpan riwayat harga saham harian.
    """)
    
    col1, col2 = st.columns(2)
    with col1:
        erd_img = os.path.join(PROJECT_DIR, "Data Storing", "design", "ERD.png")
        if os.path.exists(erd_img):
            st.image(erd_img, caption="Entity Relationship Diagram", use_container_width=True)
        else:
            st.warning("File `ERD.png` tidak ditemukan.")
            
    with col2:
        rel_img = os.path.join(PROJECT_DIR, "Data Storing", "design", "Relasional.png")
        if os.path.exists(rel_img):
            st.image(rel_img, caption="Diagram Relasional", use_container_width=True)
        else:
            st.warning("File `Relasional.png` tidak ditemukan.")

with tab3:
    st.subheader("Panduan Menjalankan Scraper (Selenium)")
    st.write("Proyek ini menggunakan Jupyter Notebook dan Selenium untuk melakukan scraping. Berikut adalah ringkasan langkahnya:")
    
    st.code("""
# 1. Install dependencies
pip install notebook selenium webdriver-manager beautifulsoup4 pandas sqlalchemy psycopg2-binary

# 2. Masuk ke folder scraping
cd "/home/server/Indonesian-Stock-Data-ETL/Data Scraping/src"

# 3. Pastikan PostgreSQL berjalan dan buat database
# (Jalankan di terminal terpisah)
psql -U postgres
CREATE DATABASE titans;

# 4. Sesuaikan kredensial di scraping.ipynb
# 'postgresql://<username>:<password>@localhost:<port>/titans'

# 5. Jalankan Notebook
jupyter nbconvert --to notebook --execute scraping.ipynb
    """, language="bash")
    
    st.info("💡 **Catatan:** Karena proses *scraping* menggunakan Selenium dan Chrome, sangat disarankan untuk menjalankannya secara manual di terminal (bukan dari dalam Streamlit) agar tidak membebani server web.")
