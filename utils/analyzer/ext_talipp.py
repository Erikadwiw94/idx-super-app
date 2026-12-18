"""talipp — incremental indicators (update per bar, cocok untuk real-time)."""
import pandas as pd
import numpy as np
import streamlit as st

@st.cache_data(ttl=600, show_spinner=False)
def compute_talipp(tk):
    try:
        from talipp.indicators import (
            SMA, EMA, WMA, HMA, KAMA, RSI, MACD, ATR, ADX,
            BollingerBands, Ichimoku, OBV, ROC, ParabolicSAR,
            ChaikinOscillator, DPO, KVO, VWAP, Aroon,
        )
    except ImportError:
        return {"_error": "pip install talipp"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    results = {}
    errors = []

    # Mapping: nama → (constructor, field yang diambil)
    indicator_map = [
        ("SMA_20", SMA, 20),
        ("EMA_20", EMA, 20),
        ("WMA_20", WMA, 20),
        ("HMA_20", HMA, 20),
        ("KAMA", KAMA, 10),
        ("RSI_14", RSI, 14),
        ("ROC_12", ROC, 12),
        ("ATR_14", ATR, 14),
        ("ADX_14", ADX, 14),
        ("OBV", OBV, None),
        ("DPO", DPO, 20),
        ("ParabolicSAR", ParabolicSAR, None),
    ]

    for name, cls, period in indicator_map:
        try:
            if period is not None:
                ind = cls(period)
            else:
                ind = cls()
            # Feed data
            for i in range(len(df)):
                if name in ("OBV",):
                    ind.add_input((df["Close"].iloc[i], df["Volume"].iloc[i]))
                else:
                    ind.add_input(df["Close"].iloc[i])
            val = ind[-1] if len(ind) > 0 else None
            results[f"TALIPP.{name}"] = None if val is None or pd.isna(val) else float(val)
        except Exception as e:
            errors.append(f"{name}: {str(e)[:50]}")

    if errors:
        results["_errors"] = errors[:15]
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"talipp — {tk}"
    return results
