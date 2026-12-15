import streamlit as st
import yfinance as yf
import pandas as pd
from curl_cffi import requests as curl_requests
import time
import os

st.set_page_config(page_title="Update Data Massal", page_icon="🔄", layout="wide")
st.title("🔄 Update Data Saham Massal")
st.write("Unduh data historis (1 tahun terakhir) untuk banyak saham IDX sekaligus.")

# --- OPSI SUMBER SAHAM ---
mode = st.radio("Pilih Sumber Saham:", ["Input Manual", "Semua Saham IDX (Otomatis)"])

if mode == "Input Manual":
    default_tickers = "BBCA, BBRI, BMRI, TLKM, ASII, GOTO, BUMI, ANTM, BREN, TPIA"
    tickers_input = st.text_area(
        "Masukkan daftar kode saham (pisahkan dengan koma):",
        value=default_tickers,
        height=100
    )
    raw_tickers = tickers_input.replace("\n", ",").split(",")
    tickers = [t.strip().upper() + ".JK" for t in raw_tickers if t.strip() != ""]
else:
    st.info("Sistem akan mengambil daftar seluruh saham IDX (sekitar 900+ saham) dari repositori IDX-Data.")
    if st.button("📥 Ambil Daftar Saham IDX"):
        try:
            url = "https://raw.githubusercontent.com/heyhanief/IDX-Data/main/Universe"
            df_universe = pd.read_csv(url, header=None)
            st.session_state['all_tickers'] = [f"{t}.JK" for t in df_universe[0].astype(str)]
            st.success(f"✅ Berhasil memuat {len(st.session_state['all_tickers'])} saham IDX.")
        except Exception as e:
            st.error(f"Gagal mengambil daftar saham: {e}")
    
    tickers = st.session_state.get('all_tickers', [])

# --- TOMBOL MULAI ---
if st.button("🚀 Mulai Update Data", type="primary", use_container_width=True):
    if not tickers:
        st.error("Daftar saham kosong. Silakan ambil daftar atau masukkan manual.")
        st.stop()
        
    st.warning(f"⏳ Memproses {len(tickers)} saham. Proses ini memakan waktu 10-20 menit. Jangan tutup tab ini.")
    
    status = st.status(f"Memulai unduhan data untuk {len(tickers)} saham...", expanded=True)
    progress_bar = st.progress(0)
    
    # Bagi menjadi batch (50 saham per batch agar lebih cepat tapi aman)
    batch_size = 50
    batches = [tickers[i:i + batch_size] for i in range(0, len(tickers), batch_size)]
    
    all_data = []
    berhasil = 0
    gagal = 0
    
    session = curl_requests.Session(impersonate="chrome")
    
    for i, batch in enumerate(batches):
        status.write(f"⏳ Mengunduh batch {i+1}/{len(batches)} ({len(batch)} saham)...")
        
        try:
            df = yf.download(
                batch, 
                period="1y", 
                group_by='ticker', 
                progress=False, 
                threads=False, # Wajib False untuk mencegah blokir Yahoo
                session=session
            )
            
            if not df.empty:
                all_data.append(df)
                berhasil += len(batch)
            else:
                gagal += len(batch)
                
        except Exception as e:
            status.write(f"⚠️ Gagal unduh batch {i+1}: {e}")
            gagal += len(batch)
        
        # Update progress
        progress_bar.progress((i + 1) / len(batches))
        time.sleep(2) # Jeda 2 detik agar tidak dianggap bot oleh Yahoo
        
    # --- SIMPAN ---
    if all_data:
        status.write("💾 Menggabungkan dan menyimpan ke CSV...")
        final_df = pd.concat(all_data, axis=1)
        filename = "data_saham_idx_massal.csv"
        final_df.to_csv(filename)
        
        st.cache_data.clear() # Bersihkan cache agar halaman lain update
        
        status.update(label=f"✅ Selesai! {berhasil} saham berhasil, {gagal} gagal.", state="complete", expanded=False)
        st.success(f"🎉 Data berhasil disimpan ke **{filename}**!")
        
        with open(filename, "rb") as file:
            st.download_button(
                label="⬇️ Download Data CSV (Bisa 100+ MB)",
                data=file,
                file_name=filename,
                mime="text/csv"
            )
    else:
        status.update(label="❌ Gagal! Tidak ada data yang berhasil diunduh.", state="error", expanded=True)
        st.error("Yahoo Finance memblokir koneksi server Anda.")
