"""centaur_technical_indicators — 50+ indicators, Rust backend.

Submodule structure (v0.x):
  - momentum_indicators
  - moving_average
  - volatility_indicators
  - trend_indicators
  - candle_indicators
  - strength_indicators
  - other_indicators
  - correlation_indicators
  - chart_trends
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

    # Moving Averages
    try:
        from centaur_technical_indicators import moving_average as ma
    except ImportError:
        ma = None

    if ma is not None:
        _try("SMA_20", lambda: ma.bulk.simple_moving_average(close, period=20)[-1])
        _try("SMA_50", lambda: ma.bulk.simple_moving_average(close, period=50)[-1])
        _try("EMA_20", lambda: ma.bulk.exponential_moving_average(close, period=20)[-1])
        _try("EMA_50", lambda: ma.bulk.exponential_moving_average(close, period=50)[-1])
        _try("WMA_20", lambda: ma.bulk.weighted_moving_average(close, period=20)[-1])
        _try("HMA_20", lambda: ma.bulk.hull_moving_average(close, period=20)[-1])
        _try("KAMA_10", lambda: ma.bulk.kaufman_adaptive_moving_average(close, period=10)[-1])

    # Momentum
    try:
        from centaur_technical_indicators import momentum_indicators as mi
    except ImportError:
        mi = None

    if mi is not None:
        _try("RSI_14", lambda: mi.bulk.relative_strength_index(close, period=14)[-1])
        _try("Stoch_K", lambda: mi.bulk.stochastic_oscillator(high, low, close, period=14)[-1])
        _try("Williams_R", lambda: mi.bulk.williams_percent_r(high, low, close, period=14)[-1])
        _try("CCI_14", lambda: mi.bulk.commodity_channel_index(high, low, close, period=14)[-1])
        _try("MFI_14", lambda: mi.bulk.money_flow_index(high, low, close, volume, period=14)[-1])
        _try("CMO_14", lambda: mi.bulk.chande_momentum_oscillator(close, period=14)[-1])
        _try("ROC_10", lambda: mi.bulk.rate_of_change(close, period=10)[-1])

    # Volatility
    try:
        from centaur_technical_indicators import volatility_indicators as vi
    except ImportError:
        vi = None

    if vi is not None:
        _try("ATR_14", lambda: vi.bulk.average_true_range(high, low, close, period=14)[-1])
        _try("BBANDS_upper", lambda: vi.bulk.bollinger_bands(close, period=20, std_dev=2.0)[0][-1])
        _try("BBANDS_middle", lambda: vi.bulk.bollinger_bands(close, period=20, std_dev=2.0)[1][-1])
        _try("BBANDS_lower", lambda: vi.bulk.bollinger_bands(close, period=20, std_dev=2.0)[2][-1])

    # Trend
    try:
        from centaur_technical_indicators import trend_indicators as ti
    except ImportError:
        ti = None

    if ti is not None:
        _try("ADX_14", lambda: ti.bulk.average_directional_index(high, low, close, period=14)[-1])
        _try("PSAR", lambda: ti.bulk.parabolic_time_price_system(high, low, af_start=0.02, af_step=0.02, af_max=0.2)[-1])

    # Strength
    try:
        from centaur_technical_indicators import strength_indicators as si
    except ImportError:
        si = None

    if si is not None:
        _try("ADX_strength", lambda: si.bulk.average_directional_index(high, low, close, period=14)[-1])

    # Volume / other
    try:
        from centaur_technical_indicators import other_indicators as oi
    except ImportError:
        oi = None

    if oi is not None:
        _try("OBV", lambda: oi.bulk.on_balance_volume(close, volume)[-1])
        _try("Volume_avg_20", lambda: oi.bulk.volume_moving_average(volume, period=20)[-1])

    if skipped:
        results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"centaur — {tk}"
    return results
