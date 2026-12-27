#!/usr/bin/env python3
"""Bulk import file CSV Agustus ke uploaded_prices."""
import glob
import re
import os
import pandas as pd
import sys

sys.path.insert(0, "/home/server/idx-super-app")

from utils.file_import import normalize
from utils.db_upload import save

AUGUST_DIR = "/home/server/idx_dataset/data"
AUGUST_GLOB = os.path.join(AUGUST_DIR, "stock_data_2026-08-*.csv")

files = sorted(glob.glob(AUGUST_GLOB))
print(f"📁 Ditemukan {len(files)} file Agustus")

if not files:
    print("❌ Tidak ada file. Cek path:", AUGUST_GLOB)
    sys.exit(1)

all_dfs = []
failed = []

for i, f in enumerate(files, 1):
    try:
        raw = pd.read_csv(f)
        # Tampilkan kolom file pertama saja
        if i == 1:
            print(f"📋 Kolom di {os.path.basename(f)}: {list(raw.columns)}")
            print(f"   Contoh baris:\n{raw.head(2).to_string()}\n")
        
        clean = normalize(raw, default_ticker="")
        clean["source_file"] = os.path.basename(f)
        # FILENAME_DATE_OVERRIDE: filename berisi ISO date yang reliable
        # Pattern: stock_data_2026-08-28.csv → 2026-08-28
        _fname = os.path.basename(f)
        _m = re.match(r"stock_data_(\d{4}-\d{2}-\d{2})\.csv", _fname)
        if _m:
            _iso_date = _m.group(1)
            if "date" in clean.columns:
                _orig_date = str(clean["date"].iloc[0]) if len(clean) > 0 else "?"
                if _orig_date != _iso_date:
                    print(f"   ⚠️  date column mismatch: {_orig_date} → override ke {_iso_date}")
            clean["date"] = _iso_date
        # else: leave as-is
        all_dfs.append(clean)
        print(f"✅ [{i}/{len(files)}] {os.path.basename(f)}: {len(clean)} baris")
    except Exception as e:
        failed.append({"file": os.path.basename(f), "error": str(e)})
        print(f"❌ [{i}/{len(files)}] {os.path.basename(f)}: {e}")

if all_dfs:
    combined = pd.concat(all_dfs, ignore_index=True)
    print(f"\n📊 Total baris siap disimpan: {len(combined)}")
    
    # Cek apakah ada bulan Agustus di data
    if "date" in combined.columns:
        combined["_bulan"] = pd.to_datetime(combined["date"]).dt.strftime("%Y-%m")
        print("📅 Distribusi bulan:")
        print(combined["_bulan"].value_counts().sort_index())
        combined = combined.drop(columns=["_bulan"])
    
    # Simpan ke DB
    # ⚡ FIX: ensure date column is datetime (normalize() returned string)
    if "date" in combined.columns:
        combined["date"] = pd.to_datetime(combined["date"], errors="coerce")
        print(f"📅 dtype date setelah convert: {combined['date'].dtype}")
        # drop rows dengan date invalid (kalau ada)
        before = len(combined)
        combined = combined.dropna(subset=["date"])
        if len(combined) < before:
            print(f"⚠️ {before - len(combined)} baris di-drop karena date invalid")

    # Simpan ke DB
    save(combined)
    save(combined)
    print(f"\n✅ Berhasil menyimpan {len(combined)} baris ke uploaded_prices")

if failed:
    print(f"\n⚠️ {len(failed)} file gagal:")
    for f in failed:
        print(f"   - {f['file']}: {f['error']}")
