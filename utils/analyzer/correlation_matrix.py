"""Correlation Matrix — pairwise correlation antar saham.

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import numpy as np
import pandas as pd
import streamlit as st


@st.cache_data(ttl=3600, show_spinner=False)
def compute_correlation_matrix(tickers, period="1y"):
    """Hitung correlation matrix antar saham.

    Args:
        tickers: list ticker codes (misal ["BBCA", "BBRI", "BMRI"])
        period: period returns calculation ("3m", "6m", "1y")

    Returns:
        dict dengan _matrix (DataFrame-ready list of dict), _period, _count
    """
    from utils.analyzer.ext_pineta import fetch_prices_simple

    if not tickers or len(tickers) < 2:
        return {"_error": "Minimal 2 ticker"}

    # Fetch prices untuk semua ticker
    returns_dict = {}
    for tk in tickers:
        try:
            tk_jk = tk if tk.endswith(".JK") else f"{tk}.JK"
            df = fetch_prices_simple(tk_jk)
            if df is None or df.empty:
                continue
            # Ensure timezone-naive
            if hasattr(df.index, "tz") and df.index.tz is not None:
                df.index = df.index.tz_localize(None)
            ret = df["Close"].astype(float).pct_change().dropna()
            returns_dict[tk.upper()] = ret
        except Exception:
            continue

    if len(returns_dict) < 2:
        return {"_error": f"Data cukup untuk minimal 2 saham (hanya dapat {len(returns_dict)})"}

    # Align to common dates
    ret_df = pd.DataFrame(returns_dict).dropna()
    if ret_df.empty:
        return {"_error": "Data return kosong setelah align"}

    # Trim to period
    period_days = {"3m": 63, "6m": 126, "1y": 252}
    n_days = period_days.get(period, 252)
    if len(ret_df) > n_days:
        ret_df = ret_df.tail(n_days)

    # Correlation matrix
    corr = ret_df.corr()

    # Convert to list of dicts for DataFrame
    matrix_rows = []
    for tk in corr.index:
        row = {"Ticker": tk}
        for tk2 in corr.columns:
            val = corr.loc[tk, tk2]
            row[tk2] = round(float(val), 3)
        matrix_rows.append(row)

    # Summary stats
    upper_tri = []
    for i, tk1 in enumerate(corr.index):
        for j, tk2 in enumerate(corr.columns):
            if i < j:
                upper_tri.append(corr.loc[tk1, tk2])

    avg_corr = float(np.mean(upper_tri)) if upper_tri else 0.0
    max_corr = float(max(upper_tri)) if upper_tri else 0.0
    min_corr = float(min(upper_tri)) if upper_tri else 0.0

    # Find highest/lowest pair
    highest_pair = None
    lowest_pair = None
    if upper_tri:
        for i, tk1 in enumerate(corr.index):
            for j, tk2 in enumerate(corr.columns):
                if i < j:
                    val = corr.loc[tk1, tk2]
                    if highest_pair is None or val > highest_pair[2]:
                        highest_pair = (tk1, tk2, float(val))
                    if lowest_pair is None or val < lowest_pair[2]:
                        lowest_pair = (tk1, tk2, float(val))

    return {
        "_matrix": matrix_rows,
        "_period": period,
        "_n_obs": len(ret_df),
        "_avg_corr": round(avg_corr, 3),
        "_max_corr_pair": highest_pair,
        "_min_corr_pair": lowest_pair,
        "CORR.Avg": round(avg_corr, 3),
        "CORR.N_Stocks": len(corr.index),
        "CORR.N_Days": len(ret_df),
        "CORR.Diversification_Score": round(100 - avg_corr * 100, 1),
        "_count": 3 + len(corr.index) ** 2,
        "_source": f"correlation — {len(tickers)} tickers · {period}",
    }
