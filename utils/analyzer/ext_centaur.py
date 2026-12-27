"""centaur_technical_indicators — 50+ fully configurable indicators, Rust-backed.

API structure: each submodule has `.single` (scalar) and `.bulk` (vector).
All inputs are Python List[float].

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import numpy as np
import pandas as pd
import streamlit as st


@st.cache_data(ttl=600, show_spinner=False)
def compute_centaur(tk):
    try:
        from centaur_technical_indicators import (
            standard_indicators as si,
            momentum_indicators as mi,
            moving_average as ma,
            volatility_indicators as vi,
            other_indicators as oi,
            candle_indicators as ci,
            trend_indicators as ti,
        )
    except ImportError:
        return {"_error": "pip install centaur-technical-indicators"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    close = df["Close"].astype(float).tolist()
    high = df["High"].astype(float).tolist()
    low = df["Low"].astype(float).tolist()
    vol = df["Volume"].astype(float).tolist()

    results = {}
    skipped = 0

    def _try(label, fn):
        nonlocal skipped
        try:
            val = fn()
            if val is not None:
                results[f"CENTAUR.{label}"] = float(val)
        except Exception:
            skipped += 1

    # ---- Standard Indicators ----
    _try("RSI_Std", lambda: si.bulk.rsi(close)[-1])
    _try("SMA_Std", lambda: si.single.simple_moving_average(close[-20:]))
    _try("EMA_Std", lambda: si.single.exponential_moving_average(close[-20:]))

    try:
        macd_vals = si.bulk.macd(close)
        if len(macd_vals) == 3:
            results["CENTAUR.MACD.Line"] = float(macd_vals[0][-1])
            results["CENTAUR.MACD.Signal"] = float(macd_vals[1][-1])
            results["CENTAUR.MACD.Hist"] = float(macd_vals[2][-1])
    except Exception:
        skipped += 1

    try:
        bb = si.bulk.bollinger_bands(close)
        if isinstance(bb, (list, tuple)) and len(bb) == 3:
            results["CENTAUR.BB.Lower"] = float(bb[0][-1])
            results["CENTAUR.BB.Middle"] = float(bb[1][-1])
            results["CENTAUR.BB.Upper"] = float(bb[2][-1])
    except Exception:
        skipped += 1

    # ---- Momentum ----
    _try("RSI_14", lambda: mi.bulk.relative_strength_index(
        close, constant_model_type="simple_moving_average", period=14)[-1])
    _try("Stoch", lambda: mi.single.stochastic_oscillator(close[-14:]))
    _try("Williams_R", lambda: mi.single.williams_r(high, low, close))
    _try("MFI", lambda: mi.single.money_flow_index(close, vol))
    _try("CMO_10", lambda: mi.bulk.chande_momentum_oscillator(close, period=10)[-1])

    # ---- Moving Average ----
    _try("SMA_20", lambda: ma.bulk.moving_average(
        close, moving_average_type="simple", period=20)[-1])
    _try("EMA_20", lambda: ma.bulk.moving_average(
        close, moving_average_type="exponential", period=20)[-1])
    _try("McGinley_10", lambda: ma.bulk.mcginley_dynamic(
        close, previous_mcginley_dynamic=0.0, period=10)[-1])

    # ---- Volatility ----
    _try("Ulcer_14", lambda: vi.bulk.ulcer_index(close, period=14)[-1])
    _try("VolSystem", lambda: vi.bulk.volatility_system(
        high, low, close, period=14, constant_multiplier=2.0,
        constant_model_type="exponential_moving_average")[-1])

    # ---- Other ----
    _try("TrueRange", lambda: oi.bulk.true_range(close, high, low)[-1])
    _try("ATR_14", lambda: oi.bulk.average_true_range(
        high, low, close, constant_model_type="simple_moving_average", period=14)[-1])
    _try("IBS", lambda: oi.single.internal_bar_strength(
        high[-1], low[-1], close[-1]))

    # ---- Candle ----
    _try("Supertrend", lambda: ci.single.supertrend(
        high, low, close, constant_model_type="simple_moving_average", multiplier=3))

    try:
        dc = ci.bulk.donchian_channels(high, low, period=20)
        if isinstance(dc, (list, tuple)):
            if len(dc) == 3:
                results["CENTAUR.Donchian.Upper"] = float(dc[0][-1])
                results["CENTAUR.Donchian.Middle"] = float(dc[1][-1])
                results["CENTAUR.Donchian.Lower"] = float(dc[2][-1])
            elif len(dc) == 2:
                results["CENTAUR.Donchian.Upper"] = float(dc[0][-1])
                results["CENTAUR.Donchian.Lower"] = float(dc[1][-1])
    except Exception:
        skipped += 1

    try:
        kc = ci.single.keltner_channels(
            high, low, close, multiplier=2,
            constant_model_type="simple_moving_average",
            atr_constant_model_type="simple_moving_average")
        if isinstance(kc, (list, tuple)) and len(kc) >= 3:
            results["CENTAUR.Keltner.Upper"] = float(kc[0])
            results["CENTAUR.Keltner.Middle"] = float(kc[1])
            results["CENTAUR.Keltner.Lower"] = float(kc[2])
    except Exception:
        skipped += 1

    # ---- Trend ----
    try:
        aroon_up = ti.bulk.aroon_up(high, period=14)
        aroon_down = ti.bulk.aroon_down(low, period=14)
        aroon_osc = ti.bulk.aroon_oscillator(aroon_up, aroon_down)
        results["CENTAUR.Aroon_Up"] = float(aroon_up[-1])
        results["CENTAUR.Aroon_Down"] = float(aroon_down[-1])
        results["CENTAUR.Aroon_Osc"] = float(aroon_osc[-1])
    except Exception:
        skipped += 1

    try:
        psar = ti.bulk.parabolic_time_price_system(
            high, low, af_start=0.02, af_step=0.02, af_max=0.2,
            position="long", previous_sar=0)
        results["CENTAUR.PSAR"] = float(psar[-1])
    except Exception:
        skipped += 1

    try:
        tsi = ti.bulk.true_strength_index(
            close, first_constant_model="simple_moving_average",
            second_constant_model="simple_moving_average",
            first_period=25, second_period=13)
        results["CENTAUR.TSI"] = float(tsi[-1])
    except Exception:
        skipped += 1

    try:
        dms = ti.bulk.directional_movement_system(
            high, low, close, period=14, constant_model_type="simple_moving_average")
        if isinstance(dms, (list, tuple)) and len(dms) >= 2:
            results["CENTAUR.DMS.PlusDI"] = float(dms[0][-1])
            results["CENTAUR.DMS.MinusDI"] = float(dms[1][-1])
    except Exception:
        skipped += 1

    if skipped:
        results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"centaur — {tk}"
    return results
