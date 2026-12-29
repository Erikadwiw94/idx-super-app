"""talipp — incremental TA library.

API benar: EMA(period=N).add(value) — bukan add_input().
Value terakhir via ind[-1] atau list(ind)[-1].
"""
import pandas as pd
import numpy as np
import streamlit as st


def _safe_import():
    try:
        import talipp.indicators as ti
    except ImportError:
        return None
    available = {}
    for name in [
        "SMA", "EMA", "WMA", "HMA", "RSI", "MACD", "ATR", "ADX",
        "BollingerBands", "BB", "OBV", "ROC", "DPO", "Aroon", "CMO",
        "KAMA", "TRIX", "Stoch", "KST", "ATR", "ADX",
    ]:
        cls = getattr(ti, name, None)
        if cls is not None:
            available[name] = cls
    return available


def _last_value(ind):
    """Extract last value from talipp indicator."""
    try:
        # Method 1: __getitem__
        if hasattr(ind, "__getitem__"):
            return float(ind[-1])
    except (IndexError, TypeError):
        pass
    try:
        # Method 2: convert to list
        lst = list(ind)
        if lst and lst[-1] is not None:
            return float(lst[-1])
    except (TypeError, ValueError):
        pass
    return None


@st.cache_data(ttl=600, show_spinner=False)
def compute_talipp(tk):
    classes = _safe_import()
    if not classes:
        return {"_error": "talipp tidak bisa di-import"}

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

    # Simple indicators (float input) — use .add()
    simple_calls = [
        ("SMA_20", "SMA", 20), ("SMA_50", "SMA", 50),
        ("EMA_20", "EMA", 20), ("EMA_50", "EMA", 50),
        ("WMA_20", "WMA", 20), ("HMA_20", "HMA", 20),
        ("RSI_14", "RSI", 14), ("ROC_12", "ROC", 12),
        ("DPO_20", "DPO", 20), ("CMO_14", "CMO", 14),
        ("KAMA_10", "KAMA", 10), ("TRIX_15", "TRIX", 15),
    ]

    for label, cls_name, period in simple_calls:
        cls = classes.get(cls_name)
        if cls is None:
            skipped += 1
            continue
        try:
            ind = cls(period=period)
            for p in close:
                ind.add(p)          # ← FIX: .add() bukan add_input()
            v = _last_value(ind)
            if v is not None:
                results[f"TALIPP.{label}"] = v
            else:
                skipped += 1
        except Exception:
            skipped += 1

    # HLC indicators (OHLCV input) — talipp butuh OHLCV object
    try:
        from talipp.ohlcv import OHLCV
        has_ohlcv = True
    except ImportError:
        has_ohlcv = False

    if has_ohlcv:
        for label, cls_name, period in [
            ("ATR_14", "ATR", 14), ("ADX_14", "ADX", 14),
        ]:
            cls = classes.get(cls_name)
            if cls is None:
                skipped += 1
                continue
            try:
                ind = cls(period=period)
                for i in range(len(close)):
                    ind.add(OHLCV(high[i], low[i], close[i], volume[i]))
                v = _last_value(ind)
                if v is not None:
                    results[f"TALIPP.{label}"] = v
                else:
                    skipped += 1
            except Exception:
                skipped += 1

    # MACD
    if "MACD" in classes:
        try:
            ind = classes["MACD"](12, 26, 9)
            for p in close:
                ind.add(p)
            # MACD returns composite — extract macd/signal/histogram
            lst = list(ind)
            if lst and lst[-1] is not None:
                last = lst[-1]
                for attr, key in [("macd", "MACD"), ("signal", "MACD_Signal"), ("histogram", "MACD_Hist")]:
                    if hasattr(last, attr):
                        val = getattr(last, attr)
                        if val is not None:
                            results[f"TALIPP.{key}"] = float(val)
        except Exception:
            skipped += 1
    else:
        skipped += 1

    # Bollinger
    bb_cls = classes.get("BollingerBands") or classes.get("BB")
    if bb_cls:
        try:
            ind = bb_cls(20, 2)
            for p in close:
                ind.add(p)
            lst = list(ind)
            if lst and lst[-1] is not None:
                last = lst[-1]
                for attr, key in [("central_band", "BB_Middle"),
                                  ("upper_band", "BB_Upper"),
                                  ("lower_band", "BB_Lower")]:
                    if hasattr(last, attr):
                        val = getattr(last, attr)
                        if val is not None:
                            results[f"TALIPP.{key}"] = float(val)
        except Exception:
            skipped += 1
    else:
        skipped += 1

    # OBV
    if "OBV" in classes:
        try:
            ind = classes["OBV"]()
            for i in range(len(close)):
                if has_ohlcv:
                    ind.add(OHLCV(high[i], low[i], close[i], volume[i]))
                else:
                    ind.add(close[i])
            v = _last_value(ind)
            if v is not None:
                results["TALIPP.OBV"] = v
            else:
                skipped += 1
        except Exception:
            skipped += 1
    else:
        skipped += 1

    if skipped:
        results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"talipp — {tk}"
    return results
