"""py-candlekit — deteksi pola candlestick berdasarkan buku Steve Nison, zero dependency."""
import numpy as np
import pandas as pd
import streamlit as st
from py_candlekit import CandlePatterns

@st.cache_data(ttl=600, show_spinner=False)
def compute_candlekit(tk):
    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    try:
        patterns = CandlePatterns(df)
        results = {}
        # Coba beberapa method yang umum
        for method in ["engulfing", "hammer", "doji", "morning_star", "evening_star",
                       "piercing", "dark_cloud_cover", "hanging_man", "shooting_star",
                       "three_white_soldiers", "three_black_crows"]:
            fn = getattr(patterns, method, None)
            if fn is None:
                continue
            try:
                res = fn()
                if res is not None and len(res) > 0:
                    results[f"CANDLE.{method}"] = bool(res.iloc[-1]) if hasattr(res, "iloc") else bool(res[-1])
            except Exception:
                continue
        results["_count"] = len([k for k in results if not k.startswith("_")])
        results["_source"] = f"py-candlekit — {tk}"
        return results
    except Exception as e:
        return {"_error": f"candlekit error: {str(e)[:100]}"}
