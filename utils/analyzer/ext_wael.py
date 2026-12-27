"""wael-lib — 30+ indicators + outlier handling + LSTM sequence utilities."""
import numpy as np
import pandas as pd
import streamlit as st
from wael_lib import TechAnalysis


def _last(series):
    try:
        if series is None:
            return None
        v = series.iloc[-1] if hasattr(series, "iloc") else series[-1]
        return None if v is None or (isinstance(v, float) and np.isnan(v)) else float(v)
    except Exception:
        return None


@st.cache_data(ttl=600, show_spinner=False)
def compute_wael(tk):
    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    ta = TechAnalysis()
    close = df["Close"]
    high = df["High"]
    low = df["Low"]
    vol = df["Volume"]

    results = {}
    skipped = 0

    # Moving Averages
    for label, fn, length in [
        ("SMA_20", ta.sma, 20), ("SMA_50", ta.sma, 50),
        ("EMA_20", ta.ema, 20), ("EMA_50", ta.ema, 50),
        ("WMA_20", ta.wma, 20), ("TEMA_20", ta.tema, 20),
    ]:
        try:
            v = _last(fn(close, length))
            if v is not None:
                results[f"WAEL.{label}"] = v
        except Exception:
            skipped += 1

    # Oscillators & Momentum
    try:
        results["WAEL.RSI_14"] = _last(ta.rsi(close, 14))
    except Exception:
        skipped += 1
    try:
        results["WAEL.MFI_14"] = _last(ta.mfi(high, low, close, vol, 14))
    except Exception:
        skipped += 1
    try:
        results["WAEL.ADX_14"] = _last(ta.adx(high, low, close, 14))
    except Exception:
        skipped += 1
    try:
        macd, sig, hist = ta.macd(close)
        results["WAEL.MACD"] = _last(macd)
        results["WAEL.MACD_Signal"] = _last(sig)
        results["WAEL.MACD_Hist"] = _last(hist)
    except Exception:
        skipped += 1
    try:
        k, d = ta.stoch(high, low, close, 14, 3)
        results["WAEL.Stoch_K"] = _last(k)
        results["WAEL.Stoch_D"] = _last(d)
    except Exception:
        skipped += 1

    # Volatility
    try:
        results["WAEL.ATR_14"] = _last(ta.atr(high, low, close, 14))
    except Exception:
        skipped += 1
    try:
        results["WAEL.STDDEV_20"] = _last(ta.stdev(close, 20))
    except Exception:
        skipped += 1

    # Price range categorization (unique to wael-lib)
    try:
        cats = ta.categorize_price_ranges(close)
        results["WAEL.Price_Range"] = str(cats.iloc[-1])
    except Exception:
        skipped += 1

    if skipped:
        results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"wael-lib — {tk}"
    return results
