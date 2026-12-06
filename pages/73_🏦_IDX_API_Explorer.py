import streamlit as st
import pandas as pd
import sys
import os
from dataclasses import asdict

# Tambahkan path ke folder proyek agar bisa import IDXClient
PROJECT_DIR = "/home/server/idx-indonesia-stock-exchange"
sys.path.append(PROJECT_DIR)

try:
    from scripts.idx_client import IDXClient
except ImportError as e:
    st.error(f"Gagal mengimport IDXClient. Pastikan dependensi sudah terinstall. Error: {e}")
    st.stop()

st.set_page_config(page_title="IDX API Explorer", layout="wide")
st.title("🏦 IDX Market Data Explorer")
st.markdown("Akses data resmi Bursa Efek Indonesia secara langsung (Real-time & Historis).")

# Inisialisasi Client (beri delay agar tidak diblokir IDX)
@st.cache_resource
def get_client():
    return IDXClient(delay=1.0)

client = get_client()

tab1, tab2, tab3, tab4 = st.tabs(["📊 Indeks Pasar", "🚀 Top Movers", "🏢 Profil Perusahaan", "💰 Data Fundamental"])

with tab1:
    st.subheader("Indeks Pasar (IHSG, LQ45, dll)")
    if st.button("Tarik Data Indeks", key="btn_index"):
        with st.spinner("Menarik data indeks dari IDX..."):
            try:
                indices = client.get_index_list()
                if indices:
                    df_idx = pd.DataFrame([asdict(i) for i in indices])
                    st.dataframe(df_idx, use_container_width=True)
                else:
                    st.warning("Tidak ada data indeks yang diterima.")
            except Exception as e:
                st.error(f"Error: {e}")

with tab2:
    st.subheader("Top Movers (Gainers / Losers)")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Tarik Top Gainers", key="btn_gainers"):
            with st.spinner("Menarik data top gainers..."):
                try:
                    gainers = client.get_top_gainer()
                    if gainers:
                        df_gain = pd.DataFrame([asdict(g) for g in gainers])
                        st.dataframe(df_gain, use_container_width=True)
                except Exception as e:
                    st.error(f"Error: {e}")
    
    with col2:
        if st.button("Tarik Top Volume", key="btn_volume"):
            with st.spinner("Menarik data top volume..."):
                try:
                    volumes = client.get_top_volume()
                    if volumes:
                        df_vol = pd.DataFrame([asdict(v) for v in volumes])
                        st.dataframe(df_vol, use_container_width=True)
                except Exception as e:
                    st.error(f"Error: {e}")

with tab3:
    st.subheader("Profil Perusahaan Tercatat")
    if st.button("Tarik Semua Profil Perusahaan", key="btn_profiles"):
        with st.spinner("Menarik data profil perusahaan (mungkin butuh beberapa detik)..."):
            try:
                companies = client.get_company_profiles()
                if 'data' in companies:
                    df_comp = pd.DataFrame(companies['data'])
                    st.dataframe(df_comp, use_container_width=True)
                else:
                    st.json(companies)
            except Exception as e:
                st.error(f"Error: {e}")

with tab4:
    st.subheader("Data Fundamental (ROE, PER, PBV)")
    col_y, col_q = st.columns(2)
    with col_y:
        year = st.number_input("Tahun", min_value=2010, max_value=2026, value=2024)
    with col_q:
        quarter = st.selectbox("Kuartal", [1, 2, 3, 4], index=3)
        
    if st.button("Tarik Data Fundamental", key="btn_fundamental"):
        with st.spinner("Menarik data fundamental... (IDX membatasi request, harap tunggu)"):
            try:
                # Gunakan delay lebih lama untuk data fundamental
                financials = client.get_financial_data(period_year=year, period_quarter=quarter)
                if 'data' in financials and financials['data']:
                    df_fin = pd.DataFrame(financials['data'])
                    st.dataframe(df_fin, use_container_width=True)
                else:
                    st.warning("Data fundamental tidak ditemukan untuk periode ini.")
            except Exception as e:
                st.error(f"Error: {e}. Coba lagi beberapa saat lagi.")
