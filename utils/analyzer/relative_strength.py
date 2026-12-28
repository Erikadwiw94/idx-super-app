"""Relative Strength vs IHSG — apakah saham outperform pasar?

Formula: RS = stock_return - ihsg_return (dalam periode sama)

RS > 0 → outperform IHSG
RS < 0 → underperform IHSG

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf


@st.cache_data(ttl=3600, show_spinner=False)
def _fetch_ihsg():
    """Ambil data IHSG (cache 1 jam)."""
    try:
        df = yf.Ticker("^JKSE").history(period="2y", auto_adjust=False)
        if df is not None and not df.empty:
            df.index = pd.to_datetime(df.index).tz_localize(None) if df.index.tz else pd.to_datetime(df.index)
            return df[["Close"]].rename(columns={"Close": "IHSG"})
    except Exception:
        pass
    return pd.DataFrame()


@st.cache_data(ttl=600, show_spinner=False)
def compute_relative_strength(tk):
    """Hitung RS vs IHSG untuk multiple period (1w, 1m, 3m, 6m, 1y)."""
    from utils.analyzer.ext_pineta import fetch_prices_simple
    df_stock = fetch_prices_simple(tk)
    df_ihsg = _fetch_ihsg()

    if df_stock is None or df_stock.empty or len(df_stock) < 30:
        return {"_error": f"Data saham kurang: {tk}"}
    if df_ihsg is None or df_ihsg.empty:
        return {"_error": "IHSG tidak bisa diambil"}

    # Normalize index timezone
    stock = df_stock.copy()
    if hasattr(stock.index, "tz") and stock.index.tz is not None:
        stock.index = stock.index.tz_localize(None)

    # Align dates
    common = stock.index.intersection(df_ihsg.index)
    if len(common) < 20:
        return {"_error": f"Data historis overlap kurang: {len(common)} hari"}

    stock_close = stock.loc[common, "Close"].astype(float)
    ihsg_close = df_ihsg.loc[common, "IHSG"].astype(float)

    results = {}
    periods = {
        "1W": 5,
        "1M": 21,
        "3M": 63,
        "6M": 126,
        "1Y": 252,
    }

    for label, days in periods.items():
        if len(common) < days + 1:
            continue
        try:
            s_ret = (stock_close.iloc[-1] / stock_close.iloc[-days - 1] - 1) * 100
            i_ret = (ihsg_close.iloc[-1] / ihsg_close.iloc[-days - 1] - 1) * 100
            rs = s_ret - i_ret

            results[f"RS.{label}.Stock_%"] = round(float(s_ret), 2)
            results[f"RS.{label}.IHSG_%"] = round(float(i_ret), 2)
            results[f"RS.{label}.RS_%"] = round(float(rs), 2)
            results[f"RS.{label}.Status"] = "OUTPERFORM" if rs > 0 else "UNDERPERFORM"
        except Exception:
            continue

    # Composite: average RS across periods
    rs_values = [v for k, v in results.items() if k.endswith(".RS_%")]
    if rs_values:
        results["RS.Composite_RS_%"] = round(float(np.mean(rs_values)), 2)
        results["RS.Composite_Status"] = "OUTPERFORM" if np.mean(rs_values) > 0 else "UNDERPERFORM"

    # Beta & Alpha (simple)
    try:
        stock_ret = stock_close.pct_change().dropna()
        ihsg_ret = ihsg_close.pct_change().dropna()
        # Beta = cov(stock, ihsg) / var(ihsg)
        beta = float(np.cov(stock_ret, ihsg_ret)[0, 1] / np.var(ihsg_ret))
        # Alpha = stock_mean - beta * ihsg_mean (annualized)
        alpha = float((stock_ret.mean() - beta * ihsg_ret.mean()) * 252 * 100)
        results["RS.Beta"] = round(beta, 3)
        results["RS.Alpha_Annual_%"] = round(alpha, 2)
        results["RS.Correlation"] = round(float(np.corrcoef(stock_ret, ihsg_ret)[0, 1]), 3)
    except Exception:
        pass

    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"RS vs IHSG — {tk}"
    return results
