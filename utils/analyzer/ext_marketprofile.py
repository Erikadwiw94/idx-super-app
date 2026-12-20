"""Volume Profile via market_profile — fix slicing API."""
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
    except Exception as e:
        return {"_error": f"MarketProfile init: {str(e)[:100]}"}

    # Coba beberapa cara get slice terakhir
    mp_slice = None
    last_errors = []
    for attempt_name, attempt in [
        ("int_last", lambda: mp[len(df_mp) - 1]),
        ("int_neg1", lambda: mp[-1]),
        ("date_obj", lambda: mp[df_mp.index[-1].date()]),
        ("timestamp", lambda: mp[df_mp.index[-1]]),
    ]:
        try:
            s = attempt()
            if s is not None:
                mp_slice = s
                break
        except Exception as e:
            last_errors.append(f"{attempt_name}: {str(e)[:40]}")

    if mp_slice is None:
        return {"_error": f"Semua slicing gagal: {last_errors}"}

    results = {
        "MP.POC": getattr(mp_slice, "poc_price", None),
        "MP.VAH": getattr(mp_slice, "value_area_high", None),
        "MP.VAL": getattr(mp_slice, "value_area_low", None),
        "MP.Total_Volume": getattr(mp_slice, "total_volume", None),
    }

    # Volume profile histogram
    try:
        vp = getattr(mp_slice, "volume_profile", None) or getattr(mp_slice, "profile", None)
        if vp:
            results["MP.Profile_Count"] = len(vp)
    except Exception:
        pass

    results = {k: v for k, v in results.items() if v is not None}
    results["_count"] = len(results)
    results["_source"] = f"market_profile — {tk}"
    return results
