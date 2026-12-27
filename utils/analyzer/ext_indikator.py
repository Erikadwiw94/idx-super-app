"""indikator — Numba-optimized, type-safe, validated indicators."""
import numpy as np
import pandas as pd
import streamlit as st


@st.cache_data(ttl=600, show_spinner=False)
def compute_indikator(tk):
    try:
        from indikator import rsi, sma, ema, atr, vwap, macd, bollinger_bands, adx
    except ImportError:
        return {"_error": "pip install indikator"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    close = df["Close"].astype(float)
    high = df["High"].astype(float)
    low = df["Low"].astype(float)
    volume = df["Volume"].astype(float)

    results = {}
    skipped = 0

    # 单输入：只吃 close Series
    simple_calls = [
        ("rsi", lambda: rsi(close, window=14), "RSI_14"),
        ("sma", lambda: sma(close, window=20), "SMA_20"),
        ("sma", lambda: sma(close, window=50), "SMA_50"),
        ("ema", lambda: ema(close, window=20), "EMA_20"),
    ]
    for name, fn, label in simple_calls:
        try:
            res = fn()
            series = res.to_pandas() if hasattr(res, "to_pandas") else res
            v = series.iloc[-1]
            if pd.notna(v):
                results[f"INDIKATOR.{label}"] = float(v)
        except Exception:
            skipped += 1

    # 多输入：HLC / HLCV
    multi_calls = [
        ("ATR_14", lambda: atr(high, low, close, period=14)),
        ("VWAP", lambda: vwap(high, low, close, volume)),
        ("ADX_14", lambda: adx(high, low, close, period=14)),
    ]
    for label, fn in multi_calls:
        try:
            res = fn()
            series = res.to_pandas() if hasattr(res, "to_pandas") else res
            v = series.iloc[-1]
            if pd.notna(v):
                results[f"INDIKATOR.{label}"] = float(v)
        except Exception:
            skipped += 1

    # MACD / BBANDS 可能返回多列
    try:
        res = macd(close, fast_period=12, slow_period=26)
        series = res.to_pandas() if hasattr(res, "to_pandas") else res
        if isinstance(series, pd.DataFrame):
            for c in series.columns:
                v = series[c].iloc[-1]
                if pd.notna(v):
                    results[f"INDIKATOR.MACD.{c}"] = float(v)
        else:
            results["INDIKATOR.MACD"] = float(series.iloc[-1])
    except Exception:
        skipped += 1

    try:
        res = bollinger_bands(close, window=20, num_std=2.0)
        series = res.to_pandas() if hasattr(res, "to_pandas") else res
        if isinstance(series, pd.DataFrame):
            for c in series.columns:
                v = series[c].iloc[-1]
                if pd.notna(v):
                    results[f"INDIKATOR.BB.{c}"] = float(v)
    except Exception:
        skipped += 1

    if skipped:
        results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"indikator — {tk}"
    return results
