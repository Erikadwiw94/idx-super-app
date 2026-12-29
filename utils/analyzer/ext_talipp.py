"""talipp — incremental/streaming TA library."""
import pandas as pd
import numpy as np
import streamlit as st


def _safe_import():
    """Dynamic import — skip indicator yang tidak ada di talipp 2.7.0."""
    try:
        import talipp.indicators as ti
    except ImportError:
        return None

    # Indicator yang confirmed ada di talipp 2.7.0
    available = {}
    for name in [
        "SMA", "EMA", "WMA", "HMA", "RSI", "MACD", "ATR", "ADX",
        "BollingerBands", "OBV", "ROC", "DPO", "Aroon", "CMO",
        "KAMA", "TRIX", "Stoch", "KST",
    ]:
        cls = getattr(ti, name, None)
        if cls is not None:
            available[name] = cls
    return available


@st.cache_data(ttl=600, show_spinner=False)
def compute_talipp(tk):
    """Hitung indikator via talipp (streaming-style)."""
    classes = _safe_import()
    if not classes:
        return {"_error": "talipp tidak bisa di-import"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    close = df["Close"].astype(float).tolist()
    high = df["High"].astype(float).tolist()
    low = df["Low"].astype(float).tolist()
    volume = df["Volume"].astype(float).tolist()

    results = {}
    skipped = 0

    def _last(ind):
        try:
            return float(ind[-1]) if len(ind) > 0 else None
        except Exception:
            return None

    # Simple (input close)
    simple_calls = [
        ("SMA_20", "SMA", 20), ("SMA_50", "SMA", 50),
        ("EMA_20", "EMA", 20), ("EMA_50", "EMA", 50),
        ("WMA_20", "WMA", 20), ("HMA_20", "HMA", 20),
        ("RSI_14", "RSI", 14), ("ROC_12", "ROC", 12),
        ("DPO_20", "DPO", 20), ("CMO_14", "CMO", 14),
        ("KAMA_10", "KAMA", 10), ("TRIX_15", "TRIX", 15),
    ]

    for label, cls_name, period in simple_calls:
        cls = classes.get(cls_name)
        if cls is None:
            skipped += 1
            continue
        try:
            ind = cls(period)
            for p in close:
                ind.add_input(p)
            v = _last(ind)
            if v is not None:
                results[f"TALIPP.{label}"] = v
            else:
                skipped += 1
        except Exception:
            skipped += 1

    # HLC indicators
    for label, cls_name, period in [
        ("ATR_14", "ATR", 14),
        ("ADX_14", "ADX", 14),
    ]:
        cls = classes.get(cls_name)
        if cls is None:
            skipped += 1
            continue
        try:
            ind = cls(period)
            for i in range(len(close)):
                ind.add_input((high[i], low[i], close[i]))
            v = _last(ind)
            if v is not None:
                results[f"TALIPP.{label}"] = v
            else:
                skipped += 1
        except Exception:
            skipped += 1

    # MACD
    if "MACD" in classes:
        try:
            ind = classes["MACD"](12, 26, 9)
            for p in close:
                ind.add_input(p)
            for attr, key in [("macd", "MACD"), ("signal", "MACD_Signal"), ("histogram", "MACD_Hist")]:
                if hasattr(ind, attr):
                    v = _last(getattr(ind, attr))
                    if v is not None:
                        results[f"TALIPP.{key}"] = v
        except Exception:
            skipped += 1
    else:
        skipped += 1

    # Bollinger
    if "BollingerBands" in classes:
        try:
            ind = classes["BollingerBands"](20, 2)
            for p in close:
                ind.add_input(p)
            for attr, key in [("central_band", "BB_Middle"),
                              ("upper_band", "BB_Upper"),
                              ("lower_band", "BB_Lower")]:
                if hasattr(ind, attr):
                    v = _last(getattr(ind, attr))
                    if v is not None:
                        results[f"TALIPP.{key}"] = v
        except Exception:
            skipped += 1
    else:
        skipped += 1

    # OBV
    if "OBV" in classes:
        try:
            ind = classes["OBV"]()
            for i in range(len(close)):
                ind.add_input((close[i], volume[i]))
            v = _last(ind)
            if v is not None:
                results["TALIPP.OBV"] = v
            else:
                skipped += 1
        except Exception:
            skipped += 1
    else:
        skipped += 1

    if skipped:
        results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"talipp — {tk}"
    return results
