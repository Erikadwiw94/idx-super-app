"""pyindicators — unique indicators: NWE, Order Blocks, ZLEMA Envelope.

FIX: previous version had bug — `calls` list defined but never looped.
Also: rsi needs source_column="close" (not source="close").
"""
import numpy as np
import pandas as pd
import streamlit as st


@st.cache_data(ttl=600, show_spinner=False)
def compute_pyindicators(tk):
    try:
        import pyindicators as pi
    except ImportError:
        return {"_error": "pip install pyindicators"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    # Use SAME d for all calls — pyindicators mutate d in place (chaining)
    d = df.copy()
    d.columns = [str(c).lower().replace(" ", "_") for c in d.columns]

    results = {}
    skipped = 0

    def _flat(prefix, res):
        """Extract all numeric columns from DataFrame/Series."""
        if res is None:
            return 0
        count = 0
        try:
            if isinstance(res, pd.DataFrame):
                if res.empty:
                    return 0
                last = res.iloc[-1]
                for col in res.columns:
                    v = last[col]
                    if v is not None and isinstance(v, (int, float, np.number)) and not np.isnan(v):
                        try:
                            results[f"{prefix}.{col}"] = float(v)
                            count += 1
                        except (TypeError, ValueError):
                            pass
            elif isinstance(res, pd.Series):
                if not res.empty:
                    v = res.iloc[-1]
                    if v is not None and isinstance(v, (int, float, np.number)) and not np.isnan(v):
                        results[prefix] = float(v)
                        count += 1
        except Exception:
            pass
        return count

    # ---- All confirmed working indicators + rsi fix ----
    calls = [
        ("bollinger_bands", lambda: pi.bollinger_bands(d)),
        ("atr", lambda: pi.atr(d)),
        ("nadaraya_watson_envelope", lambda: pi.nadaraya_watson_envelope(d)),
        ("zero_lag_ema_envelope", lambda: pi.zero_lag_ema_envelope(d)),
        ("order_blocks", lambda: pi.order_blocks(d)),
        ("supertrend", lambda: pi.supertrend(d)),
        ("rsi", lambda: pi.rsi(d, source_column="close")),          # ← FIX signature
        ("stochastic_oscillator", lambda: pi.stochastic_oscillator(d)),  # ← ADD
    ]

    # ---- LOOP TO ACTUALLY EXECUTE (was missing!) ----
    for name, fn in calls:
        try:
            res = fn()
            if res is not None:
                _flat(f"PYIND.{name}", res)
            else:
                skipped += 1
        except Exception:
            skipped += 1

    results["_count"] = len([k for k in results if not k.startswith("_")])
    if skipped:
        results["_skipped"] = skipped
    results["_source"] = f"pyindicators — {tk}"
    return results
