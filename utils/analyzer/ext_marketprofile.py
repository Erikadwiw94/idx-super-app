"""Volume Profile / Market Profile via marketprofile library.

Menghitung:
  - POC (Point of Control) — harga dengan volume terbanyak
  - Value Area (VAH / VAL) — 70% volume area
  - HVN / LVN — High/Low Volume Nodes
"""
import pandas as pd
import streamlit as st
from marketprofile import MarketProfile


@st.cache_data(ttl=600, show_spinner=False)
def compute_marketprofile(tk):
    """Hitung Volume Profile untuk data terbaru."""
    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 20:
        return {"_error": f"Data kurang: {tk}"}

    # marketprofile butuh DataFrame dengan index datetime & kolom OHLCV
    df_mp = df.copy()
    df_mp.index = pd.to_datetime(df_mp.index)

    try:
        mp = MarketProfile(df_mp)
        mp_slice = mp[df_mp.index[-1]]  # slice hari terakhir
    except Exception as e:
        return {"_error": f"marketprofile error: {str(e)[:100]}"}

    results = {
        "MP.POC": getattr(mp_slice, "poc_price", None),
        "MP.VAH": getattr(mp_slice, "value_area_high", None),
        "MP.VAL": getattr(mp_slice, "value_area_low", None),
        "MP.Total_Volume": getattr(mp_slice, "total_volume", None),
    }

    # HVN / LVN — marketprofile tidak expose langsung, estimasi dari distribusi volume
    try:
        volumes = mp_slice.volume_profile  # dict price -> volume
        if volumes:
            max_vol = max(volumes.values())
            threshold_high = max_vol * 0.8
            threshold_low = max_vol * 0.2
            hvn = [p for p, v in volumes.items() if v >= threshold_high]
            lvn = [p for p, v in volumes.items() if v <= threshold_low]
            results["MP.HVN_Count"] = len(hvn)
            results["MP.LVN_Count"] = len(lvn)
            if hvn:
                results["MP.HVN_Avg_Price"] = sum(hvn) / len(hvn)
            if lvn:
                results["MP.LVN_Avg_Price"] = sum(lvn) / len(lvn)
    except Exception:
        pass

    results = {k: v for k, v in results.items() if v is not None}
    results["_count"] = len(results)
    results["_source"] = f"marketprofile — {tk}"
    return results
