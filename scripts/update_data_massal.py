import yfinance as yf
import pandas as pd
from curl_cffi import requests as curl_requests
import time

# Daftar saham IDX yang ingin diunduh (bisa ditambah sesuai kebutuhan)
tickers = [
    "BBCA.JK", "BBRI.JK", "BMRI.JK", "TLKM.JK", "ASII.JK",
    "GOTO.JK", "BUMI.JK", "ANTM.JK", "BREN.JK", "TPIA.JK"
]

print(f"⏳ Memulai unduhan data untuk {len(tickers)} saham IDX...")

# Setup anti-blokir menggunakan curl_cffi
session = curl_requests.Session(impersonate="chrome")

# Unduh data secara massal
try:
    data = yf.download(
        tickers, 
        period="1y", # Mengambil data 1 tahun terakhir
        group_by='ticker', 
        progress=False,
        threads=False,
        session=session
    )
    
    # Simpan ke file CSV
    filename = "data_saham_idx_massal.csv"
    data.to_csv(filename)
    print(f"✅ SUKSES! Data berhasil disimpan ke file: {filename}")
    
except Exception as e:
    print(f"❌ Gagal mengunduh data: {e}")
