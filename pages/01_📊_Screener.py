import streamlit as st
import pandas as pd
import os

st.set_page_config(page_title="Screener", page_icon="📊", layout="wide")
st.title("📊 Fundamental Screener (Native)")
st.write("Filter 912 saham IDX berdasarkan metrik fundamental.")
st.divider()

EXCEL_PATH = "/home/server/idx-fundamental-analysis/Fundamental_IDX_Full.xlsx"

@st.cache_data(ttl=300)
def load_data():
    if os.path.exists(EXCEL_PATH):
        try:
            df = pd.read_excel(EXCEL_PATH)
            for col in ['Market Cap', 'PER', 'PBV', 'ROE']:
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
            return df
        except: return None
    return None

df = load_data()
if df is None:
    st.error(f"❌ File data tidak ditemukan di {EXCEL_PATH}")
    st.info("Pastikan Anda sudah menjalankan script `bulk_fundamental_full.py`.")
    st.stop()

st.subheader("🔍 Filter Saham")
col1, col2, col3 = st.columns(3)
with col1:
    sectors = ['Semua'] + sorted(df['Sektor'].dropna().unique().tolist())
    selected_sector = st.selectbox("Sektor:", sectors)
with col2:
    max_per = st.slider("Maksimal PER:", 0.0, 100.0, 30.0, 1.0)
with col3:
    min_roe = st.slider("Minimal ROE:", -1.0, 1.0, 0.0, 0.05, format="%.2f")

filtered_df = df.copy()
if selected_sector != 'Semua':
    filtered_df = filtered_df[filtered_df['Sektor'] == selected_sector]
filtered_df = filtered_df[(filtered_df['PER'] <= max_per) & (filtered_df['PER'] > 0)]
filtered_df = filtered_df[filtered_df['ROE'] >= min_roe]

st.divider()
st.subheader(f"📋 Hasil ({len(filtered_df)} Saham)")

display_df = filtered_df.copy()
display_df['Harga'] = display_df['Harga'].apply(lambda x: f"Rp {x:,.0f}" if pd.notnull(x) else "N/A")
display_df['Market Cap'] = display_df['Market Cap'].apply(lambda x: f"Rp {x/1e12:.2f} T" if x > 0 else "N/A")
display_df['PER'] = display_df['PER'].apply(lambda x: f"{x:.2f}" if x > 0 else "N/A")
display_df['PBV'] = display_df['PBV'].apply(lambda x: f"{x:.2f}" if x > 0 else "N/A")
display_df['ROE'] = display_df['ROE'].apply(lambda x: f"{x*100:.2f}%" if pd.notnull(x) else "N/A")

st.dataframe(display_df[['Ticker', 'Nama', 'Sektor', 'Harga', 'PER', 'PBV', 'ROE', 'Market Cap']], use_container_width=True, hide_index=True)
