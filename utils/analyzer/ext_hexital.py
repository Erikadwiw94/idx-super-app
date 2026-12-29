"""hexital — incremental TA library.

API benar (dari PyPI docs):
  candles = Candle.from_dicts(my_candles)
  ema = EMA(candles=candles, period=3)
  ema.calculate()
  value = ema.reading()      ← bukan ema[-1]
"""
import numpy as np
import pandas as pd
import streamlit as st


def _safe_import():
    try:
        from hexital import (
            SMA, EMA, WMA, HMA, RSI, MACD, ATR, ADX,
            BollingerBands, OBV, ROC, DPO, Aroon, CMO, Candle,
        )
        return {
            "SMA": SMA, "EMA": EMA, "WMA": WMA, "HMA": HMA,
            "RSI": RSI, "MACD": MACD, "ATR": ATR, "ADX": ADX,
            "BollingerBands": BollingerBands, "OBV": OBV,
            "ROC": ROC, "DPO": DPO, "Aroon": Aroon, "CMO": CMO,
            "Candle": Candle,
        }
    except ImportError:
        try:
            from hexital import SMA, EMA, RSI, MACD, ATR, Candle
            return {"SMA": SMA, "EMA": EMA, "RSI": RSI, "MACD": MACD,
                    "ATR": ATR, "Candle": Candle}
        except ImportError:
            return None


def _get_reading(indicator):
    """Extract value via .calculate() then .reading()."""
    try:
        indicator.calculate()
    except Exception:
        pass
    try:
        reading = indicator.reading()
        return reading
    except Exception:
        return None


def _reading_to_floats(label, reading):
    """Convert reading (scalar/dict/tuple) → list of (key, float)."""
    out = []
    if reading is None:
        return out
    if isinstance(reading, (int, float, np.number)):
        try:
            out.append((label, float(reading)))
        except (TypeError, ValueError):
            pass
    elif isinstance(reading, dict):
        for k, v in reading.items():
            if v is not None and not isinstance(v, (dict, list)):
                try:
                    out.append((f"{label}.{k}", float(v)))
                except (TypeError, ValueError):
                    pass
    elif isinstance(reading, (tuple, list)):
        for i, item in enumerate(reading):
            if isinstance(item, (int, float, np.number)):
                try:
                    out.append((f"{label}.{i}", float(item)))
                except (TypeError, ValueError):
                    pass
    return out


@st.cache_data(ttl=600, show_spinner=False)
def compute_hexital(tk):
    classes = _safe_import()
    if not classes:
        return {"_error": "pip install hexital"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    # Build candle dicts — lowercase keys
    candle_dicts = []
    for i in range(len(df)):
        candle_dicts.append({
            "open": float(df["Open"].iloc[i]),
            "high": float(df["High"].iloc[i]),
            "low": float(df["Low"].iloc[i]),
            "close": float(df["Close"].iloc[i]),
            "volume": float(df["Volume"].iloc[i]),
        })

    Candle = classes.get("Candle")
    try:
        candles = Candle.from_dicts(candle_dicts)
    except Exception as e:
        return {"_error": f"Candle.from_dicts: {str(e)[:80]}"}

    results = {}
    skipped = 0

    # Simple indicators
    simple_calls = [
        ("SMA_20", "SMA", 20), ("SMA_50", "SMA", 50),
        ("EMA_20", "EMA", 20), ("EMA_50", "EMA", 50),
        ("WMA_20", "WMA", 20), ("HMA_20", "HMA", 20),
        ("RSI_14", "RSI", 14), ("ROC_12", "ROC", 12),
        ("DPO_20", "DPO", 20), ("CMO_14", "CMO", 14),
        ("ATR_14", "ATR", 14), ("ADX_14", "ADX", 14),
    ]

    for label, cls_name, period in simple_calls:
        cls = classes.get(cls_name)
        if cls is None:
            skipped += 1
            continue
        try:
            ind = cls(candles=candles, period=period)
            reading = _get_reading(ind)
            items = _reading_to_floats(label, reading)
            if items:
                for key, val in items:
                    results[f"HEX.{key}"] = val
            else:
                skipped += 1
        except Exception:
            skipped += 1

    # Multi-output: MACD, BollingerBands
    for label, cls_name in [("MACD", "MACD"), ("BBANDS", "BollingerBands")]:
        cls = classes.get(cls_name)
        if cls is None:
            skipped += 1
            continue
        try:
            ind = cls(candles=candles)
            reading = _get_reading(ind)
            items = _reading_to_floats(label, reading)
            if items:
                for key, val in items:
                    results[f"HEX.{key}"] = val
            else:
                skipped += 1
        except Exception:
            skipped += 1

    # OBV
    if "OBV" in classes:
        try:
            ind = classes["OBV"](candles=candles)
            reading = _get_reading(ind)
            items = _reading_to_floats("OBV", reading)
            if items:
                for key, val in items:
                    results[f"HEX.{key}"] = val
            else:
                skipped += 1
        except Exception:
            skipped += 1
    else:
        skipped += 1

    if skipped:
        results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"hexital — {tk}"
    return results
