"""stock-indicators — Skender's mature indicator library, wide coverage."""
import numpy as np
import pandas as pd
import streamlit as st


def _last(result_list):
    try:
        if result_list is None or len(result_list) == 0:
            return None
        v = result_list[-1].value
        return None if v is None or (isinstance(v, float) and np.isnan(v)) else float(v)
    except Exception:
        return None


@st.cache_data(ttl=600, show_spinner=False)
def compute_stockindicators(tk):
    try:
        from stock_indicators import indicators
        from stock_indicators.quotes import Quote
    except ImportError:
        return {"_error": "pip install stock-indicators"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    # Build Quote objects
    quotes = []
    for dt, row in df.iterrows():
        try:
            quotes.append(Quote(
                date=pd.Timestamp(dt),
                open=float(row["Open"]),
                high=float(row["High"]),
                low=float(row["Low"]),
                close=float(row["Close"]),
                volume=float(row["Volume"]),
            ))
        except Exception:
            continue

    if len(quotes) < 30:
        return {"_error": "Quotes build gagal"}

    results = {}
    skipped = 0

    calls = [
        ("get_sma", lambda: indicators.get_sma(quotes, 20), "SMA_20"),
        ("get_sma", lambda: indicators.get_sma(quotes, 50), "SMA_50"),
        ("get_ema", lambda: indicators.get_ema(quotes, 20), "EMA_20"),
        ("get_ema", lambda: indicators.get_ema(quotes, 50), "EMA_50"),
        ("get_rsi", lambda: indicators.get_rsi(quotes, 14), "RSI_14"),
        ("get_macd", lambda: indicators.get_macd(quotes), "MACD"),
        ("get_stoch", lambda: indicators.get_stoch(quotes), "STOCH"),
        ("get_adx", lambda: indicators.get_adx(quotes, 14), "ADX_14"),
        ("get_atr", lambda: indicators.get_atr(quotes, 14), "ATR_14"),
        ("get_bollinger_bands", lambda: indicators.get_bollinger_bands(quotes, 20), "BB"),
        ("get_obv", lambda: indicators.get_obv(quotes), "OBV"),
        ("get_cci", lambda: indicators.get_cci(quotes, 14), "CCI_14"),
        ("get_mfi", lambda: indicators.get_mfi(quotes, 14), "MFI_14"),
        ("get_williams_r", lambda: indicators.get_williams_r(quotes, 14), "WILLR_14"),
        ("get_parabolic_sar", lambda: indicators.get_parabolic_sar(quotes), "PSAR"),
    ]

    for fname, fn, label in calls:
        try:
            res = fn()
            if res is None:
                skipped += 1
                continue
            # Some return tuple of lists (MACD, Stoch, BB)
            if isinstance(res, tuple):
                for i, item in enumerate(res):
                    v = _last(item)
                    if v is not None:
                        results[f"SKENDER.{label}.{i}"] = v
            else:
                v = _last(res)
                if v is not None:
                    results[f"SKENDER.{label}"] = v
        except Exception:
            skipped += 1

    if skipped:
        results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"stock-indicators — {tk}"
    return results
