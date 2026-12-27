"""tradingview-indicators — 数值与 TradingView 平台对齐的指标库。

API: import tradingview_indicators as ta
     ta.ema(source, 14) → Series/array
     ta.MACD(source, 12, 26, 9).get_histogram → array
     ta.DMI(df, "close").adx() → tuple of 3 arrays

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import numpy as np
import pandas as pd
import streamlit as st
import tradingview_indicators as ta


def _last(arr):
    try:
        if arr is None:
            return None
        v = arr.iloc[-1] if hasattr(arr, "iloc") else arr[-1]
        return None if v is None or (isinstance(v, float) and np.isnan(v)) else float(v)
    except Exception:
        return None


@st.cache_data(ttl=600, show_spinner=False)
def compute_tradingview(tk):
    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    close = df["Close"]
    results = {}
    skipped = 0

    # ---- Moving Averages ----
    for label, fn, length in [
        ("SMA_20", ta.sma, 20), ("SMA_50", ta.sma, 50),
        ("EMA_20", ta.ema, 20), ("EMA_50", ta.ema, 50),
        ("RMA_14", ta.rma, 14),
    ]:
        try:
            v = _last(fn(close, length))
            if v is not None:
                results[f"TV.{label}"] = v
        except Exception:
            skipped += 1

    # ---- Momentum ----
    for label, fn, length in [
        ("RSI_14", ta.RSI, 14), ("RSI_21", ta.RSI, 21),
        ("CCI_14", ta.CCI, 14), ("TRIX_15", ta.TRIX, 15),
    ]:
        try:
            v = _last(fn(close, length))
            if v is not None:
                results[f"TV.{label}"] = v
        except Exception:
            skipped += 1

    # ---- MACD (object with get_histogram) ----
    try:
        macd_obj = ta.MACD(close, 12, 26, 9)
        results["TV.MACD_Hist"] = _last(macd_obj.get_histogram)
    except Exception:
        skipped += 1

    # ---- Bollinger Bands (returns tuple of 3) ----
    try:
        bb = ta.bollinger_bands(close, 20, 2)
        if isinstance(bb, (tuple, list)) and len(bb) >= 3:
            results["TV.BB_Upper"] = _last(bb[0])
            results["TV.BB_Middle"] = _last(bb[1])
            results["TV.BB_Lower"] = _last(bb[2])
    except Exception:
        skipped += 1

    # ---- DMI/ADX (needs df, column name) ----
    try:
        dmi = ta.DMI(df, "close")
        adx_tuple = dmi.adx()  # returns (ADX, DI+, DI-)
        if isinstance(adx_tuple, (tuple, list)) and len(adx_tuple) >= 3:
            results["TV.ADX"] = _last(adx_tuple[0])
            results["TV.DI_Plus"] = _last(adx_tuple[1])
            results["TV.DI_Minus"] = _last(adx_tuple[2])
    except Exception:
        skipped += 1

    # ---- Stochastic ----
    try:
        stoch_k, stoch_d = ta.stoch(close, close, close, 14, 3)  # 或 ta.stoch(df)
        results["TV.Stoch_K"] = _last(stoch_k)
        results["TV.Stoch_D"] = _last(stoch_d)
    except Exception:
        skipped += 1

    # ---- Ichimoku ----
    try:
        ichi = ta.Ichimoku(df)
        if isinstance(ichi, (tuple, list)) and len(ichi) >= 2:
            results["TV.Ichimoku_A"] = _last(ichi[0])
            results["TV.Ichimoku_B"] = _last(ichi[1])
    except Exception:
        skipped += 1

    # ---- TSI / SMIO / Didi ----
    for label, fn in [
        ("TSI", lambda: ta.tsi(close, 25, 13)),
        ("SMIO", lambda: ta.SMIO(close)),
        ("Didi_Index", lambda: ta.didi_index(close, 14)),
    ]:
        try:
            v = _last(fn())
            if v is not None:
                results[f"TV.{label}"] = v
        except Exception:
            skipped += 1

    if skipped:
        results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"tradingview-indicators — {tk}"
    return results
