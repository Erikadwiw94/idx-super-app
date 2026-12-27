"""haze-library — 用 import haze_library as haze，函数是 py_* 前缀"""
import numpy as np
import streamlit as st
import haze_library as haze


def _last(arr):
    try:
        if arr is None:
            return None
        if isinstance(arr, (list, tuple)):
            arr = arr[-1] if arr else None
            if arr is None:
                return None
        v = arr[-1] if hasattr(arr, "__len__") and len(arr) > 0 else arr
        return None if v is None or (isinstance(v, float) and np.isnan(v)) else float(v)
    except Exception:
        return None


@st.cache_data(ttl=600, show_spinner=False)
def compute_haze(tk):
    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    close = df["Close"].astype(float).tolist()
    high = df["High"].astype(float).tolist()
    low = df["Low"].astype(float).tolist()
    volume = df["Volume"].astype(float).tolist()

    results, skipped = {}, 0
    calls = [
        ("py_sma", lambda: haze.py_sma(close, period=20), "SMA_20", False),
        ("py_sma", lambda: haze.py_sma(close, period=50), "SMA_50", False),
        ("py_ema", lambda: haze.py_ema(close, period=20), "EMA_20", False),
        ("py_ema", lambda: haze.py_ema(close, period=50), "EMA_50", False),
        ("py_rsi", lambda: haze.py_rsi(close, period=14), "RSI_14", False),
        ("py_rsi", lambda: haze.py_rsi(close, period=21), "RSI_21", False),
        ("py_macd", lambda: haze.py_macd(close, fast=12, slow=26, signal=9), "MACD", True),
        ("py_atr", lambda: haze.py_atr(high, low, close, period=14), "ATR_14", False),
        ("py_adx", lambda: haze.py_adx(high, low, close, period=14), "ADX_14", False),
        ("py_bollinger_bands", lambda: haze.py_bollinger_bands(close, period=20, std_dev=2.0), "BBANDS", True),
        ("py_obv", lambda: haze.py_obv(close, volume), "OBV", False),
        ("py_mfi", lambda: haze.py_mfi(high, low, close, volume, period=14), "MFI_14", False),
        ("py_supertrend", lambda: haze.py_supertrend(high, low, close, period=10, multiplier=3.0), "SUPERTREND", True),
        ("py_harmonics", lambda: haze.py_harmonics(high, low, close), "HARMONICS", True),
    ]
    for _, fn, label, multi in calls:
        try:
            res = fn()
            if multi and isinstance(res, (tuple, list)):
                for i, item in enumerate(res):
                    v = _last(item)
                    if v is not None:
                        results[f"HAZE.{label}.{i}"] = v
            else:
                v = _last(res)
                if v is not None:
                    results[f"HAZE.{label}"] = v
        except Exception:
            skipped += 1

    try:
        pats = haze.py_harmonics_patterns(high, low, left_bars=5, right_bars=5, include_forming=True)
        if pats:
            results["HAZE.HARMONIC_Count"] = len(pats)
            for i, p in enumerate(pats[:5]):
                results[f"HAZE.HARMONIC.{i}.type"] = str(getattr(p, "pattern_type_zh", "?"))
                results[f"HAZE.HARMONIC.{i}.state"] = str(getattr(p, "state", "?"))
                prob = getattr(p, "completion_probability", None)
                if prob is not None:
                    results[f"HAZE.HARMONIC.{i}.prob"] = float(prob)
    except Exception:
        pass

    if skipped: results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"haze-library — {tk}"
    return results
