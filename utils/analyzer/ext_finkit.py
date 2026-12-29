"""qx-finkit — Rust-powered quant compute engine, 150+ batch + 98 streaming.

API mirip TA-Lib:
    import finkit as ta
    sma = ta.sma(close, timeperiod=14)
    rsi = ta.rsi(close, timeperiod=14)
    macd, signal, hist = ta.macd(close, fastperiod=12, slowperiod=26, signalperiod=9)

Fitur unik: Ehlers Cycle Filters, Formula Engine, Chart Patterns (H&S, Double Top/Bottom, dll).

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import numpy as np
import pandas as pd
import streamlit as st


FINKIT_CALLS = [
    # --- Overlap ---
    ("sma", (20,), "SMA_20"),
    ("sma", (50,), "SMA_50"),
    ("ema", (20,), "EMA_20"),
    ("ema", (50,), "EMA_50"),
    ("wma", (20,), "WMA_20"),
    ("dema", (20,), "DEMA_20"),
    ("tema", (20,), "TEMA_20"),
    ("trima", (20,), "TRIMA_20"),
    ("kama", (10,), "KAMA_10"),
    # --- Momentum ---
    ("rsi", (14,), "RSI_14"),
    ("rsi", (21,), "RSI_21"),
    ("macd", (12, 26, 9), "MACD"),
    # ("stoch", (14, 3, 3), "STOCH"),
    ("stochrsi", (14,), "STOCHRSI_14"),
    ("cci", (14,), "CCI_14"),
    ("cmo", (14,), "CMO_14"),
    ("mfi", (14,), "MFI_14"),
    ("roc", (10,), "ROC_10"),
    ("mom", (10,), "MOM_10"),
    ("willr", (14,), "WILLR_14"),
    ("trix", (15,), "TRIX_15"),
    ("ultosc", (7, 14, 28), "ULTOSC"),
    # --- Volatility ---
    ("atr", (14,), "ATR_14"),
    ("natr", (14,), "NATR_14"),
    ("bbands", (20, 2, 2), "BBANDS"),
    # --- Trend Strength ---
    ("adx", (14,), "ADX_14"),
    ("adxr", (14,), "ADXR_14"),
    ("aroon", (14,), "AROON_14"),
    ("aroonosc", (14,), "AROONOSC_14"),
    ("sar", (0.02, 0.2), "SAR"),
    # --- Volume ---
    ("obv", (), "OBV"),
    ("ad", (), "AD"),
    ("adosc", (3, 10), "ADOSC"),
    # --- Cycle / Ehlers ---
]


def _safe_last(arr):
    try:
        if arr is None: return None
        if isinstance(arr, (list, tuple)):
            arr = arr[-1] if arr else None
            if arr is None: return None
        if hasattr(arr, "__len__") and len(arr) > 0:
            v = arr[-1]
            if v is None or (isinstance(v, float) and np.isnan(v)): return None
            return float(v)
        return float(arr) if arr is not None else None
    except Exception:
        return None


def _parse_result(res):
    if res is None: return None
    if isinstance(res, (tuple, list)):
        out = {}
        for i, item in enumerate(res):
            v = _safe_last(item)
            if v is not None: out[f".{i}"] = v
        return out if out else None
    return _safe_last(res)


@st.cache_data(ttl=600, show_spinner=False)
def compute_finkit(tk):
    """Hitung indikator via finkit (Rust, Ehlers cycle + pattern)."""
    try:
        import finkit as ta
    except ImportError:
        return {"_error": "pip install qx-finkit"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    close = df["Close"].astype(float).to_numpy()
    high = df["High"].astype(float).to_numpy()
    low = df["Low"].astype(float).to_numpy()
    volume = df["Volume"].astype(float).to_numpy()
    open_ = df["Open"].astype(float).to_numpy() if "Open" in df.columns else close

    results = {}
    errors = []

    for fname, args, label in FINKIT_CALLS:
        fn = getattr(ta, fname, None)
        if fn is None:
            errors.append(f"{fname}: tidak ada di finkit")
            continue

        res = None
        for inputs in [
            (close,),
            (high, low),
            (high, low, close),
            (high, low, close, volume),
            (close, volume),
            (open_, high, low, close),
            (open_, high, low, close, volume),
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

        parsed = _parse_result(res)
        if parsed is None:
            errors.append(f"{fname}: output kosong")
            continue

        if isinstance(parsed, dict):
            for k, v in parsed.items():
                results[f"FINKIT.{label}{k}"] = v
        else:
            results[f"FINKIT.{label}"] = parsed

    if errors:
        results["_errors"] = errors[:20]
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"finkit — {tk}"
    return results