"""stock-indicators — Skender's mature library (direct extraction)."""
import numpy as np
import pandas as pd
import streamlit as st


@st.cache_data(ttl=600, show_spinner=False)
def compute_stockindicators(tk):
    try:
        from stock_indicators import indicators, Quote
    except ImportError:
        return {"_error": "pip install stock-indicators"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    # Build Quotes
    quotes = []
    for dt, row in df.iterrows():
        ts = pd.Timestamp(dt)
        if ts.tz is not None:
            ts = ts.tz_localize(None)
        quotes.append(Quote(
            date=ts,
            open=float(row["Open"]),
            high=float(row["High"]),
            low=float(row["Low"]),
            close=float(row["Close"]),
            volume=float(row["Volume"]),
        ))

    if len(quotes) < 30:
        return {"_error": f"Quotes build gagal ({len(quotes)})"}

    results = {}
    skipped = 0
    debug = []

    calls = [
        ("SMA_20", lambda: indicators.get_sma(quotes, 20), "sma"),
        ("SMA_50", lambda: indicators.get_sma(quotes, 50), "sma"),
        ("EMA_20", lambda: indicators.get_ema(quotes, 20), "ema"),
        ("EMA_50", lambda: indicators.get_ema(quotes, 50), "ema"),
        ("WMA_20", lambda: indicators.get_wma(quotes, 20), "wma"),
        ("RSI_14", lambda: indicators.get_rsi(quotes, 14), "rsi"),
        ("RSI_21", lambda: indicators.get_rsi(quotes, 21), "rsi"),
        ("MACD", lambda: indicators.get_macd(quotes), "macd"),
        ("STOCH", lambda: indicators.get_stoch(quotes), "k"),
        ("ADX_14", lambda: indicators.get_adx(quotes, 14), "adx"),
        ("ATR_14", lambda: indicators.get_atr(quotes, 14), "atr"),
        ("BB_20", lambda: indicators.get_bollinger_bands(quotes, 20), "upper_band"),
        ("OBV", lambda: indicators.get_obv(quotes), "obv"),
        ("CCI_14", lambda: indicators.get_cci(quotes, 14), "cci"),
        ("MFI_14", lambda: indicators.get_mfi(quotes, 14), "mfi"),
        ("WILLR_14", lambda: indicators.get_williams_r(quotes, 14), "williams_r"),
        ("PSAR", lambda: indicators.get_parabolic_sar(quotes), "sar"),
    ]

    for label, fn, attr in calls:
        try:
            res = fn()
            if not res or len(res) == 0:
                skipped += 1
                continue

            last = res[-1]

            # Direct attr access
            v = None
            if hasattr(last, attr):
                v = getattr(last, attr)
            elif hasattr(last, "value"):
                v = getattr(last, "value")

            if v is not None:
                try:
                    fv = float(v)
                    if not np.isnan(fv):
                        results[f"SKENDER.{label}"] = fv
                    else:
                        skipped += 1
                except (TypeError, ValueError):
                    skipped += 1
                    debug.append(f"{label}: {type(v).__name__} {str(v)[:30]}")
            else:
                skipped += 1
                debug.append(f"{label}: attr '{attr}' missing; attrs={[a for a in dir(last) if not a.startswith('_')][:5]}")
        except Exception as e:
            skipped += 1
            debug.append(f"{label}: {type(e).__name__}: {str(e)[:50]}")

    if skipped:
        results["_skipped"] = skipped
    if debug:
        results["_debug"] = debug[:10]
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"stock-indicators — {tk}"
    return results
