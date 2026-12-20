"""talipp — incremental/streaming TA library."""
import pandas as pd
import numpy as np
import streamlit as st


@st.cache_data(ttl=600, show_spinner=False)
def compute_talipp(tk):
    """Hitung indikator via talipp (streaming-style, update per bar)."""
    try:
        from talipp.indicators import (
            SMA, EMA, WMA, HMA, RSI, MACD, ATR, ADX,
            BollingerBands, OBV, ROC, DPO, Aroon, CMO,
        )
    except ImportError:
        return {"_error": "pip install talipp"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    close = df["Close"].astype(float).tolist()
    high = df["High"].astype(float).tolist()
    low = df["Low"].astype(float).tolist()
    volume = df["Volume"].astype(float).tolist()

    results = {}
    errors = []

    def _last(ind):
        try:
            return float(ind[-1]) if len(ind) > 0 else None
        except Exception:
            return None

    # Simple: input close
    for label, cls, period in [
        ("SMA_20", SMA, 20), ("SMA_50", SMA, 50),
        ("EMA_20", EMA, 20), ("EMA_50", EMA, 50),
        ("WMA_20", WMA, 20), ("HMA_20", HMA, 20),
        ("RSI_14", RSI, 14), ("ROC_12", ROC, 12),
        ("DPO_20", DPO, 20), ("CMO_14", CMO, 14),
    ]:
        try:
            ind = cls(period)
            for p in close:
                ind.add_input(p)
            results[f"TALIPP.{label}"] = _last(ind)
        except Exception as e:
            errors.append(f"{label}: {str(e)[:50]}")

    # HLC: ATR, ADX, Aroon
    for label, cls, period in [
        ("ATR_14", ATR, 14), ("ADX_14", ADX, 14), ("Aroon_14", Aroon, 14),
    ]:
        try:
            ind = cls(period)
            for i in range(len(close)):
                ind.add_input((high[i], low[i], close[i]))
            results[f"TALIPP.{label}"] = _last(ind)
        except Exception as e:
            errors.append(f"{label}: {str(e)[:50]}")

    # MACD
    try:
        ind = MACD(12, 26, 9)
        for p in close:
            ind.add_input(p)
        for attr, key in [("macd", "MACD"), ("signal", "MACD_Signal"), ("histogram", "MACD_Hist")]:
            if hasattr(ind, attr):
                val = _last(getattr(ind, attr))
                if val is not None:
                    results[f"TALIPP.{key}"] = val
    except Exception as e:
        errors.append(f"MACD: {str(e)[:50]}")

    # Bollinger
    try:
        ind = BollingerBands(20, 2)
        for p in close:
            ind.add_input(p)
        for attr, key in [("central_band", "BB_Middle"),
                          ("upper_band", "BB_Upper"),
                          ("lower_band", "BB_Lower")]:
            if hasattr(ind, attr):
                val = _last(getattr(ind, attr))
                if val is not None:
                    results[f"TALIPP.{key}"] = val
    except Exception as e:
        errors.append(f"BB: {str(e)[:50]}")

    # OBV
    try:
        ind = OBV()
        for i in range(len(close)):
            ind.add_input((close[i], volume[i]))
        results["TALIPP.OBV"] = _last(ind)
    except Exception as e:
        errors.append(f"OBV: {str(e)[:50]}")

    if errors:
        results["_errors"] = errors[:15]
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"talipp — {tk}"
    return results
