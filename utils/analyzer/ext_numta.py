"""numta — pure Python TA-Lib alternative + streaming indicators."""
import pandas as pd
import numpy as np
import streamlit as st

@st.cache_data(ttl=600, show_spinner=False)
def compute_numta(tk):
    """Hitung indikator via numta (streaming-friendly, pure Python)."""
    try:
        import numta
        from numta import streaming
    except ImportError:
        return {"_error": "pip install numta"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    results = {}
    errors = []
    close = df["Close"].values
    high = df["High"].values
    low = df["Low"].values
    volume = df["Volume"].values

    # Coba akses fungsi numta yang umum
    funcs = [
        ("NUMTA.SMA_20", lambda: numta.sma(close, timeperiod=20)),
        ("NUMTA.EMA_20", lambda: numta.ema(close, timeperiod=20)),
        ("NUMTA.RSI_14", lambda: numta.rsi(close, timeperiod=14)),
        ("NUMTA.MACD", lambda: numta.macd(close, fastperiod=12, slowperiod=26, signalperiod=9)),
        ("NUMTA.ATR_14", lambda: numta.atr(high, low, close, timeperiod=14)),
        ("NUMTA.ADX_14", lambda: numta.adx(high, low, close, timeperiod=14)),
        ("NUMTA.BBANDS", lambda: numta.bbands(close, timeperiod=20, nbdevup=2, nbdevdn=2)),
        ("NUMTA.STOCH", lambda: numta.stoch(high, low, close, fastk_period=14, slowk_period=3, slowd_period=3)),
        ("NUMTA.CCI_14", lambda: numta.cci(high, low, close, timeperiod=14)),
        ("NUMTA.MFI_14", lambda: numta.mfi(high, low, close, volume, timeperiod=14)),
    ]

    for name, fn in funcs:
        try:
            res = fn()
            if isinstance(res, tuple):
                for i, r in enumerate(res):
                    if r is not None and len(r) > 0:
                        v = r[-1]
                        results[f"{name}.{i}"] = None if pd.isna(v) else float(v)
            elif res is not None and len(res) > 0:
                v = res[-1] if isinstance(res, (list, np.ndarray)) else res
                results[name] = None if pd.isna(v) else float(v)
        except Exception as e:
            errors.append(f"{name}: {str(e)[:50]}")

    # Streaming API — contoh untuk bar terakhir
    try:
        sma_stream = streaming.StreamingSMA(20)
        for p in close:
            sma_stream.update(p)
        results["NUMTA.Streaming_SMA_20"] = float(sma_stream.value) if sma_stream.value else None

        rsi_stream = streaming.StreamingRSI(14)
        for p in close:
            rsi_stream.update(p)
        results["NUMTA.Streaming_RSI_14"] = float(rsi_stream.value) if rsi_stream.value else None
    except Exception as e:
        errors.append(f"Streaming: {str(e)[:50]}")

    if errors:
        results["_errors"] = errors[:15]
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"numta — {tk}"
    return results
