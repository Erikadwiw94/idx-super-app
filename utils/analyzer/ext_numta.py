"""numta — pure Python TA alternative + streaming API.

numta adalah TA-Lib alternative yang tidak butuh C library.
Juga punya streaming API (StreamingSMA, StreamingRSI, dll) untuk update per-bar.

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import pandas as pd
import numpy as np
import streamlit as st


@st.cache_data(ttl=600, show_spinner=False)
def compute_numta(tk):
    """Hitung indikator via numta. Pure Python, no C dependencies."""
    try:
        import numta
    except ImportError:
        return {"_error": "pip install numta"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    results = {}
    errors = []

    close = df["Close"].astype(float).to_numpy()
    high = df["High"].astype(float).to_numpy()
    low = df["Low"].astype(float).to_numpy()
    volume = df["Volume"].astype(float).to_numpy()

    def _last(arr):
        try:
            if isinstance(arr, tuple):
                return [_last(x) for x in arr]
            if hasattr(arr, "iloc"):
                v = arr.iloc[-1]
            elif hasattr(arr, "__len__") and len(arr) > 0:
                v = arr[-1]
            else:
                v = arr
            return None if pd.isna(v) else float(v)
        except Exception:
            return None

    funcs = [
        ("NUMTA.SMA_20", lambda: numta.sma(close, timeperiod=20)),
        ("NUMTA.SMA_50", lambda: numta.sma(close, timeperiod=50)),
        ("NUMTA.SMA_200", lambda: numta.sma(close, timeperiod=200)),
        ("NUMTA.EMA_20", lambda: numta.ema(close, timeperiod=20)),
        ("NUMTA.EMA_50", lambda: numta.ema(close, timeperiod=50)),
        ("NUMTA.WMA_20", lambda: numta.wma(close, timeperiod=20)),
        ("NUMTA.RSI_14", lambda: numta.rsi(close, timeperiod=14)),
        ("NUMTA.MACD", lambda: numta.macd(close, fastperiod=12, slowperiod=26, signalperiod=9)),
        ("NUMTA.ATR_14", lambda: numta.atr(high, low, close, timeperiod=14)),
        ("NUMTA.ADX_14", lambda: numta.adx(high, low, close, timeperiod=14)),
        ("NUMTA.BBANDS", lambda: numta.bbands(close, timeperiod=20, nbdevup=2, nbdevdn=2)),
        ("NUMTA.STOCH", lambda: numta.stoch(high, low, close, fastk_period=14, slowk_period=3, slowd_period=3)),
        ("NUMTA.CCI_14", lambda: numta.cci(high, low, close, timeperiod=14)),
        ("NUMTA.MFI_14", lambda: numta.mfi(high, low, close, volume, timeperiod=14)),
        ("NUMTA.ROC_10", lambda: numta.roc(close, timeperiod=10)),
        ("NUMTA.OBV", lambda: numta.obv(close, volume)),
        ("NUMTA.WILLR_14", lambda: numta.willr(high, low, close, timeperiod=14)),
        ("NUMTA.ADOSC", lambda: numta.adosc(high, low, close, volume)),
        ("NUMTA.AROON", lambda: numta.aroon(high, low, timeperiod=14)),
    ]

    for name, fn in funcs:
        try:
            res = fn()
            if isinstance(res, tuple):
                for i, r in enumerate(res):
                    results[f"{name}.{i}"] = _last(r)
            else:
                results[name] = _last(res)
        except Exception as e:
            errors.append(f"{name}: {str(e)[:60]}")

    # Streaming API — sanity check untuk bar terakhir
    try:
        from numta.streaming import StreamingSMA, StreamingRSI
        sma_s = StreamingSMA(20)
        rsi_s = StreamingRSI(14)
        for p in close:
            sma_s.update(p)
            rsi_s.update(p)
        results["NUMTA.Streaming_SMA_20"] = float(sma_s.value) if sma_s.value else None
        results["NUMTA.Streaming_RSI_14"] = float(rsi_s.value) if rsi_s.value else None
    except Exception as e:
        errors.append(f"Streaming: {str(e)[:60]}")

    if errors:
        results["_errors"] = errors[:20]
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"numta — {tk}"
    return results
