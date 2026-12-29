"""hexital — incremental TA library."""
import numpy as np
import pandas as pd
import streamlit as st


def _safe_import():
    """Dynamic import — skip yang tidak ada."""
    try:
        from hexital.indicators import (
            SMA, EMA, WMA, HMA, RSI, MACD, ATR, ADX,
            BollingerBands, OBV, ROC, DPO, Aroon, CMO,
        )
    except ImportError:
        # Fallback — try minimal set
        try:
            from hexital.indicators import SMA, EMA, RSI, MACD, ATR
            return {
                "SMA": SMA, "EMA": EMA, "RSI": RSI,
                "MACD": MACD, "ATR": ATR,
            }
        except ImportError:
            return None

    return {
        "SMA": SMA, "EMA": EMA, "WMA": WMA, "HMA": HMA,
        "RSI": RSI, "MACD": MACD, "ATR": ATR, "ADX": ADX,
        "BollingerBands": BollingerBands, "OBV": OBV,
        "ROC": ROC, "DPO": DPO, "Aroon": Aroon, "CMO": CMO,
    }


@st.cache_data(ttl=600, show_spinner=False)
def compute_hexital(tk):
    """Hitung indikator via hexital (incremental)."""
    classes = _safe_import()
    if not classes:
        return {"_error": "pip install hexital"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    results = {}
    skipped = 0

    # Build candle dicts
    candles = []
    for i in range(len(df)):
        candles.append({
            "open": float(df["Open"].iloc[i]),
            "high": float(df["High"].iloc[i]),
            "low": float(df["Low"].iloc[i]),
            "close": float(df["Close"].iloc[i]),
            "volume": float(df["Volume"].iloc[i]),
        })

    def _try(label, cls_name, period=None):
        nonlocal skipped
        cls = classes.get(cls_name)
        if cls is None:
            skipped += 1
            return
        try:
            if period is not None:
                ind = cls(period=period)
            else:
                ind = cls()
            for c in candles:
                ind.append(c)
            v = ind[-1] if len(ind) > 0 else None
            if v is not None and not (isinstance(v, float) and np.isnan(v)):
                try:
                    results[f"HEX.{label}"] = float(v)
                except (TypeError, ValueError):
                    skipped += 1
            else:
                skipped += 1
        except Exception:
            skipped += 1

    # Simple indicators
    for label, cls_name, period in [
        ("SMA_20", "SMA", 20), ("SMA_50", "SMA", 50),
        ("EMA_20", "EMA", 20), ("EMA_50", "EMA", 50),
        ("WMA_20", "WMA", 20), ("HMA_20", "HMA", 20),
        ("RSI_14", "RSI", 14), ("ROC_12", "ROC", 12),
        ("DPO_20", "DPO", 20), ("CMO_14", "CMO", 14),
        ("ATR_14", "ATR", 14), ("ADX_14", "ADX", 14),
    ]:
        _try(label, cls_name, period)

    # Multi-output
    for label, cls_name in [
        ("MACD", "MACD"),
        ("BollingerBands", "BollingerBands"),
    ]:
        cls = classes.get(cls_name)
        if cls is None:
            skipped += 1
            continue
        try:
            ind = cls()
            for c in candles:
                ind.append(c)
            v = ind[-1] if len(ind) > 0 else None
            if v is not None:
                # v could be tuple or object
                if isinstance(v, (tuple, list)):
                    for i, item in enumerate(v):
                        if item is not None:
                            try:
                                results[f"HEX.{label}.{i}"] = float(item)
                            except (TypeError, ValueError):
                                pass
                else:
                    try:
                        results[f"HEX.{label}"] = float(v)
                    except (TypeError, ValueError):
                        skipped += 1
            else:
                skipped += 1
        except Exception:
            skipped += 1

    # OBV
    if "OBV" in classes:
        try:
            ind = classes["OBV"]()
            for c in candles:
                ind.append(c)
            v = ind[-1] if len(ind) > 0 else None
            if v is not None:
                results["HEX.OBV"] = float(v)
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
