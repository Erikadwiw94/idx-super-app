"""Seasonality & cycle analysis — pola musiman bulanan/tahunan IDX.

Menggunakan data historis dari DB (minimal 3 tahun untuk statistik meaningful).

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
def compute_seasonality(tk):
    """Analisis pola musiman per bulan & hari.

    Returns:
        dict dengan:
        - _monthly: DataFrame per bulan (1-12): avg_return, win_rate, max_return, min_return, n_years
        - _yearly: DataFrame per tahun: total_return
        - _dow: DataFrame day-of-week (0=Mon..4=Fri): avg_return, win_rate
        - _best_month, _worst_month, _current_month_avg
    """
    tk_db = tk.replace(".JK", "").upper()

    # Ambil seluruh data historis (bukan hanya 1 tahun)
    try:
        with _get_conn() as conn:
            df = pd.read_sql(
                "SELECT date, close, volume FROM uploaded_prices WHERE ticker = ? ORDER BY date",
                conn, params=(tk_db,)
            )
    except Exception as e:
        return {"_error": f"DB: {str(e)[:100]}"}

    if df.empty or len(df) < 60:
        return {"_error": f"Data {tk_db} kurang (hanya {len(df)} baris)"}

    df["date"] = pd.to_datetime(df["date"])
    df = df.set_index("date").sort_index()

    # ---- 1. Monthly analysis ----
    # Resample monthly return
    monthly_close = df["close"].resample("M").last().dropna()
    monthly_ret = monthly_close.pct_change().dropna() * 100  # %

    if len(monthly_ret) < 12:
        return {"_error": f"Butuh minimal 12 bulan data, hanya ada {len(monthly_ret)}"}

    monthly_df = pd.DataFrame({
        "year": monthly_ret.index.year,
        "month": monthly_ret.index.month,
        "return": monthly_ret.values,
    })

    # Aggregate per month (1-12)
    month_stats = monthly_df.groupby("month")["return"].agg(
        avg_return="mean",
        median_return="median",
        win_rate=lambda x: (x > 0).mean() * 100,
        max_return="max",
        min_return="min",
        n_years="count",
    ).reset_index()

    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                   "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    month_stats["month_name"] = month_stats["month"].map(
        lambda m: month_names[m - 1] if 1 <= m <= 12 else "?"
    )
    month_stats = month_stats.sort_values("avg_return", ascending=False)

    # ---- 2. Yearly summary ----
    yearly_close = df["close"].resample("Y").last().dropna()
    yearly_ret = yearly_close.pct_change().dropna() * 100
    yearly_df = pd.DataFrame({
        "year": yearly_ret.index.year,
        "return_%": yearly_ret.values.round(2),
    })

    # ---- 3. Day-of-week (Mon=0..Fri=4) ----
    daily_ret = df["close"].pct_change().dropna() * 100
    daily_df = pd.DataFrame({
        "dow": daily_ret.index.dayofweek,
        "return": daily_ret.values,
    })
    daily_df = daily_df[daily_df["dow"] <= 4]  # Mon-Fri only
    dow_stats = daily_df.groupby("dow")["return"].agg(
        avg_return="mean",
        win_rate=lambda x: (x > 0).mean() * 100,
        max_return="max",
        min_return="min",
        n_days="count",
    ).reset_index()
    dow_names = ["Mon", "Tue", "Wed", "Thu", "Fri"]
    dow_stats["dow_name"] = dow_stats["dow"].map(
        lambda d: dow_names[d] if 0 <= d <= 4 else "?"
    )

    # ---- 4. Key metrics ----
    best_month_row = month_stats.iloc[0]
    worst_month_row = month_stats.iloc[-1]
    current_month = pd.Timestamp.now().month
    current_month_stats = month_stats[month_stats["month"] == current_month]

    results = {
        "SEASON.Best_Month": best_month_row["month_name"],
        "SEASON.Best_Month_Return": round(float(best_month_row["avg_return"]), 2),
        "SEASON.Best_Month_WinRate": round(float(best_month_row["win_rate"]), 1),
        "SEASON.Worst_Month": worst_month_row["month_name"],
        "SEASON.Worst_Month_Return": round(float(worst_month_row["avg_return"]), 2),
        "SEASON.Worst_Month_WinRate": round(float(worst_month_row["win_rate"]), 1),
        "SEASON.Years_of_Data": int(len(yearly_df)),
        "SEASON.Total_Months": int(len(monthly_df)),
    }
    if not current_month_stats.empty:
        results["SEASON.Current_Month"] = current_month_stats.iloc[0]["month_name"]
        results["SEASON.Current_Month_Return"] = round(
            float(current_month_stats.iloc[0]["avg_return"]), 2
        )
        results["SEASON.Current_Month_WinRate"] = round(
            float(current_month_stats.iloc[0]["win_rate"]), 1
        )

    # Strip non-serializable for _count
    results["_monthly"] = month_stats.sort_values("month").to_dict("records")
    results["_yearly"] = yearly_df.to_dict("records")
    results["_dow"] = dow_stats.to_dict("records")
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"seasonality — {tk}"
    return results
