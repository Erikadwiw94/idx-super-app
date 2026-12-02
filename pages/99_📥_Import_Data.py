import io
import streamlit as st
import pandas as pd
from utils.file_import import parse_excel, parse_pdf, normalize
from utils.db_upload import save, load, get_summary, get_dates, get_tickers

st.set_page_config(page_title="Import Data", layout="wide")
st.title("📥 Import Data Massal (Excel / PDF)")
st.info("💡 **Tips:** Anda bisa memblok banyak file (misal: 1 bulan data) sekaligus di jendela upload.")

# ==========================================
# BAGIAN 1: UPLOAD DATA
# ==========================================
files = st.file_uploader(
    "Upload banyak file Excel atau PDF sekaligus", 
    type=["xlsx", "xls", "csv", "pdf"], 
    accept_multiple_files=True
)

default_ticker = st.text_input("Ticker default (jika file PDF tidak memuat kode saham)", "BBCA")

if files:
    all_dfs = []
    failed_files = []
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    for i, f in enumerate(files):
        status_text.text(f"Memproses file {i+1}/{len(files)}: {f.name}")
        try:
            if f.name.lower().endswith("pdf"):
                raw = parse_pdf(io.BytesIO(f.read()))
            elif f.name.lower().endswith("csv"):
                raw = pd.read_csv(io.BytesIO(f.read()))
            else:
                raw = parse_excel(io.BytesIO(f.read()))

            clean = normalize(raw, default_ticker=default_ticker)
            clean["source_file"] = f.name 
            all_dfs.append(clean)
            
        except Exception as e:
            failed_files.append({"file": f.name, "error": str(e)})
            
        progress_bar.progress((i + 1) / len(files))

    status_text.text("Selesai membaca file!")

    if all_dfs:
        combined_df = pd.concat(all_dfs, ignore_index=True)
        st.success(f"✅ Berhasil memproses {len(all_dfs)} file. Total {len(combined_df)} baris data terkumpul.")
        
        with st.expander("Lihat Preview Gabungan Data"):
            st.dataframe(combined_df.tail(100), use_container_width=True)

        if st.button("💾 Simpan SEMUA Data ke Database", type="primary"):
            with st.spinner("Menyimpan ke database..."):
                save(combined_df)
                st.success(f"🎉 Berhasil menyimpan {len(combined_df)} baris ke database (stock_data.db)!")
                st.rerun() # Refresh halaman agar data di bawah langsung update
    
    if failed_files:
        st.warning(f"⚠️ Ada {len(failed_files)} file yang gagal diproses:")
        st.json(failed_files)


# ==========================================
# BAGIAN 2: DATABASE EXPLORER (BARU)
# ==========================================
st.divider()
st.header("🗄️ Cek Data di Database")

saved = load()
if saved.empty:
    st.info("Database masih kosong. Silakan upload file Excel terlebih dahulu.")
else:
    # 1. Tampilkan Metrik Utama
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Baris Data", f"{len(saved):,}")
    col2.metric("Jumlah Saham Unik", f"{saved['ticker'].nunique():,}")
    col3.metric("Jumlah Hari Perdagangan", f"{saved['date'].nunique():,}")

    st.subheader("📅 Riwayat Upload per Tanggal")
    summary_df = get_summary()
    st.dataframe(summary_df, use_container_width=True)

    st.subheader("🔍 Cek Data Spesifik")
    col_filter1, col_filter2 = st.columns(2)
    
    # Filter Tanggal
    available_dates = get_dates()
    selected_date = col_filter1.selectbox("Pilih Tanggal:", available_dates)
    
    if selected_date:
        # Filter Saham (hanya yang ada di tanggal tersebut)
        available_tickers = get_tickers(selected_date)
        selected_ticker = col_filter2.selectbox("Pilih Kode Saham:", ["Semua Saham"] + available_tickers)
        
        # Query data
        if selected_ticker == "Semua Saham":
            filtered_data = saved[saved['date'].dt.strftime('%Y-%m-%d') == selected_date]
        else:
            filtered_data = saved[(saved['date'].dt.strftime('%Y-%m-%d') == selected_date) & (saved['ticker'] == selected_ticker)]
            
        st.dataframe(filtered_data, use_container_width=True)
