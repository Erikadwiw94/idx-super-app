import streamlit as st
import pandas as pd
import os

st.set_page_config(page_title="Fundamental Screener", page_icon="📊", layout="wide")

st.title("📊 Fundamental Screener (IDX)")
st.write("Data fundamental saham IDX yang diambil langsung dari Yahoo Finance.")
st.divider()

# Path ke file Excel yang baru saja kita buat
EXCEL_PATH = "/home/server/idx-fundamental-analysis/Fundamental_IDX_Full.xlsx"

@st.cache_data(ttl=300)
def load_data():
    if os.path.exists(EXCEL_PATH):
        df = pd.read_excel(EXCEL_PATH)
        # Bersihkan data agar formatnya rapi
        df['Market Cap'] = pd.to_numeric(df['Market Cap'], errors='coerce').fillna(0)
        df['PER'] = pd.to_numeric(df['PER'], errors='coerce').fillna(0)
        df['PBV'] = pd.to_numeric(df['PBV'], errors='coerce').fillna(0)
        df['ROE'] = pd.to_numeric(df['ROE'], errors='coerce').fillna(0)
        return df
    return None

df = load_data()

if df is None:
    st.error(f"❌ File data tidak ditemukan di {EXCEL_PATH}")
    st.info("Pastikan Anda sudah menjalankan script `bulk_fundamental_full.py` di folder `idx-fundamental-analysis`.")
    st.stop()

# --- FITUR FILTER (SCREENER) ---
st.subheader("🔍 Filter Saham")
col1, col2, col3 = st.columns(3)

with col1:
    # Filter Sektor
    sectors = ['Semua'] + df['Sektor'].dropna().unique().tolist()
    selected_sector = st.selectbox("Pilih Sektor:", sectors)

with col2:
    # Filter PER (Price to Earnings Ratio)
    max_per = st.slider("Maksimal PER (Valuasi):", min_value=0.0, max_value=100.0, value=30.0, step=1.0)

with col3:
    # Filter ROE (Return on Equity)
    min_roe = st.slider("Minimal ROE (Profitabilitas):", min_value=-1.0, max_value=1.0, value=0.0, step=0.05, format="%.2f")

# --- TERAPKAN FILTER ---
filtered_df = df.copy()

if selected_sector != 'Semua':
    filtered_df = filtered_df[filtered_df['Sektor'] == selected_sector]

# Filter PER (hanya jika PER > 0, karena PER negatif berarti perusahaan rugi)
filtered_df = filtered_df[(filtered_df['PER'] <= max_per) & (filtered_df['PER'] > 0)]
filtered_df = filtered_df[filtered_df['ROE'] >= min_roe]

# --- TAMPILKAN TABEL ---
st.divider()
st.subheader(f"📋 Hasil Screener ({len(filtered_df)} Saham Ditemukan)")

# Format kolom agar lebih cantik saat ditampilkan
display_df = filtered_df.copy()
display_df['Harga'] = display_df['Harga'].apply(lambda x: f"Rp {x:,.0f}" if pd.notnull(x) else "N/A")
display_df['Market Cap'] = display_df['Market Cap'].apply(lambda x: f"Rp {x/1e12:.2f} T" if x > 0 else "N/A")
display_df['PER'] = display_df['PER'].apply(lambda x: f"{x:.2f}" if x > 0 else "N/A")
display_df['PBV'] = display_df['PBV'].apply(lambda x: f"{x:.2f}" if x > 0 else "N/A")
display_df['ROE'] = display_df['ROE'].apply(lambda x: f"{x*100:.2f}%" if pd.notnull(x) else "N/A")

# Urutkan berdasarkan Market Cap terbesar
display_df = display_df.sort_values(by='Market Cap', ascending=False)

st.dataframe(
    display_df[['Ticker', 'Nama', 'Sektor', 'Harga', 'PER', 'PBV', 'ROE', 'Market Cap']],
    width="stretch",
    hide_index=True
)

st.caption("💡 Data diambil dari file Excel lokal. Untuk memperbarui data, jalankan script `bulk_fundamental_full.py` di folder `idx-fundamental-analysis`.")
