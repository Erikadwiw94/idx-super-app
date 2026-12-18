"""quantjourney-ti — Numba-optimized technical indicators."""
import pandas as pd
import numpy as np
import streamlit as st

@st.cache_data(ttl=600, show_spinner=False)
def compute_quantjourney(tk):
    try:
        from quantjourney_ti import TechnicalIndicators
    except ImportError:
        return {"_error": "pip install quantjourney-ti"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    results = {}
    errors = []
    ti = TechnicalIndicators(warmup=False)

    # Coba panggil method yang tersedia di TechnicalIndicators
    methods_to_try = [
        "sma", "ema", "rsi", "macd", "atr", "adx",
        "bollinger_bands", "keltner_channels", "stochastic",
        "cci", "williams_r", "obv", "mfi", "roc",
    ]

    for m in methods_to_try:
        fn = getattr(ti, m, None)
        if fn is None:
            continue
        try:
            res = fn(df)
            if isinstance(res, pd.DataFrame):
                for col in res.columns:
                    v = res[col].iloc[-1]
                    results[f"QJ.{m}.{col}"] = None if pd.isna(v) else float(v)
            elif isinstance(res, pd.Series):
                v = res.iloc[-1]
                results[f"QJ.{m}"] = None if pd.isna(v) else float(v)
            elif isinstance(res, (int, float)):
                results[f"QJ.{m}"] = float(res)
            elif isinstance(res, tuple):
                for i, item in enumerate(res):
                    if hasattr(item, "iloc"):
                        v = item.iloc[-1]
                        results[f"QJ.{m}.{i}"] = None if pd.isna(v) else float(v)
        except Exception as e:
            errors.append(f"{m}: {str(e)[:50]}")

    if errors:
        results["_errors"] = errors[:15]
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"quantjourney-ti — {tk}"
    return results
