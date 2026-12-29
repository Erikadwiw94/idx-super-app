"""stock-indicators — Skender's mature indicator library.

Result objects have indicator-specific attrs (.sma, .rsi, .macd, etc.)
NOT generic .value — handled by dynamic _last().
"""
import numpy as np
import pandas as pd
import streamlit as st


def _last(result_list, preferred_attr=None):
    """Extract last numeric value from Result list.

    Result objects have indicator-specific attrs (.sma, .rsi, .macd).
    Try preferred_attr first, then common attrs, then any numeric attr.
    """
    try:
        if result_list is None or len(result_list) == 0:
            return None
        result = result_list[-1]

        # Try preferred attr first
        attrs_to_try = []
        if preferred_attr:
            attrs_to_try.append(preferred_attr)
        # Common attrs across indicators
        attrs_to_try.extend([
            "value", "sma", "ema", "wma", "rsi", "macd", "signal",
            "histogram", "atr", "adx", "cci", "mfi", "obv", "psar",
            "stoch_k", "stoch_d", "upper_band", "lower_band", "center_line",
            "williams_r", "ultimate", "mfi_result",
        ])
        for attr in attrs_to_try:
            if hasattr(result, attr):
                v = getattr(result, attr)
                if v is not None:
                    try:
                        fv = float(v)
                        if not np.isnan(fv):
                            return fv
                    except (TypeError, ValueError):
                        continue

        # Fallback: any numeric attribute
        if hasattr(result, "__dict__"):
            for k, v in result.__dict__.items():
                if k.startswith("_") or v is None:
                    continue
                try:
                    fv = float(v)
                    if not np.isnan(fv):
                        return fv
                except (TypeError, ValueError):
                    continue
        return None
    except Exception:
        return None


@st.cache_data(ttl=600, show_spinner=False)
def compute_stockindicators(tk):
    try:
        from stock_indicators import indicators
        from stock_indicators import Quote
    except ImportError:
        return {"_error": "pip install stock-indicators"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    # Build Quote objects (strip tz on dates)
    quotes = []
    for dt, row in df.iterrows():
        try:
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
        except Exception:
            continue

    if len(quotes) < 30:
        return {"_error": f"Quotes build gagal ({len(quotes)} items)"}

    results = {}
    skipped = 0

    # (label, call, preferred_attr)
    calls = [
        ("SMA_20", lambda: indicators.get_sma(quotes, 20), "sma"),
        ("SMA_50", lambda: indicators.get_sma(quotes, 50), "sma"),
        ("EMA_20", lambda: indicators.get_ema(quotes, 20), "ema"),
        ("EMA_50", lambda: indicators.get_ema(quotes, 50), "ema"),
        ("WMA_20", lambda: indicators.get_wma(quotes, 20), "wma"),
        ("RSI_14", lambda: indicators.get_rsi(quotes, 14), "rsi"),
        ("RSI_21", lambda: indicators.get_rsi(quotes, 21), "rsi"),
        ("MACD", lambda: indicators.get_macd(quotes), "macd"),
        ("STOCH", lambda: indicators.get_stoch(quotes), "stoch_k"),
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
            if res is None:
                skipped += 1
                continue
            # Multiple attrs in result — try to extract each
            if isinstance(res, (tuple, list)):
                for i, item in enumerate(res):
                    v = _last(item, attr)
                    if v is not None:
                        results[f"SKENDER.{label}.{i}"] = v
            else:
                v = _last(res, attr)
                if v is not None:
                    results[f"SKENDER.{label}"] = v
                else:
                    skipped += 1
        except Exception:
            skipped += 1

    if skipped:
        results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"stock-indicators — {tk}"
    return results
