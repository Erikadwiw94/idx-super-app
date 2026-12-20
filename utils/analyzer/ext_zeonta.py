"""zeon-ta — 145 indikator termasuk Ehlers Cycle Filters & OHLC Volatility."""
import pandas as pd
import streamlit as st
import zeonta


@st.cache_data(ttl=600, show_spinner=False)
def compute_zeonta(tk):
    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    close = df["Close"]
    high = df["High"]
    low = df["Low"]

    results = {}
    errors = []

    # Daftar indikator zeon-ta yang paling relevan
    calls = [
        ("ZEON.RSI_14", lambda: zeonta.rsi(close, length=14)),
        ("ZEON.BBANDS", lambda: zeonta.bbands(close, length=20, std=2)),
        ("ZEON.MACD", lambda: zeonta.macd(close, fast=12, slow=26, signal=9)),
        ("ZEON.SUPERTREND", lambda: zeonta.supertrend(high, low, close, length=10, multiplier=3)),
        ("ZEON.EHLERS_DOMINANT_CYCLE", lambda: zeonta.dominant_cycle(close)),
        ("ZEON.PARKINSON_VOL", lambda: zeonta.parkinson(high, low, length=20)),
        ("ZEON.GARMAN_KLASS_VOL", lambda: zeonta.garman_klass(high, low, close, length=20)),
        ("ZEON.ROGERS_SATCHELL_VOL", lambda: zeonta.rogers_satchell(high, low, close, length=20)),
    ]

    for label, fn in calls:
        try:
            res = fn()
            # zeon-ta mengembalikan Series/DataFrame — ambil nilai terakhir
            if isinstance(res, pd.DataFrame):
                for col in res.columns:
                    v = res[col].iloc[-1]
                    if pd.notna(v):
                        results[f"{label}.{col}"] = float(v)
            elif isinstance(res, pd.Series):
                v = res.iloc[-1]
                if pd.notna(v):
                    results[label] = float(v)
            else:
                results[label] = float(res) if res is not None else None
        except Exception as e:
            errors.append(f"{label}: {str(e)[:60]}")

    if errors:
        results["_errors"] = errors[:15]
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"zeon-ta — {tk}"
    return results
