"""TA-Box — 150+ indikator, pure Python TA-Lib replacement (Cython accelerated)."""
import numpy as np
import streamlit as st


@st.cache_data(ttl=600, show_spinner=False)
def compute_tabox(tk):
    try:
        import tabox as ta
    except ImportError:
        return {"_error": "pip install TA-Box"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    close = df["Close"].astype(float).to_numpy()
    high = df["High"].astype(float).to_numpy()
    low = df["Low"].astype(float).to_numpy()
    volume = df["Volume"].astype(float).to_numpy()

    results = {}
    skipped = 0

    def _try(label, fn):
        nonlocal skipped
        try:
            val = fn()
            if val is not None and len(val) > 0 and not np.isnan(val[-1]):
                results[f"TABOX.{label}"] = float(val[-1])
            else:
                skipped += 1
        except Exception:
            skipped += 1

    # Overlap / MA
    _try("SMA_20", lambda: ta.SMA(close, timeperiod=20))
    _try("SMA_50", lambda: ta.SMA(close, timeperiod=50))
    _try("EMA_20", lambda: ta.EMA(close, timeperiod=20))
    _try("EMA_50", lambda: ta.EMA(close, timeperiod=50))
    _try("WMA_20", lambda: ta.WMA(close, timeperiod=20))
    _try("DEMA_20", lambda: ta.DEMA(close, timeperiod=20))
    _try("TEMA_20", lambda: ta.TEMA(close, timeperiod=20))
    _try("KAMA_10", lambda: ta.KAMA(close, timeperiod=10))
    _try("T3_5", lambda: ta.T3(close, timeperiod=5))
    _try("TRIMA_20", lambda: ta.TRIMA(close, timeperiod=20))

    # Momentum
    _try("RSI_14", lambda: ta.RSI(close, timeperiod=14))
    _try("RSI_21", lambda: ta.RSI(close, timeperiod=21))
    _try("CCI_14", lambda: ta.CCI(high, low, close, timeperiod=14))
    _try("CMO_14", lambda: ta.CMO(close, timeperiod=14))
    _try("MFI_14", lambda: ta.MFI(high, low, close, volume, timeperiod=14))
    _try("ROC_10", lambda: ta.ROC(close, timeperiod=10))
    _try("MOM_10", lambda: ta.MOM(close, timeperiod=10))
    _try("WILLR_14", lambda: ta.WILLR(high, low, close, timeperiod=14))
    _try("TRIX_15", lambda: ta.TRIX(close, timeperiod=15))
    _try("ULTOSC", lambda: ta.ULTOSC(high, low, close))

    # Volatility
    _try("ATR_14", lambda: ta.ATR(high, low, close, timeperiod=14))
    _try("NATR_14", lambda: ta.NATR(high, low, close, timeperiod=14))

    # Trend
    _try("ADX_14", lambda: ta.ADX(high, low, close, timeperiod=14))
    _try("ADXR_14", lambda: ta.ADXR(high, low, close, timeperiod=14))
    _try("AROONOSC_14", lambda: ta.AROONOSC(high, low, timeperiod=14))
    _try("DX_14", lambda: ta.DX(high, low, close, timeperiod=14))
    _try("SAR", lambda: ta.SAR(high, low, acceleration=0.02, maximum=0.2))

    # Volume
    _try("OBV", lambda: ta.OBV(close, volume))
    _try("AD", lambda: ta.AD(high, low, close, volume))
    _try("ADOSC", lambda: ta.ADOSC(high, low, close, volume, fastperiod=3, slowperiod=10))

    # Multi-output (MACD, BBANDS, STOCH)
    try:
        macd, sig, hist = ta.MACD(close, fastperiod=12, slowperiod=26, signalperiod=9)
        results["TABOX.MACD"] = float(macd[-1])
        results["TABOX.MACD_Signal"] = float(sig[-1])
        results["TABOX.MACD_Hist"] = float(hist[-1])
    except Exception:
        skipped += 1

    try:
        upper, middle, lower = ta.BBANDS(close, timeperiod=20, nbdevup=2, nbdevdn=2)
        results["TABOX.BB_Upper"] = float(upper[-1])
        results["TABOX.BB_Middle"] = float(middle[-1])
        results["TABOX.BB_Lower"] = float(lower[-1])
    except Exception:
        skipped += 1

    try:
        k, d = ta.STOCH(high, low, close, fastk_period=14, slowk_period=3, slowd_period=3)
        results["TABOX.Stoch_K"] = float(k[-1])
        results["TABOX.Stoch_D"] = float(d[-1])
    except Exception:
        skipped += 1

    if skipped:
        results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"TA-Box — {tk}"
    return results
