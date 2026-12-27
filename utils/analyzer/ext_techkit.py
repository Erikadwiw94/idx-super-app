"""techkit — 153 indicators, 100% TA-Lib compatible via talib_compat.

Menggunakan `from techkit import talib_compat as ta` — signature sama persis
dengan TA-Lib: ta.SMA(prices, timeperiod=20), ta.MACD(prices, fastperiod=12, ...).

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import numpy as np
import pandas as pd
import streamlit as st


# Daftar indikator yang akan dipanggil via talib_compat
# Format: (nama_fungsi, kwargs, label, multi_output)
TECHKIT_CALLS = [
    # Moving Averages
    ("SMA", {"timeperiod": 20}, "SMA_20", False),
    ("SMA", {"timeperiod": 50}, "SMA_50", False),
    ("EMA", {"timeperiod": 20}, "EMA_20", False),
    ("EMA", {"timeperiod": 50}, "EMA_50", False),
    ("WMA", {"timeperiod": 20}, "WMA_20", False),
    ("DEMA", {"timeperiod": 20}, "DEMA_20", False),
    ("TEMA", {"timeperiod": 20}, "TEMA_20", False),
    ("TRIMA", {"timeperiod": 20}, "TRIMA_20", False),
    ("KAMA", {"timeperiod": 10}, "KAMA_10", False),
    ("T3", {"timeperiod": 5, "vfactor": 0.7}, "T3_5", False),
    # Momentum
    ("RSI", {"timeperiod": 14}, "RSI_14", False),
    ("RSI", {"timeperiod": 21}, "RSI_21", False),
    ("MACD", {"fastperiod": 12, "slowperiod": 26, "signalperiod": 9}, "MACD", True),
    ("STOCH", {"fastk_period": 14, "slowk_period": 3, "slowd_period": 3}, "STOCH", True),
    ("STOCHRSI", {"timeperiod": 14}, "STOCHRSI_14", False),
    ("CCI", {"timeperiod": 14}, "CCI_14", False),
    ("CMO", {"timeperiod": 14}, "CMO_14", False),
    ("MFI", {"timeperiod": 14}, "MFI_14", False),
    ("ROC", {"timeperiod": 10}, "ROC_10", False),
    ("MOM", {"timeperiod": 10}, "MOM_10", False),
    ("WILLR", {"timeperiod": 14}, "WILLR_14", False),
    ("TRIX", {"timeperiod": 15}, "TRIX_15", False),
    # Volatility
    ("ATR", {"timeperiod": 14}, "ATR_14", False),
    ("NATR", {"timeperiod": 14}, "NATR_14", False),
    ("BBANDS", {"timeperiod": 20, "nbdevup": 2, "nbdevdn": 2}, "BBANDS", True),
    # Trend strength
    ("ADX", {"timeperiod": 14}, "ADX_14", False),
    ("ADXR", {"timeperiod": 14}, "ADXR_14", False),
    ("AROON", {"timeperiod": 14}, "AROON_14", True),
    ("AROONOSC", {"timeperiod": 14}, "AROONOSC_14", False),
    ("DX", {"timeperiod": 14}, "DX_14", False),
    ("SAR", {"acceleration": 0.02, "maximum": 0.2}, "SAR", False),
    # Volume
    ("OBV", {}, "OBV", False),
    ("AD", {}, "AD", False),
    ("ADOSC", {"fastperiod": 3, "slowperiod": 10}, "ADOSC", False),
    # Statistics
    ("STDDEV", {"timeperiod": 20}, "STDDEV_20", False),
    ("VAR", {"timeperiod": 20}, "VAR_20", False),
    ("LINEARREG", {"timeperiod": 14}, "LINREG_14", False),
    ("LINEARREG_SLOPE", {"timeperiod": 14}, "LINREG_SLOPE_14", False),
    ("CORREL", {"timeperiod": 20}, "CORREL_20", False),
]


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
def compute_techkit(tk):
    """Hitung indikator via techkit.talib_compat (TA-Lib drop-in replacement)."""
    try:
        from techkit import talib_compat as ta
    except ImportError:
        return {"_error": "pip install techkit"}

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
    skipped = 0

    for fname, kwargs, label, multi in TECHKIT_CALLS:
        fn = getattr(ta, fname, None)
        if fn is None:
            skipped += 1
            continue

        # Coba signature: close-only, HLC, HLCV, OHLCV
        res = None
        for inputs in [
            (close,),
            (high, low, close),
            (high, low, close, volume),
            (open_, high, low, close, volume),
        ]:
            try:
                res = fn(*inputs, **kwargs)
                break
            except Exception:
                continue

        if res is None:
            skipped += 1
            continue

        if multi and isinstance(res, (tuple, list)):
            for i, item in enumerate(res):
                v = _last(item)
                if v is not None:
                    results[f"TECHKIT.{label}.{i}"] = v
        else:
            v = _last(res)
            if v is not None:
                results[f"TECHKIT.{label}"] = v

    if skipped:
        results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"techkit — {tk}"
    return results
