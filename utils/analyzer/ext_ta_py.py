"""ta_py — 151 indikator, zero-dependency pure Python.

API: import ta_py as ta; ta.sma(prices, period); ta.rsi(prices, period)

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import numpy as np
import pandas as pd
import streamlit as st
import ta_py as ta


TA_PY_CALLS = [
    # Overlap
    ("sma", (20,), "SMA_20"),
    ("sma", (50,), "SMA_50"),
    ("ema", (20,), "EMA_20"),
    ("ema", (50,), "EMA_50"),
    ("wma", (20,), "WMA_20"),
    ("dema", (20,), "DEMA_20"),
    ("tema", (20,), "TEMA_20"),
    ("trima", (20,), "TRIMA_20"),
    ("kama", (10,), "KAMA_10"),
    # Momentum
    ("rsi", (14,), "RSI_14"),
    ("rsi", (21,), "RSI_21"),
    ("macd", (12, 26, 9), "MACD"),
    ("stoch", (14, 3, 3), "STOCH"),
    ("cci", (14,), "CCI_14"),
    ("cmo", (14,), "CMO_14"),
    ("mfi", (14,), "MFI_14"),
    ("roc", (10,), "ROC_10"),
    ("mom", (10,), "MOM_10"),
    ("willr", (14,), "WILLR_14"),
    ("trix", (15,), "TRIX_15"),
    # Volatility
    ("atr", (14,), "ATR_14"),
    ("natr", (14,), "NATR_14"),
    ("bbands", (20, 2, 2), "BBANDS"),
    ("keltner", (20, 2), "KELTNER"),
    # Trend
    ("adx", (14,), "ADX_14"),
    ("aroon", (14,), "AROON_14"),
    ("supertrend", (10, 3), "SUPERTREND"),
    # Volume
    ("obv", (), "OBV"),
    ("ad", (), "AD"),
    ("adosc", (3, 10), "ADOSC"),
    ("vwap", (), "VWAP"),
    # Statistical
    ("stddev", (20,), "STDDEV_20"),
    ("linreg", (14,), "LINREG_14"),
]


def _safe_last(arr):
    try:
        if arr is None:
            return None
        if isinstance(arr, (list, tuple)):
            arr = arr[-1] if arr else None
            if arr is None:
                return None
        if hasattr(arr, "__len__") and len(arr) > 0:
            v = arr[-1]
            if v is None or (isinstance(v, float) and np.isnan(v)):
                return None
            return float(v)
        return float(arr) if arr is not None else None
    except Exception:
        return None


def _parse(res):
    if res is None:
        return None
    if isinstance(res, (tuple, list)):
        out = {}
        for i, item in enumerate(res):
            v = _safe_last(item)
            if v is not None:
                out[f".{i}"] = v
        return out if out else None
    return _safe_last(res)


@st.cache_data(ttl=600, show_spinner=False)
def compute_ta_py(tk):
    """Hitung indikator via ta_py (151 indikator, zero dependencies)."""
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

    for fname, args, label in TA_PY_CALLS:
        fn = getattr(ta, fname, None)
        if fn is None:
            errors.append(f"{fname}: tidak ada di ta_py")
            continue

        res = None
        for inputs in [
            (close,),
            (high, low, close),
            (high, low, close, volume),
        ]:
            try:
                if args:
                    res = fn(*inputs, *args)
                else:
                    res = fn(*inputs)
                break
            except Exception:
                continue

        if res is None:
            errors.append(f"{fname}: semua signature gagal")
            continue

        parsed = _parse(res)
        if parsed is None:
            errors.append(f"{fname}: output kosong")
            continue

        if isinstance(parsed, dict):
            for k, v in parsed.items():
                results[f"TA_PY.{label}{k}"] = v
        else:
            results[f"TA_PY.{label}"] = parsed

    if errors:
        results["_errors"] = errors[:20]
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"ta_py — {tk}"
    return results
