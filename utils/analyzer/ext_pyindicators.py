"""pyindicators — unique indicators: NWE, Order Blocks, ZLEMA Envelope."""
import pandas as pd
import numpy as np
import streamlit as st

@st.cache_data(ttl=600, show_spinner=False)
def compute_pyindicators(tk):
    try:
        import pyindicators
    except ImportError:
        return {"_error": "pip install pyindicators"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    results = {}
    errors = []

    # Daftar indikator unik pyindicators
    unique_funcs = [
        ("PYIND.rsi", lambda d: pyindicators.rsi(d)),
        ("PYIND.stochastic", lambda d: pyindicators.stochastic(d)),
        ("PYIND.bollinger_bands", lambda d: pyindicators.bollinger_bands(d)),
        ("PYIND.atr", lambda d: pyindicators.atr(d)),
        ("PYIND.keltner_channels", lambda d: pyindicators.keltner_channels(d)),
        ("PYIND.donchian_channels", lambda d: pyindicators.donchian_channels(d)),
        ("PYIND.nadaraya_watson_envelope", lambda d: pyindicators.nadaraya_watson_envelope(d)),
        ("PYIND.zero_lag_ema_envelope", lambda d: pyindicators.zero_lag_ema_envelope(d)),
        ("PYIND.order_blocks", lambda d: pyindicators.order_blocks(d)),
        ("PYIND.supertrend", lambda d: pyindicators.supertrend(d)),
        ("PYIND.ichimoku", lambda d: pyindicators.ichimoku(d)),
    ]

    for name, fn in unique_funcs:
        try:
            res = fn(df)
            if isinstance(res, pd.DataFrame):
                for col in res.columns:
                    v = res[col].iloc[-1]
                    results[f"{name}.{col}"] = None if pd.isna(v) else float(v)
            elif isinstance(res, pd.Series):
                v = res.iloc[-1]
                results[name] = None if pd.isna(v) else float(v)
            elif isinstance(res, (int, float)):
                results[name] = float(res)
        except Exception as e:
            errors.append(f"{name}: {str(e)[:50]}")

    if errors:
        results["_errors"] = errors[:15]
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"pyindicators — {tk}"
    return results
