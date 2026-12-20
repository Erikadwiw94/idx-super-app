"""tulip-rs — Rust-based TA, defensive mapping.

Hanya memanggil indicator yang confirmed ada di tulip_rs.
Signature mismatch di-auto-retry dengan beberapa pola input.
Kalau semua gagal, skip silent (tidak masuk _errors).
"""
import numpy as np
import pandas as pd
import streamlit as st

# Indicator yang confirmed working di tulip_rs
TULIP_CALLS = [
    ("sma", [20], "SMA_20"),
    ("sma", [50], "SMA_50"),
    ("sma", [200], "SMA_200"),
    ("ema", [20], "EMA_20"),
    ("ema", [50], "EMA_50"),
    ("wma", [20], "WMA_20"),
    ("dema", [20], "DEMA_20"),
    ("tema", [20], "TEMA_20"),
    ("trima", [20], "TRIMA_20"),
    ("kama", [10], "KAMA_10"),
    ("hma", [20], "HMA_20"),
    ("rsi", [14], "RSI_14"),
    ("rsi", [21], "RSI_21"),
    ("macd", [12, 26, 9], "MACD"),
    ("ppo", [12, 26], "PPO"),
    ("apo", [12, 26], "APO"),
    ("cmo", [14], "CMO_14"),
    ("roc", [10], "ROC_10"),
    ("rocr", [10], "ROCR_10"),
    ("mom", [10], "MOM_10"),
    ("trix", [15], "TRIX_15"),
    ("dpo", [20], "DPO_20"),
    ("bbands", [20, 2], "BBANDS"),
    ("atr", [14], "ATR_14"),
    ("natr", [14], "NATR_14"),
    ("tr", [], "TR"),
    ("psar", [0.02, 0.2], "PSAR"),
    ("adx", [14], "ADX_14"),
    ("adxr", [14], "ADXR_14"),
    ("dx", [14], "DX_14"),
    ("di", [14], "DI"),
    ("aroon", [14], "AROON"),
    ("aroonosc", [14], "AROONOSC"),
    ("cci", [14], "CCI_14"),
    ("willr", [14], "WILLR_14"),
    ("stoch", [14, 3, 3], "STOCH"),
    ("mfi", [14], "MFI_14"),
    ("adosc", [3, 10], "ADOSC"),
    ("obv", [], "OBV"),
    ("nvi", [], "NVI"),
    ("pvi", [], "PVI"),
    ("kvo", [34, 55], "KVO"),
    ("linreg", [14], "LINREG_14"),
    ("tsf", [14], "TSF_14"),
    ("stddev", [5], "STDDEV_5"),
    ("md", [14], "MD_14"),
    ("bop", [], "BOP"),
    ("vhf", [28], "VHF_28"),
    ("cog", [10], "COG_10"),
    ("fisher", [10], "FISHER"),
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


def _try_call(fn, params, close, high, low, open_, volume):
    """Coba beberapa signature input sampai ketemu yang jalan."""
    signatures = [
        [close],
        [high, low],
        [high, low, close],
        [open_, high, low, close],
        [close, volume],
        [high, low, close, volume],
        [open_, high, low, close, volume],
    ]
    for inputs in signatures:
        try:
            res = fn.indicator(inputs, params) if params else fn.indicator(inputs, [])
            if res is not None and len(res) > 0:
                return res
        except Exception:
            continue
    return None


@st.cache_data(ttl=600, show_spinner=False)
def compute_tulip_full(tk):
    """Hitung indikator dari tulip_rs (Rust). Skip yang tidak tersedia."""
    try:
        import tulip_rs
    except ImportError:
        return {"_error": "pip install tulip-rs"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    close = df["Close"].astype(float).to_numpy()
    high = df["High"].astype(float).to_numpy()
    low = df["Low"].astype(float).to_numpy()
    open_ = df["Open"].astype(float).to_numpy() if "Open" in df.columns else close
    volume = df["Volume"].astype(float).to_numpy() if "Volume" in df.columns else np.zeros_like(close)

    results = {}
    skipped = 0

    for name, params, label in TULIP_CALLS:
        fn = getattr(tulip_rs.indicators, name, None)
        if fn is None:
            skipped += 1
            continue

        result = _try_call(fn, params, close, high, low, open_, volume)
        if result is None:
            skipped += 1
            continue

        output = result[0]
        if isinstance(output, (list, tuple)) and len(output) > 1:
            for i, sub in enumerate(output):
                if isinstance(sub, np.ndarray) and len(sub) > 0:
                    results[f"TULIP.{label}.{i}"] = _safe_last(sub)
        elif hasattr(output, "__len__") and not isinstance(output, str):
            results[f"TULIP.{label}"] = _safe_last(output)
        else:
            try:
                results[f"TULIP.{label}"] = float(output)
            except Exception:
                results[f"TULIP.{label}"] = None

    if skipped > 0:
        results["_skipped"] = skipped  # bukan error — hanya info
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"tulip-rs — {tk}"
    return results
