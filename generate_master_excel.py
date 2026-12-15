#!/usr/bin/env python3
"""Generate Excel Master Table dari uploaded_prices SQLite untuk Super Screener."""
import sqlite3
import pandas as pd
from pathlib import Path
from datetime import datetime

DB = "/home/server/idx-super-app/stock_data.db"
OUT_DIR = "/home/server/idx-super-app/data"  # ← sesuaikan dengan path yang dicari kode
OUT_DIR_PATH = Path(OUT_DIR)
OUT_DIR_PATH.mkdir(exist_ok=True, parents=True)

# Baca data terbaru per ticker (bisa juga 1 tanggal spesifik)
conn = sqlite3.connect(DB)

# Ambil data per ticker (close terakhir + foreign_buy/sell + bid/offer)
query = """
SELECT
    u.*
FROM uploaded_prices u
INNER JOIN (
    SELECT ticker, MAX(date) as max_date
    FROM uploaded_prices
    GROUP BY ticker
) latest ON u.ticker = latest.ticker AND u.date = latest.max_date
"""
df = pd.read_sql(query, conn)
conn.close()

print(f"📊 Total baris (per ticker, date terbaru): {len(df)}")
print(f"📋 Kolom tersedia: {list(df.columns)}")

# Cek kolom foreign/bid/offer terisi
for col in ['foreign_buy', 'foreign_sell', 'bid', 'offer', 'bid_volume', 'offer_volume']:
    if col in df.columns:
        n = df[col].notna().sum()
        print(f"   {col}: {n} terisi dari {len(df)}")

# Simpan ke Excel (satu file, multiple sheet — atau satu sheet flat)
out_file = OUT_DIR_PATH / f"Master_Table_{datetime.now().strftime('%Y%m%d')}.xlsx"
with pd.ExcelWriter(out_file, engine='openpyxl') as writer:
    df.to_excel(writer, sheet_name="Master", index=False)

print(f"\n✅ File disimpan: {out_file}")
print(f"   Ukuran: {out_file.stat().st_size / 1024:.1f} KB")
