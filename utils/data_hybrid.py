"""Data layer: gabungan yfinance (online) + stock_data.db (EOD lokal) + Excel.

Dipakai oleh: pages/100_All_In_One_Analyzer.py
"""
import os
import glob
import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd
import numpy as np
import streamlit as st

# ---- Paths (dari env atau default) ----
BASE_DIR = Path("/home/server/idx-super-app")
DB_PATH = os.environ.get("IDX_DB_PATH", str(BASE_DIR / "stock_data.db"))
EXCEL_DIR = os.environ.get("IDX_EXCEL_DIR", str(BASE_DIR / "data" / "excel_eod"))
EXCEL_GLOB = "Ringkasan Saham-*.xlsx"


def _normalize_ticker(tk: str) -> str:
    """'BBCA.JK' -> 'BBCA', 'bbca' -> 'BBCA'."""
    if not tk:
        return tk
    return tk.replace(".JK", "").replace(".jk", "").strip().upper()


# =========================================================================
# A. FETCH PRICES — yfinance + DB merged
# =========================================================================

@st.cache_data(ttl=120, show_spinner=False)
def fetch_prices_hybrid(tk: str, use_yfinance: bool = True, use_db: bool = True) -> pd.DataFrame:
    """Gabungkan:
      - yfinance  → harga intraday terbaru (delay 15-20 menit)
      - stock_data.db → history EOD lengkap (237 hari, foreign flow, bid/offer)

    Prioritas bar tanggal sama: yfinance menang.
    """
    parts = []

    # ---- 1. yfinance ----
    if use_yfinance:
        try:
            import yfinance as yf
            try:
                from curl_cffi import requests as curl_requests
                s = curl_requests.Session(impersonate="chrome110")
                df_yf = yf.Ticker(tk, session=s).history(period="1y", auto_adjust=False)
            except Exception:
                df_yf = yf.download(tk, period="1y", progress=False, auto_adjust=False)

            if df_yf is not None and not df_yf.empty:
                if isinstance(df_yf.columns, pd.MultiIndex):
                    df_yf.columns = df_yf.columns.get_level_values(0)
                df_yf = df_yf.dropna(subset=["Close"])
                # TZ FIX: yfinance returns tz-aware (Asia/Jakarta), DB returns naive.
                df_yf.index = pd.to_datetime(df_yf.index)
                if df_yf.index.tz is not None:
                    df_yf.index = df_yf.index.tz_localize(None)
                df_yf.index = df_yf.index.normalize()
                df_yf.index.name = "Date"
                parts.append(("yfinance", df_yf[["Open", "High", "Low", "Close", "Volume"]]))
        except Exception:
            pass

    # ---- 2. DB lokal ----
    if use_db:
        try:
            conn = sqlite3.connect(DB_PATH)
            ticker_db = _normalize_ticker(tk)
            df_db = pd.read_sql(
                """SELECT date, open, high, low, close, volume,
                          foreign_buy, foreign_sell, bid, offer,
                          bid_volume, offer_volume, frequency,
                          non_regular_volume, value
                   FROM uploaded_prices
                   WHERE ticker = ?
                   ORDER BY date""",
                conn, params=(ticker_db,)
            )
            conn.close()

            if not df_db.empty:
                # TZ FIX: defensive — strip timezone kalau ada
                df_db["date"] = pd.to_datetime(df_db["date"])
                if hasattr(df_db["date"].dt, "tz") and df_db["date"].dt.tz is not None:
                    df_db["date"] = df_db["date"].dt.tz_localize(None)
                df_db["date"] = df_db["date"].dt.normalize()
                df_db = df_db.set_index("date")
                df_db.index.name = "Date"
                df_db.columns = [c.capitalize() for c in df_db.columns]
                # kolom tambahan yang tidak ada di yfinance — tetap simpan
                extra_cols = [c for c in df_db.columns if c not in ("Open", "High", "Low", "Close", "Volume")]
                parts.append(("db", df_db[["Open", "High", "Low", "Close", "Volume"] + extra_cols]))
        except Exception:
            pass

    if not parts:
        return pd.DataFrame()

    # TZ FIX: strip timezone semua part sebelum merge
    _parts_clean = []
    for _src, _d in parts:
        if _d.index.tz is not None:
            _d.index = _d.index.tz_localize(None)
        _parts_clean.append((_src, _d))
    parts = _parts_clean

    # ---- 3. Merge: DB dulu, yfinance menimpa bar yang sama ----
    merged = None
    for source, df_part in parts:
        if merged is None:
            merged = df_part.copy()
        else:
            # gabung; keep='last' → yfinance (last in list) menang
            merged = pd.concat([merged, df_part])
            merged = merged[~merged.index.duplicated(keep="last")].sort_index()

    return merged


# =========================================================================
# B. BANDAR — snapshot terbaru dari DB
# =========================================================================

@st.cache_data(ttl=300, show_spinner=False)
def fetch_db_latest_bandar(tk: str) -> dict:
    """Data bandar terbaru (foreign flow, bid/offer, frequency) dari DB."""
    try:
        conn = sqlite3.connect(DB_PATH)
        ticker_db = _normalize_ticker(tk)
        df = pd.read_sql(
            """SELECT * FROM uploaded_prices
               WHERE ticker = ?
               ORDER BY date DESC LIMIT 1""",
            conn, params=(ticker_db,)
        )
        conn.close()
        if df.empty:
            return {}
        row = df.iloc[0].to_dict()
        # konversi numpy → native
        return {k: (v.item() if hasattr(v, "item") else v) for k, v in row.items()}
    except Exception:
        return {}


@st.cache_data(ttl=300, show_spinner=False)
def latest_db_date() -> str | None:
    """Tanggal EOD terbaru di DB."""
    try:
        conn = sqlite3.connect(DB_PATH)
        r = conn.execute("SELECT MAX(date) FROM uploaded_prices").fetchone()
        conn.close()
        return r[0] if r else None
    except Exception:
        return None


@st.cache_data(ttl=300, show_spinner=False)
def latest_db_stats() -> dict:
    """Statistik cepat DB: jumlah baris, ticker, hari, tanggal terbaru."""
    try:
        conn = sqlite3.connect(DB_PATH)
        row = conn.execute(
            """SELECT COUNT(*), COUNT(DISTINCT ticker),
                      COUNT(DISTINCT date), MIN(date), MAX(date)
               FROM uploaded_prices"""
        ).fetchone()
        conn.close()
        return {
            "rows": row[0], "tickers": row[1], "days": row[2],
            "min_date": row[3], "max_date": row[4],
        }
    except Exception:
        return {}


# =========================================================================
# C. EXCEL — load + auto-import
# =========================================================================

def load_excel_eod(path: str) -> pd.DataFrame:
    """Baca satu file Ringkasan Saham-YYYYMMDD.xlsx, normalisasi kolom."""
    df = pd.read_excel(path)
    # Normalisasi nama kolom: lowercase, buang spasi
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]

    # Kolom standar IDX (bisa beda antar bulan)
    rename_map = {
        "kode_saham": "ticker", "code": "ticker", "stock_code": "ticker",
        "nama_perusahaan": "company_name", "company_name": "company_name",
        "remarks": "remarks",
        "prev": "prev_close", "previous": "prev_close", "prev_close": "prev_close",
        "open": "open", "first_trade": "first_trade",
        "high": "high", "low": "low", "close": "close", "change": "change",
        "volume": "volume", "value": "value", "frequency": "frequency",
        "index_individual": "index_individual",
        "offer": "offer", "offer_volume": "offer_volume",
        "bid": "bid", "bid_volume": "bid_volume",
        "listed_shares": "listed_shares", "tradable_shares": "tradable_shares",
        "weight_for_index": "weight_for_index",
        "foreign_sell": "foreign_sell", "foreign_buy": "foreign_buy",
        "non_regular_volume": "non_regular_volume",
        "non_regular_value": "non_regular_value",
        "non_regular_frequency": "non_regular_frequency",
    }
    df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})

    # Tanggal dari nama file: Ringkasan Saham-YYYYMMDD.xlsx
    fname = Path(path).name
    try:
        date_str = fname.split("-")[1].split(".")[0]  # '20261218'
        date_iso = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"
    except Exception:
        date_iso = None

    if date_iso and "date" not in df.columns:
        df["date"] = date_iso

    df["source_file"] = fname
    return df


def latest_excel_date(folder: str | None = None) -> str | None:
    """Tanggal paling baru dari file Excel di folder."""
    folder = folder or EXCEL_DIR
    files = sorted(glob.glob(os.path.join(folder, EXCEL_GLOB)))
    if not files:
        return None
    latest = files[-1]
    try:
        d = Path(latest).name.split("-")[1].split(".")[0]
        return f"{d[:4]}-{d[4:6]}-{d[6:8]}"
    except Exception:
        return None


def refresh_db_from_excel(folder: str | None = None) -> dict:
    """Scan folder Excel, import yang belum masuk DB.

    Return: {"imported": n, "skipped": m, "errors": [...]}
    """
    folder = folder or EXCEL_DIR
    result = {"imported": 0, "skipped": 0, "errors": []}

    files = sorted(glob.glob(os.path.join(folder, EXCEL_GLOB)))
    if not files:
        return result

    conn = sqlite3.connect(DB_PATH)

    for path in files:
        fname = Path(path).name
        try:
            # Skip kalau source_file sudah ada di DB
            exists = conn.execute(
                "SELECT COUNT(*) FROM uploaded_prices WHERE source_file = ?",
                (fname,)
            ).fetchone()[0]
            if exists > 0:
                result["skipped"] += 1
                continue

            df = load_excel_eod(path)
            if "ticker" not in df.columns:
                result["errors"].append(f"{fname}: kolom 'ticker' tidak ditemukan")
                continue
            if "date" not in df.columns:
                result["errors"].append(f"{fname}: kolom 'date' tidak ditemukan")
                continue

            # Normalisasi ticker (uppercase, tanpa .JK)
            df["ticker"] = df["ticker"].astype(str).str.upper().str.replace(".JK", "", regex=False).str.strip()
            df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")

            # Insert — abaikan duplikat via INSERT OR IGNORE (PK: date+ticker)
            cols = [c for c in df.columns if c in _DB_COLUMNS]
            placeholders = ",".join("?" * len(cols))
            sql = f"INSERT OR IGNORE INTO uploaded_prices ({','.join(cols)}) VALUES ({placeholders})"
            cur = conn.executemany(sql, df[cols].itertuples(index=False, name=None))
            conn.commit()

            n = cur.rowcount if cur.rowcount > 0 else 0
            result["imported"] += 1
        except Exception as e:
            result["errors"].append(f"{fname}: {str(e)[:120]}")

    conn.close()
    return result


# Kolom DB yang valid (untuk INSERT)
_DB_COLUMNS = {
    "date", "ticker", "company_name", "remarks", "prev_close",
    "open", "first_trade", "high", "low", "close", "change",
    "volume", "value", "frequency", "index_individual",
    "offer", "offer_volume", "bid", "bid_volume",
    "listed_shares", "tradable_shares", "weight_for_index",
    "foreign_sell", "foreign_buy",
    "non_regular_volume", "non_regular_value", "non_regular_frequency",
    "source_file",
}
