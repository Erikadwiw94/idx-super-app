"""sortefi-ta — 124 indicators + 61 candlestick patterns + chart patterns."""
import numpy as np
import pandas as pd
import streamlit as st


@st.cache_data(ttl=600, show_spinner=False)
def compute_sortefi(tk):
    try:
        import sortefi_ta as ta
    except ImportError:
        return {"_error": "pip install sortefi-ta"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    # sortefi expects lowercase OHLCV, oldest first
    d = df.copy()
    d.columns = [str(c).lower() for c in d.columns]

    results = {}
    skipped = 0

    # 指标调用：calc_<name>(df, **kwargs) -> dict of arrays
    ind_calls = [
        ("calc_rsi", {"period": 14}, "RSI_14", "rsi"),
        ("calc_macd", {}, "MACD", None),
        ("calc_sma", {"period": 20}, "SMA_20", "sma"),
        ("calc_ema", {"period": 20}, "EMA_20", "ema"),
        ("calc_atr", {"period": 14}, "ATR_14", "atr"),
        ("calc_adx", {"period": 14}, "ADX_14", "adx"),
        ("calc_cci", {"period": 14}, "CCI_14", "cci"),
        ("calc_mfi", {"period": 14}, "MFI_14", "mfi"),
        ("calc_williams_r", {"period": 14}, "WILLR_14", "williams_r"),
        ("calc_stochrsi", {"period": 14}, "STOCHRSI_14", "stochrsi"),
        ("calc_trix", {"period": 15}, "TRIX_15", "trix"),
        ("calc_ultimate_oscillator", {}, "UO", None),
        ("calc_hurst", {}, "HURST", "hurst"),
        ("calc_vpci", {}, "VPCI", "vpci"),
    ]

    for fname, kwargs, label, key in ind_calls:
        try:
            fn = getattr(ta, fname, None)
            if fn is None:
                skipped += 1
                continue
            out = fn(d, **kwargs) if kwargs else fn(d)
            if not isinstance(out, dict):
                skipped += 1
                continue
            for k, arr in out.items():
                if arr is None or len(arr) == 0:
                    continue
                v = arr[-1]
                if pd.notna(v):
                    results[f"SORTEFI.{label}.{k}"] = float(v)
        except Exception:
            skipped += 1

    # K 线形态
    try:
        pats = ta.calc_candlestick_patterns(
            d, ["hammer", "bullish_engulfing", "bearish_engulfing",
                "doji", "shooting_star", "hanging_man"]
        )
        if isinstance(pats, dict):
            for name, arr in pats.items():
                if arr is not None and len(arr) > 0 and arr[-1] == 1.0:
                    results[f"SORTEFI.PATTERN.{name}"] = True
    except Exception:
        skipped += 1

    if skipped:
        results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"sortefi-ta — {tk}"
    return results
