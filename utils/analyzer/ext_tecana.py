"""tecana — 90+ indicators + 160+ trading signals, pure numpy/pandas."""
import numpy as np
import pandas as pd
import streamlit as st


@st.cache_data(ttl=600, show_spinner=False)
def compute_tecana(tk):
    try:
        import tecana as ta
    except ImportError:
        return {"_error": "pip install tecana"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    # tecana expects lowercase OHLCV columns
    d = df.copy()
    d.columns = [str(c).lower() for c in d.columns]
    d = d.rename(columns={"volume": "volume"})

    results = {}
    skipped = 0

    # 指标调用：ta.<name>(df) 返回带新列的 DataFrame
    ind_calls = [
        ("rsi", {}, "RSI"),
        ("macd", {}, "MACD"),
        ("dema", {}, "DEMA"),
        ("tema", {}, "TEMA"),
        ("trima", {}, "TRIMA"),
        ("kama", {}, "KAMA"),
        ("t3", {}, "T3"),
        ("atr", {}, "ATR"),
        ("natr", {}, "NATR"),
        ("bbands", {}, "BBANDS"),
        ("adx", {}, "ADX"),
        ("cci", {}, "CCI"),
        ("mfi", {}, "MFI"),
        ("roc", {}, "ROC"),
        ("mom", {}, "MOM"),
        ("willr", {}, "WILLR"),
        ("trix", {}, "TRIX"),
        ("obv", {}, "OBV"),
        ("adosc", {}, "ADOSC"),
        ("stoch", {}, "STOCH"),
        ("aroonosc", {}, "AROONOSC"),
        ("adxr", {}, "ADXR"),
    ]

    for fname, kwargs, label in ind_calls:
        try:
            fn = getattr(ta, fname, None)
            if fn is None:
                skipped += 1
                continue
            out = fn(d, **kwargs) if kwargs else fn(d)
            if out is None or out.empty:
                skipped += 1
                continue
            # Ambil kolom baru (yang bukan OHLCV asli)
            orig_cols = set(d.columns)
            new_cols = [c for c in out.columns if c not in orig_cols]
            for c in new_cols:
                try:
                    v = out[c].iloc[-1]
                    if pd.notna(v):
                        results[f"TECANA.{label}.{c}"] = float(v)
                except Exception:
                    pass
        except Exception:
            skipped += 1

    # 信号调用：ta.<ind>_m / _z / _t 返回 int8 (-1/0/+1)
    signal_calls = [
        ("rsi_m", "RSI_Mom"),
        ("rsi_z", "RSI_Zone"),
        ("rsi_t", "RSI_Trend"),
        ("dema_m", "DEMA_Mom"),
        ("macd_m", "MACD_Mom"),
    ]
    for fname, label in signal_calls:
        try:
            fn = getattr(ta, fname, None)
            if fn is None:
                skipped += 1
                continue
            out = fn(d)
            # 信号通常加一列 <fname>
            for c in out.columns:
                if "sig" in c.lower() or fname.split("_")[0] in c.lower():
                    v = out[c].iloc[-1]
                    if pd.notna(v):
                        results[f"TECANA.SIG.{label}"] = float(v)
        except Exception:
            skipped += 1

    if skipped:
        results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"tecana — {tk}"
    return results
