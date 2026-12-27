"""Volume Profile + TPO via marketprofile (py-market-profile)."""
import pandas as pd
import streamlit as st
from market_profile import MarketProfile


@st.cache_data(ttl=600, show_spinner=False)
def compute_marketprofile_tpo(tk):
    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 20:
        return {"_error": f"Data kurang: {tk}"}

    d = df.copy()
    d.index = pd.to_datetime(d.index)

    results = {}

    # Volume Profile
    try:
        mp = MarketProfile(d, mode="vol")
        mp_slice = mp[d.index.min():d.index.max()]
        results["MPVP.POC"] = float(mp_slice.poc_price)
        va = mp_slice.value_area
        if va and len(va) == 2:
            results["MPVP.VAL"] = float(va[0])
            results["MPVP.VAH"] = float(va[1])
    except Exception as e:
        results["_error"] = f"marketprofile vol: {str(e)[:100]}"
        return results

    # TPO (Market Profile)
    try:
        mp_tpo = MarketProfile(d, mode="tpo")
        mp_slice_tpo = mp_tpo[d.index.min():d.index.max()]
        results["MPVP.TPO_POC"] = float(mp_slice_tpo.poc_price)
        va_tpo = mp_slice_tpo.value_area
        if va_tpo and len(va_tpo) == 2:
            results["MPVP.TPO_VAL"] = float(va_tpo[0])
            results["MPVP.TPO_VAH"] = float(va_tpo[1])
    except Exception:
        pass

    results = {k: v for k, v in results.items() if v is not None}
    results["_count"] = len(results)
    results["_source"] = f"marketprofile (TPO) — {tk}"
    return results
