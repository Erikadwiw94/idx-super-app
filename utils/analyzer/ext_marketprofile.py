"""Volume Profile / Market Profile via market_profile library (import name: market_profile)."""
import pandas as pd
import streamlit as st
from market_profile import MarketProfile


@st.cache_data(ttl=600, show_spinner=False)
def compute_marketprofile(tk):
    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 20:
        return {"_error": f"Data kurang: {tk}"}

    df_mp = df.copy()
    df_mp.index = pd.to_datetime(df_mp.index)

    try:
        mp = MarketProfile(df_mp)
        mp_slice = mp[df_mp.index[-1]]
    except Exception as e:
        return {"_error": f"market_profile error: {str(e)[:100]}"}

    results = {
        "MP.POC": getattr(mp_slice, "poc_price", None),
        "MP.VAH": getattr(mp_slice, "value_area_high", None),
        "MP.VAL": getattr(mp_slice, "value_area_low", None),
        "MP.Total_Volume": getattr(mp_slice, "total_volume", None),
    }
    results = {k: v for k, v in results.items() if v is not None}
    results["_count"] = len(results)
    results["_source"] = f"market_profile — {tk}"
    return results
