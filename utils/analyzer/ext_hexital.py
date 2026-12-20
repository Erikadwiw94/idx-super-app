"""hexital — zero-dependency incremental TA library.

Keunikan: computes indicators incrementally — append a candle, get the new reading.
Cocok untuk streaming dan backtest bar-by-bar.
"""
import numpy as np
import pandas as pd
import streamlit as st
from hexital.indicators import (
    SMA, EMA, WMA, HMA, RSI, MACD, ATR, ADX,
    BBANDS, STOCH, CCI, MFI, OBV, ROC, TRIX,
    SUPERTREND, VWAP, PSAR, DONCHIAN, KELTNER,
)


HEXITAL_CALLS = [
    ("SMA_20", SMA, 20),
    ("SMA_50", SMA, 50),
    ("EMA_20", EMA, 20),
    ("EMA_50", EMA, 50),
    ("HMA_20", HMA, 20),
    ("RSI_14", RSI, 14),
    ("MACD", MACD, None),
    ("ATR_14", ATR, 14),
    ("ADX_14", ADX, 14),
    ("BBANDS", BBANDS, None),
    ("STOCH", STOCH, None),
    ("CCI_14", CCI, 14),
    ("MFI_14", MFI, 14),
    ("OBV", OBV, None),
    ("ROC_12", ROC, 12),
    ("TRIX_15", TRIX, 15),
    ("SUPERTREND", SUPERTREND, None),
    ("VWAP", VWAP, None),
    ("PSAR", PSAR, None),
    ("DONCHIAN", DONCHIAN, 20),
    ("KELTNER", KELTNER, 20),
]


@st.cache_data(ttl=600, show_spinner=False)
def compute_hexital(tk):
    """Hitung indikator via hexital (incremental)."""
    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    results = {}
    errors = []

    for label, cls, period in HEXITAL_CALLS:
        try:
            if period is not None:
                ind = cls(period=period)
            else:
                ind = cls()
        except Exception as e:
            errors.append(f"{label}: {str(e)[:40]}")
            continue

        # Append candles
        try:
            for i in range(len(df)):
                candle = {
                    "open": float(df["Open"].iloc[i]),
                    "high": float(df["High"].iloc[i]),
                    "low": float(df["Low"].iloc[i]),
                    "close": float(df["Close"].iloc[i]),
                    "volume": float(df["Volume"].iloc[i]),
                }
                ind.append(candle)

            # Ambil nilai terakhir
            if len(ind) > 0:
                v = ind[-1]
                if v is not None and not (isinstance(v, float) and np.isnan(v)):
                    results[f"HEX.{label}"] = float(v)
        except Exception as e:
            errors.append(f"{label}: {str(e)[:40]}")

    if errors:
        results["_errors"] = errors[:15]
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"hexital — {tk}"
    return results
