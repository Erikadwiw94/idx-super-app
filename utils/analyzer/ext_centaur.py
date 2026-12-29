"""centaur_technical_indicators — 50+ indicators, Rust backend.

API benar:
  - moving_average.single.moving_average(prices, "simple")  ← bukan simple_moving_average
  - momentum_indicators.bulk.relative_strength_index(data, model, period)  ← butuh model
"""
import numpy as np
import pandas as pd
import streamlit as st


@st.cache_data(ttl=600, show_spinner=False)
def compute_centaur(tk):
    try:
        import centaur_technical_indicators as cti
    except ImportError:
        return {"_error": "pip install centaur-technical-indicators"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    close = df["Close"].astype(float).tolist()
    high = df["High"].astype(float).tolist()
    low = df["Low"].astype(float).tolist()
    volume = df["Volume"].astype(float).tolist()

    results = {}
    skipped = 0

    def _try(label, fn):
        nonlocal skipped
        try:
            v = fn()
            if v is not None and not (isinstance(v, float) and np.isnan(v)):
                results[f"CENTAUR.{label}"] = float(v)
            else:
                skipped += 1
        except Exception:
            skipped += 1

    # ---- Moving Average (API: moving_average(prices, model_type, period) → list) ----
    try:
        from centaur_technical_indicators import moving_average as ma

        # single.moving_average(prices, model) → scalar (untuk data terakhir)
        _try("SMA_20", lambda: ma.bulk.moving_average(close, "simple", 20)[-1])
        _try("SMA_50", lambda: ma.bulk.moving_average(close, "simple", 50)[-1])
        _try("EMA_20", lambda: ma.bulk.moving_average(close, "exponential", 20)[-1])
        _try("EMA_50", lambda: ma.bulk.moving_average(close, "exponential", 50)[-1])
        _try("WMA_20", lambda: ma.bulk.moving_average(close, "weighted", 20)[-1])
        _try("HMA_20", lambda: ma.bulk.moving_average(close, "hull", 20)[-1])
        _try("KAMA_10", lambda: ma.bulk.moving_average(close, "kaufman_adaptive", 10)[-1])
    except Exception:
        skipped += 7

    # ---- Momentum (API: bulk.relative_strength_index(data, model, period)) ----
    try:
        from centaur_technical_indicators import momentum_indicators as mi

        _try("RSI_14", lambda: mi.bulk.relative_strength_index(close, "smoothed_moving_average", 14)[-1])
        _try("RSI_21", lambda: mi.bulk.relative_strength_index(close, "smoothed_moving_average", 21)[-1])
        _try("CCI_14", lambda: mi.bulk.commodity_channel_index(high, low, close, "smoothed_moving_average", 14)[-1])
        _try("CMO_14", lambda: mi.bulk.chande_momentum_oscillator(close, 14)[-1])
        _try("ROC_10", lambda: mi.bulk.rate_of_change(close, 10)[-1])
        _try("Williams_R", lambda: mi.bulk.williams_percent_r(high, low, close, 14)[-1])
        _try("MFI_14", lambda: mi.bulk.money_flow_index(high, low, close, volume, 14)[-1])
        _try("Stoch_K", lambda: mi.bulk.stochastic_oscillator(high, low, close, 14)[-1])
    except Exception:
        skipped += 8

    # ---- Volatility ----
    try:
        from centaur_technical_indicators import volatility_indicators as vi

        _try("ATR_14", lambda: vi.bulk.average_true_range(high, low, close, "simple_moving_average", 14)[-1])
        _try("BBANDS_upper", lambda: vi.bulk.bollinger_bands(close, "simple_moving_average", 20, 2.0)[0][-1])
        _try("BBANDS_middle", lambda: vi.bulk.bollinger_bands(close, "simple_moving_average", 20, 2.0)[1][-1])
        _try("BBANDS_lower", lambda: vi.bulk.bollinger_bands(close, "simple_moving_average", 20, 2.0)[2][-1])
    except Exception:
        skipped += 4

    # ---- Trend ----
    try:
        from centaur_technical_indicators import trend_indicators as ti

        _try("ADX_14", lambda: ti.bulk.average_directional_index(high, low, close, "simple_moving_average", 14)[-1])
        _try("PSAR", lambda: ti.bulk.parabolic_time_price_system(high, low, 0.02, 0.02, 0.2)[-1])
    except Exception:
        skipped += 2

    # ---- Other ----
    try:
        from centaur_technical_indicators import other_indicators as oi

        _try("OBV", lambda: oi.bulk.on_balance_volume(close, volume)[-1])
    except Exception:
        skipped += 1

    if skipped:
        results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"centaur — {tk}"
    return results
