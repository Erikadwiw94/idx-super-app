"""numta — pure Python TA library via pandas .ta accessor."""
import pandas as pd
import numpy as np
import streamlit as st

# Accessor methods yang kita call: (method, kwargs, label)
NUMTA_CALLS = [
    ("sma", {"length": 20}, "SMA_20"),
    ("sma", {"length": 50}, "SMA_50"),
    ("ema", {"length": 20}, "EMA_20"),
    ("ema", {"length": 50}, "EMA_50"),
    ("rsi", {"length": 14}, "RSI_14"),
    ("rsi", {"length": 21}, "RSI_21"),
    ("macd", {}, "MACD"),
    ("atr", {"length": 14}, "ATR_14"),
    ("adx", {"length": 14}, "ADX_14"),
    ("bbands", {"length": 20}, "BBANDS"),
    ("stoch", {}, "STOCH"),
    ("cci", {"length": 14}, "CCI_14"),
    ("mfi", {"length": 14}, "MFI_14"),
    ("roc", {"length": 10}, "ROC_10"),
    ("obv", {}, "OBV"),
    ("willr", {"length": 14}, "WILLR_14"),
]


def _safe_last(arr):
    try:
        if arr is None:
            return None
        if isinstance(arr, (list, tuple)):
            arr = arr[-1] if arr else None
            if arr is None:
                return None
        if hasattr(arr, "iloc"):
            v = arr.iloc[-1]
        elif hasattr(arr, "__len__") and len(arr) > 0:
            v = arr[-1]
        else:
            v = arr
        if v is None or (isinstance(v, float) and np.isnan(v)):
            return None
        return float(v)
    except Exception:
        return None


@st.cache_data(ttl=600, show_spinner=False)
def compute_numta(tk):
    """Hitung indikator numta via pandas .ta accessor."""
    try:
        import numta  # noqa: F401 — regs .ta accessor
    except ImportError:
        return {"_error": "pip install numta"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    results = {}
    skipped = 0

    for method, kwargs, label in NUMTA_CALLS:
        try:
            fn = getattr(df.ta, method, None)
            if fn is None:
                skipped += 1
                continue
            res = fn(**kwargs) if kwargs else fn()
            if res is None:
                skipped += 1
                continue

            # Multi-output (tuple/DataFrame)
            if isinstance(res, pd.DataFrame):
                for col in res.columns:
                    v = _safe_last(res[col])
                    if v is not None:
                        results[f"NUMTA.{label}.{col}"] = v
            elif isinstance(res, tuple):
                for i, item in enumerate(res):
                    v = _safe_last(item)
                    if v is not None:
                        results[f"NUMTA.{label}.{i}"] = v
            else:
                v = _safe_last(res)
                if v is not None:
                    results[f"NUMTA.{label}"] = v
        except Exception as e:
            skipped += 1

    if skipped > 0:
        results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"numta — {tk}"
    return results
