"""numta — 通过 pandas .ta 访问器调用，不能直接 numta.sma()"""
import pandas as pd
import numpy as np
import streamlit as st
import numta  # 自动注册 .ta 访问器


def _last(series):
    try:
        if series is None:
            return None
        v = series.iloc[-1] if hasattr(series, "iloc") else series[-1]
        return None if v is None or (isinstance(v, float) and np.isnan(v)) else float(v)
    except Exception:
        return None


@st.cache_data(ttl=600, show_spinner=False)
def compute_numta(tk):
    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    d = df.copy()
    d.columns = [str(c).lower() for c in d.columns]

    results, skipped = {}, 0
    calls = [
        ("sma", {"timeperiod": 20}, "SMA_20"),
        ("sma", {"timeperiod": 50}, "SMA_50"),
        ("ema", {"timeperiod": 20}, "EMA_20"),
        ("ema", {"timeperiod": 50}, "EMA_50"),
        ("rsi", {"timeperiod": 14}, "RSI_14"),
        ("rsi", {"timeperiod": 21}, "RSI_21"),
        ("macd", {}, "MACD"),
        ("atr", {"timeperiod": 14}, "ATR_14"),
        ("adx", {"timeperiod": 14}, "ADX_14"),
        ("bbands", {"timeperiod": 20}, "BBANDS"),
        ("stoch", {}, "STOCH"),
        ("cci", {"timeperiod": 14}, "CCI_14"),
        ("mfi", {"timeperiod": 14}, "MFI_14"),
        ("roc", {"timeperiod": 10}, "ROC_10"),
        ("obv", {}, "OBV"),
        ("willr", {"timeperiod": 14}, "WILLR_14"),
        ("adosc", {}, "ADOSC"),
        ("aroon", {"timeperiod": 14}, "AROON"),
    ]
    for method, kwargs, label in calls:
        try:
            fn = getattr(d.ta, method, None)
            if fn is None:
                skipped += 1; continue
            res = fn(**kwargs) if kwargs else fn()
            if res is None:
                skipped += 1; continue
            if isinstance(res, pd.DataFrame):
                for col in res.columns:
                    v = _last(res[col])
                    if v is not None:
                        results[f"NUMTA.{label}.{col}"] = v
            elif isinstance(res, tuple):
                for i, item in enumerate(res):
                    v = _last(item)
                    if v is not None:
                        results[f"NUMTA.{label}.{i}"] = v
            else:
                v = _last(res)
                if v is not None:
                    results[f"NUMTA.{label}"] = v
        except Exception:
            skipped += 1

    if skipped: results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"numta — {tk}"
    return results
