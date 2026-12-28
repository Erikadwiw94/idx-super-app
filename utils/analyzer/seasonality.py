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

    # Ambil data historis — coba DB dulu, fallback ke yfinance kalau kurang
    df = None
    try:
        with _get_conn() as conn:
            df = pd.read_sql(
                "SELECT date, close, volume FROM uploaded_prices WHERE ticker = ? ORDER BY date",
                conn, params=(tk_db,)
            )
    except Exception as e:
        df = None

    # Kalau DB kurang dari 24 bulan, coba yfinance (biasanya 5+ tahun)
    need_yfinance = (df is None or df.empty or
                     (pd.to_datetime(df["date"]).min().year >= pd.Timestamp.now().year - 1))
    # SEASONALITY_YF_FALLBACK_V2 — curl_cffi + download, multiple attempts
    if need_yfinance:
        try:
            import yfinance as yf
            tk_jk = tk if tk.endswith(".JK") else f"{tk}.JK"
            yf_df = None

            # Attempt 1: curl_cffi + Ticker.history (works for 1y, try 5y)
            try:
                from curl_cffi import requests as curl_requests
                s = curl_requests.Session(impersonate="chrome110")
                yf_df = yf.Ticker(tk_jk, session=s).history(period="5y", auto_adjust=False)
            except Exception:
                yf_df = None

            # Attempt 2: curl_cffi + download (explicit start date)
            if yf_df is None or yf_df.empty:
                try:
                    from curl_cffi import requests as curl_requests
                    s = curl_requests.Session(impersonate="chrome110")
                    yf_df = yf.download(tk_jk, start="2022-01-01",
                                        progress=False, auto_adjust=False, session=s)
                except Exception:
                    yf_df = None

            # Attempt 3: plain Ticker.history period="max"
            if yf_df is None or yf_df.empty:
                try:
                    yf_df = yf.Ticker(tk_jk).history(period="max", auto_adjust=False)
                except Exception:
                    yf_df = None

            # Attempt 4: plain download period="max"
            if yf_df is None or yf_df.empty:
                try:
                    yf_df = yf.download(tk_jk, period="max", progress=False, auto_adjust=False)
                except Exception:
                    yf_df = None

            if yf_df is not None and not yf_df.empty:
                if isinstance(yf_df.columns, pd.MultiIndex):
                    yf_df.columns = yf_df.columns.get_level_values(0)
                yf_df = yf_df.reset_index()
                date_col = "Date" if "Date" in yf_df.columns else yf_df.columns[0]
                yf_df["date"] = pd.to_datetime(yf_df[date_col]).dt.strftime("%Y-%m-%d")
                yf_df["close"] = yf_df["Close"].astype(float)
                yf_df = yf_df[["date", "close"]].dropna()

                if df is not None and not df.empty:
                    df_yf = yf_df.copy()
                    df_db = df[["date", "close"]].copy()
                    df = pd.concat([df_db, df_yf]).drop_duplicates(subset=["date"], keep="last").sort_values("date")
                else:
                    df = yf_df
        except Exception:
            pass

    if df is None or df.empty or len(df) < 60:
        return {"_error": f"Data {tk_db} kurang (hanya {len(df) if df is not None else 0} baris)"}

    df["date"] = pd.to_datetime(df["date"])
    df = df.set_index("date").sort_index()

    # ---- 1. Monthly analysis ----
    # Resample monthly return
    monthly_close = df["close"].resample("ME").last().dropna()
    monthly_ret = monthly_close.pct_change().dropna() * 100  # %

    if len(monthly_ret) < 11:
        return {"_error": f"Butuh minimal 11 bulan data, hanya ada {len(monthly_ret)}"}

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
    yearly_close = df["close"].resample("YE").last().dropna()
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
