"""market_profile — 必须用时间切片 mp[start:end]，不能 mp[df.index[-1]]"""
import pandas as pd
import streamlit as st
from market_profile import MarketProfile


@st.cache_data(ttl=600, show_spinner=False)
def compute_marketprofile(tk):
    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 20:
        return {"_error": f"Data kurang: {tk}"}

    d = df.copy()
    d.index = pd.to_datetime(d.index)

    try:
        mp = MarketProfile(d)
        start = d.index.max() - pd.Timedelta(days=14)
        mp_slice = mp[start:d.index.max()]  # 时间切片，不是 mp[单个timestamp]
    except Exception as e:
        return {"_error": f"MarketProfile: {str(e)[:120]}"}

    results = {"MP.POC": getattr(mp_slice, "poc_price", None)}
    try:
        va = mp_slice.value_area
        if va and len(va) == 2:
            results["MP.VAL"], results["MP.VAH"] = float(va[0]), float(va[1])
    except Exception:
        pass
    try:
        pr = mp_slice.profile_range
        if pr and len(pr) == 2:
            results["MP.Profile_Low"], results["MP.Profile_High"] = float(pr[0]), float(pr[1])
    except Exception:
        pass
    try:
        prof = mp_slice.profile
        if prof is not None and len(prof) > 0:
            results["MP.Profile_Points"] = len(prof)
            results["MP.Profile_Max_Vol"] = float(prof.max())
    except Exception:
        pass
    try:
        lvn = mp_slice.low_value_nodes
        if lvn is not None:
            results["MP.LVN_Count"] = len(lvn)
    except Exception:
        pass
    try:
        hvn = mp_slice.high_value_nodes
        if hvn is not None:
            results["MP.HVN_Count"] = len(hvn)
    except Exception:
        pass

    results = {k: v for k, v in results.items() if v is not None}
    results["_count"] = len(results)
    results["_source"] = f"market_profile — {tk}"
    return results
