"""kand — Rust-backed TA library (Apache 2.0).

API mirip TA-Lib: kand.sma(close, period=20), kand.rsi(close, period=14)

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import numpy as np
import pandas as pd
import streamlit as st
import kand


KAND_CALLS = [
    ("sma", (20,), "SMA_20"),
    ("sma", (50,), "SMA_50"),
    ("ema", (20,), "EMA_20"),
    ("ema", (50,), "EMA_50"),
    ("wma", (20,), "WMA_20"),
    ("rsi", (14,), "RSI_14"),
    ("rsi", (21,), "RSI_21"),
    ("macd", (12, 26, 9), "MACD"),
    ("stoch", (14, 3, 3), "STOCH"),
    ("cci", (14,), "CCI_14"),
    ("atr", (14,), "ATR_14"),
    ("bbands", (20, 2, 2), "BBANDS"),
    ("adx", (14,), "ADX_14"),
    ("supertrend", (10, 3), "SUPERTREND"),
    ("obv", (), "OBV"),
    ("vwap", (), "VWAP"),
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
def compute_kand(tk):
    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    close = df["Close"].astype(float).to_numpy()
    high = df["High"].astype(float).to_numpy()
    low = df["Low"].astype(float).to_numpy()
    volume = df["Volume"].astype(float).to_numpy()

    results = {}
    errors = []

    for fname, args, label in KAND_CALLS:
        fn = getattr(kand, fname, None)
        if fn is None:
            errors.append(f"{fname}: tidak ada di kand")
            continue

        res = None
        for inputs in [
            (close,),
            (close, volume),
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
                results[f"KAND.{label}{k}"] = v
        else:
            results[f"KAND.{label}"] = parsed

    if errors:
        results["_errors"] = errors[:15]
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"kand — {tk}"
    return results
