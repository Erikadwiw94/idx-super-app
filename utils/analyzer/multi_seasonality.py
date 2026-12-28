"""Multi-Ticker Seasonality Scanner — cari saham yang bulannya lagi bagus.

Scan seluruh DB (atau subset) untuk ticker dengan current-month seasonality positif.
Output: tabel ranked by avg return bulan ini.

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import sqlite3
import numpy as np
import pandas as pd
import streamlit as st


DB_PATH = "/home/server/idx-super-app/stock_data.db"


def _get_conn():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA busy_timeout=5000;")
    return conn


@st.cache_data(ttl=3600, show_spinner=False)
def get_available_tickers(min_rows=200):
    """Ambil semua ticker dari DB yang punya cukup data historis.

    min_rows: minimal jumlah baris untuk seasonality meaningful (200 ≈ 10 bulan)
    """
    try:
        with _get_conn() as conn:
            rows = conn.execute(
                "SELECT ticker, COUNT(*) as n FROM uploaded_prices "
                "GROUP BY ticker HAVING n >= ? ORDER BY n DESC",
                (min_rows,)
            ).fetchall()
        return [r[0] for r in rows]
    except Exception:
        return []


@st.cache_data(ttl=3600, show_spinner=False)
def compute_multi_seasonality(tickers, top_n=20, min_avg_return=0.0):
    """Scan semua ticker untuk current-month seasonality.

    Args:
        tickers: list ticker codes (dari get_available_tickers)
        top_n: jumlah top hasil
        min_avg_return: filter minimal avg return bulan ini (%)

    Returns:
        dict {_rows: [...], _summary: {...}, _count}
    """
    from utils.analyzer.seasonality import compute_seasonality

    if not tickers:
        return {"_error": "Tidak ada ticker"}

    results = []
    skipped = 0

    for i, tk in enumerate(tickers):
        try:
            r = compute_seasonality(tk + ".JK")
            if r.get("_error"):
                skipped += 1
                continue

            current_ret = r.get("SEASON.Current_Month_Return")
            current_wr = r.get("SEASON.Current_Month_WinRate")
            current_month = r.get("SEASON.Current_Month")
            best_month = r.get("SEASON.Best_Month")
            best_ret = r.get("SEASON.Best_Month_Return")

            if current_ret is None:
                skipped += 1
                continue

            # Filter: harus positive min_avg_return
            if current_ret < min_avg_return:
                continue

            results.append({
                "ticker": tk,
                "current_month": current_month,
                "current_ret": round(float(current_ret), 2),
                "current_wr": round(float(current_wr), 1) if current_wr else 0,
                "best_month": best_month,
                "best_ret": round(float(best_ret), 2) if best_ret else 0,
                "years_of_data": r.get("SEASON.Years_of_Data", 0),
            })
        except Exception:
            skipped += 1

    # Sort by current_ret DESC, then by win rate
    results.sort(key=lambda x: (-x["current_ret"], -x["current_wr"]))
    top = results[:top_n]

    summary = {
        "total_scanned": len(tickers),
        "valid": len(results),
        "skipped": skipped,
        "passed_filter": len(results),
        "showing": len(top),
    }

    return {
        "_rows": top,
        "_summary": summary,
        "_count": len(top),
    }


@st.cache_data(ttl=3600, show_spinner=False)
def current_month_info():
    """Ambil info bulan sekarang (untuk display)."""
    now = pd.Timestamp.now()
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                   "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    return {
        "month_name": month_names[now.month - 1],
        "year": now.year,
    }
