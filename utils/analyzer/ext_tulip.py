"""tulip-rs — 100+ indicators + 77+ candlestick patterns."""
import pandas as pd
import numpy as np
import streamlit as st

@st.cache_data(ttl=600, show_spinner=False)
def compute_tulip_indicators(tk):
    try:
        import tulip_rs
    except ImportError:
        return {"_error": "pip install tulip-rs"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    o = df["Open"].astype(float).to_numpy()
    h = df["High"].astype(float).to_numpy()
    l = df["Low"].astype(float).to_numpy()
    c = df["Close"].astype(float).to_numpy()
    v = df["Volume"].astype(float).to_numpy()

    results = {}
    errors = []

    # Coba daftar indikator tulip_rs yang umum
    indicator_names = [
        "sma", "ema", "wma", "rsi", "macd", "atr", "adx",
        "cci", "mfi", "obv", "roc", "stoch", "bollinger_bands",
        "keltner_channels", "williams_r", "momentum", "trix",
    ]

    for name in indicator_names:
        fn = getattr(tulip_rs, name, None)
        if fn is None:
            continue
        try:
            # tulip_rs biasanya menerima list/array sebagai input
            if name in ("sma", "ema", "wma", "rsi", "roc", "momentum", "trix"):
                res = fn(c, 14)  # period default
            elif name in ("macd", "ppo"):
                res = fn(c, 12, 26, 9)
            elif name in ("atr", "adx", "cci", "mfi", "stoch", "williams_r"):
                res = fn(h, l, c, 14)
            elif name in ("bollinger_bands",):
                res = fn(c, 20, 2)
            elif name in ("keltner_channels",):
                res = fn(h, l, c, 20, 2)
            elif name == "obv":
                res = fn(c, v)
            else:
                res = fn(c)

            if isinstance(res, tuple):
                for i, item in enumerate(res):
                    if isinstance(item, (list, np.ndarray)) and len(item) > 0:
                        val = item[-1]
                        results[f"TULIP.{name}.{i}"] = None if pd.isna(val) else float(val)
                    elif isinstance(item, (int, float)):
                        results[f"TULIP.{name}.{i}"] = float(item)
            elif isinstance(res, (list, np.ndarray)) and len(res) > 0:
                val = res[-1]
                results[f"TULIP.{name}"] = None if pd.isna(val) else float(val)
            elif isinstance(res, (int, float)):
                results[f"TULIP.{name}"] = float(res)
        except Exception as e:
            errors.append(f"{name}: {str(e)[:50]}")

    if errors:
        results["_errors"] = errors[:15]
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"tulip-rs — {tk}"
    return results
