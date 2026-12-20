"""haze-library — 215+ indikator Rust-backed + deteksi pola harmonik."""
import numpy as np
import pandas as pd
import streamlit as st
import haze

# Daftar indikator haze yang akan dipanggil (sesuaikan nama fungsi jika perlu)
HAZE_CALLS = [
    ("rsi", (14,), "RSI_14"),
    ("macd", (12, 26, 9), "MACD"),
    ("atr", (14,), "ATR_14"),
    ("bollinger_bands", (20, 2), "BBANDS"),
    ("sma", (20,), "SMA_20"),
    ("ema", (20,), "EMA_20"),
    ("adx", (14,), "ADX_14"),
    ("stoch", (14, 3, 3), "STOCH"),
    ("cci", (14,), "CCI_14"),
    ("mfi", (14,), "MFI_14"),
    ("obv", (), "OBV"),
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

def _parse(res):
    if res is None: return None
    if isinstance(res, (tuple, list)):
        out = {}
        for i, item in enumerate(res):
            v = _safe_last(item)
            if v is not None: out[f".{i}"] = v
        return out if out else None
    return _safe_last(res)

@st.cache_data(ttl=600, show_spinner=False)
def compute_haze(tk):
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

    # Panggil indikator standar
    for fname, args, label in HAZE_CALLS:
        fn = getattr(haze, fname, None) or getattr(haze, f"py_{fname}", None)
        if fn is None:
            errors.append(f"{fname}: tidak ada")
            continue
        res = None
        for inputs in [(close,), (high, low, close), (high, low, close, volume)]:
            try:
                res = fn(*inputs, *args) if args else fn(*inputs)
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
                results[f"HAZE.{label}{k}"] = v
        else:
            results[f"HAZE.{label}"] = parsed

    # Deteksi pola harmonik — cari fungsi yang tersedia
    harmonic_funcs = [x for x in dir(haze) if "harmonic" in x.lower() or "pattern" in x.lower()]
    if harmonic_funcs:
        for hf in harmonic_funcs[:3]:  # batasi 3 fungsi
            try:
                fn = getattr(haze, hf)
                # Coba panggil dengan OHLC
                try:
                    res = fn(df)
                except Exception:
                    res = fn(high, low, close)
                if res is not None:
                    results[f"HAZE.HARMONIC.{hf}"] = str(res)[:200]
            except Exception as e:
                errors.append(f"{hf}: {str(e)[:50]}")

    if errors:
        results["_errors"] = errors[:20]
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"haze-library — {tk}"
    return results
