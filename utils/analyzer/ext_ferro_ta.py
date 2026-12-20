"""ferro-ta — Rust-backed TA-Lib replacement, 155+ indicators.

API kompatibel dengan TA-Lib:
    from ferro_ta import SMA, RSI, MACD, BBANDS
    sma = SMA(close, timeperiod=20)
    rsi = RSI(close, timeperiod=14)
    macd_line, signal, hist = MACD(close, fastperiod=12, slowperiod=26, signalperiod=9)

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import numpy as np
import pandas as pd
import streamlit as st


# Daftar indikator ferro-ta yang akan dipanggil
# Format: (nama_fungsi, args, label)
FERRO_CALLS = [
    # --- Overlap / Moving Averages ---
    ("SMA", (20,), "SMA_20"),
    ("SMA", (50,), "SMA_50"),
    ("SMA", (200,), "SMA_200"),
    ("EMA", (20,), "EMA_20"),
    ("EMA", (50,), "EMA_50"),
    ("WMA", (20,), "WMA_20"),
    ("DEMA", (20,), "DEMA_20"),
    ("TEMA", (20,), "TEMA_20"),
    ("TRIMA", (20,), "TRIMA_20"),
    ("KAMA", (10,), "KAMA_10"),
    ("T3", (5,), "T3_5"),
    # --- Momentum ---
    ("RSI", (14,), "RSI_14"),
    ("RSI", (21,), "RSI_21"),
    ("MACD", (12, 26, 9), "MACD"),
    ("STOCH", (14, 3, 3), "STOCH"),
    ("STOCHRSI", (14,), "STOCHRSI_14"),
    ("CCI", (14,), "CCI_14"),
    ("CMO", (14,), "CMO_14"),
    ("MFI", (14,), "MFI_14"),
    ("ROC", (10,), "ROC_10"),
    ("ROCP", (10,), "ROCP_10"),
    ("MOM", (10,), "MOM_10"),
    ("WILLR", (14,), "WILLR_14"),
    ("TRIX", (15,), "TRIX_15"),
    ("ULTOSC", (7, 14, 28), "ULTOSC"),
    ("PPO", (12, 26, 9), "PPO"),
    ("APO", (12, 26, 9), "APO"),
    ("BOP", (), "BOP"),
    # --- Volatility ---
    ("ATR", (14,), "ATR_14"),
    ("NATR", (14,), "NATR_14"),
    ("TRANGE", (), "TRANGE"),
    ("BBANDS", (20, 2, 2), "BBANDS"),
    # --- Trend Strength ---
    ("ADX", (14,), "ADX_14"),
    ("ADXR", (14,), "ADXR_14"),
    ("DX", (14,), "DX_14"),
    ("AROON", (14,), "AROON_14"),
    ("AROONOSC", (14,), "AROONOSC_14"),
    ("SAR", (0.02, 0.2), "SAR"),
    # --- Volume ---
    ("OBV", (), "OBV"),
    ("AD", (), "AD"),
    ("ADOSC", (3, 10), "ADOSC"),
    ("MFI", (14,), "MFI_14"),
    # --- Statistical ---
    ("STDDEV", (20,), "STDDEV_20"),
    ("VAR", (20,), "VAR_20"),
    ("LINEARREG", (14,), "LINEARREG_14"),
    ("LINEARREG_SLOPE", (14,), "LINREG_SLOPE_14"),
    ("CORREL", (20,), "CORREL_20"),
]


def _safe_last(arr):
    """Ambil nilai terakhir dari array/Series, return None kalau NaN."""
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


def _parse_result(res):
    """Parse output ferro-ta → dict {suffix: value} atau float."""
    if res is None:
        return None
    if isinstance(res, (tuple, list)):
        out = {}
        for i, item in enumerate(res):
            v = _safe_last(item)
            if v is not None:
                out[f".{i}"] = v
        return out if out else None
    v = _safe_last(res)
    return v


@st.cache_data(ttl=600, show_spinner=False)
def compute_ferro_ta(tk):
    """Hitung indikator via ferro-ta (Rust, TA-Lib-compatible)."""
    try:
        import ferro_ta
    except ImportError:
        return {"_error": "pip install ferro-ta"}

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

    for fname, args, label in FERRO_CALLS:
        fn = getattr(ferro_ta, fname, None)
        if fn is None:
            errors.append(f"{fname}: tidak ada di ferro_ta")
            continue

        # Coba signature: input close, HLC, atau HLCV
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

        parsed = _parse_result(res)
        if parsed is None:
            errors.append(f"{fname}: output kosong")
            continue

        if isinstance(parsed, dict):
            for k, v in parsed.items():
                results[f"FERRO.{label}{k}"] = v
        else:
            results[f"FERRO.{label}"] = parsed

    if errors:
        results["_errors"] = errors[:20]
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"ferro-ta — {tk}"
    return results
