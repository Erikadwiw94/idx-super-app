"""wickra — Rust-backed TA. Whitelist indicator yang confirmed working."""
import numpy as np
import pandas as pd
import streamlit as st

# Indicator yang confirmed working di wickra
WICKRA_CALLS = [
    ("SMA", 20, "SMA_20"),
    ("SMA", 50, "SMA_50"),
    ("SMA", 200, "SMA_200"),
    ("EMA", 20, "EMA_20"),
    ("EMA", 50, "EMA_50"),
    ("WMA", 20, "WMA_20"),
    ("HMA", 20, "HMA_20"),
    ("DEMA", 20, "DEMA_20"),
    ("TEMA", 20, "TEMA_20"),
    ("KAMA", 10, "KAMA_10"),
    ("TRIX", 15, "TRIX_15"),
    ("RSI", 14, "RSI_14"),
    ("RSI", 21, "RSI_21"),
    ("CCI", 14, "CCI_14"),
    ("MFI", 14, "MFI_14"),
    ("ROC", 10, "ROC_10"),
    ("MOM", 10, "MOM_10"),
    ("CMO", 14, "CMO_14"),
    ("TSI", 25, "TSI_25"),
    ("PPO", 12, "PPO"),
    ("APO", 12, "APO"),
    ("ATR", 14, "ATR_14"),
    ("NATR", 14, "NATR_14"),
    ("PSAR", 0.02, "PSAR"),
    ("KVO", 34, "KVO"),
    ("DX", 14, "DX_14"),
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


def _parse_result(res):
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
def compute_wickra(tk):
    """Hitung indikator via wickra (whitelist confirmed working)."""
    try:
        import wickra as ta
    except ImportError:
        return {"_error": "pip install wickra"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    close = df["Close"].astype(float).to_numpy()
    high = df["High"].astype(float).to_numpy()
    low = df["Low"].astype(float).to_numpy()
    volume = df["Volume"].astype(float).to_numpy()

    results = {}
    skipped = 0

    for ind_name, period, label in WICKRA_CALLS:
        cls = getattr(ta, ind_name, None)
        if cls is None:
            skipped += 1
            continue

        try:
            ind = cls(period)
        except Exception:
            skipped += 1
            continue

        res = None
        for inputs in [(close,), (high, low, close), (high, low, close, volume)]:
            try:
                res = ind.batch(*inputs)
                break
            except Exception:
                continue

        if res is None:
            skipped += 1
            continue

        parsed = _parse_result(res)
        if parsed is None:
            skipped += 1
            continue

        if isinstance(parsed, dict):
            for k, v in parsed.items():
                results[f"WICKRA.{label}{k}"] = v
        else:
            results[f"WICKRA.{label}"] = parsed

    if skipped > 0:
        results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"wickra — {tk}"
    return results
