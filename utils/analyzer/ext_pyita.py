"""pyita — 28 indicators, NumPy + Numba JIT acceleration.

API: quotes = ta.Quotes(df); sma = ta.sma(quotes, period=20); sma.sma
"""
import numpy as np
import pandas as pd
import streamlit as st


def _last(arr):
    try:
        if arr is None:
            return None
        v = arr.iloc[-1] if hasattr(arr, "iloc") else (arr[-1] if len(arr) > 0 else None)
        return None if v is None or (isinstance(v, float) and np.isnan(v)) else float(v)
    except Exception:
        return None


@st.cache_data(ttl=600, show_spinner=False)
def compute_pyita(tk):
    try:
        import pyita as ta
    except ImportError:
        return {"_error": "pip install pyita"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    # pyita requires lowercase OHLCV columns
    d = df.copy()
    d.columns = [str(c).lower() for c in d.columns]

    try:
        quotes = ta.Quotes(d)
    except Exception as e:
        return {"_error": f"Quotes init: {str(e)[:100]}"}

    results = {}
    skipped = 0

    # (function, kwargs, label, attribute)
    calls = [
        ("sma", {"period": 20}, "SMA_20", "sma"),
        ("sma", {"period": 50}, "SMA_50", "sma"),
        ("ema", {"period": 20}, "EMA_20", "ema"),
        ("ema", {"period": 50}, "EMA_50", "ema"),
        ("rsi", {"period": 14}, "RSI_14", "rsi"),
        ("rsi", {"period": 21}, "RSI_21", "rsi"),
        ("macd", {"fast": 12, "slow": 26, "signal": 9}, "MACD", "macd"),
        ("bollinger_bands", {"period": 20, "deviation": 2}, "BB", "mid_line"),
        ("atr", {"period": 14}, "ATR_14", "atr"),
        ("adx", {"period": 14}, "ADX_14", "adx"),
        ("cci", {"period": 14}, "CCI_14", "cci"),
        ("mfi", {"period": 14}, "MFI_14", "mfi"),
        ("roc", {"period": 10}, "ROC_10", "roc"),
        ("williams_r", {"period": 14}, "WILLR_14", "williams_r"),
        ("stochastic", {"k": 14, "d": 3}, "STOCH", "k"),
        ("obv", {}, "OBV", "obv"),
    ]

    for fname, kwargs, label, attr in calls:
        try:
            fn = getattr(ta, fname, None)
            if fn is None:
                skipped += 1
                continue
            out = fn(quotes, **kwargs) if kwargs else fn(quotes)
            if out is None:
                skipped += 1
                continue
            v = _last(getattr(out, attr, out))
            if v is not None:
                results[f"PYITA.{label}"] = v
            # Multi-output (MACD, BB)
            for extra in ["signal", "hist", "up_line", "down_line"]:
                if hasattr(out, extra):
                    ev = _last(getattr(out, extra))
                    if ev is not None:
                        results[f"PYITA.{label}.{extra}"] = ev
        except Exception:
            skipped += 1

    if skipped:
        results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"pyita — {tk}"
    return results
