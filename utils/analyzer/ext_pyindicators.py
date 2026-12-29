"""pyindicators — unique indicators: NWE, Order Blocks, ZLEMA Envelope."""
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

    # Clean df — lowercase columns
    d = df.copy()
    d.columns = [str(c).lower().replace(" ", "_") for c in d.columns]

    results = {}
    skipped = 0

    def _flat(prefix, res):
        """Extract all numeric values from DataFrame/Series/scalar."""
        if res is None:
            return 0
        count = 0
        try:
            if isinstance(res, pd.DataFrame):
                last = res.iloc[-1]
                for col in res.columns:
                    v = last[col]
                    if v is not None and not (isinstance(v, (int, float, np.number)) and np.isnan(v)):
                        try:
                            results[f"{prefix}.{col}"] = float(v)
                            count += 1
                        except (TypeError, ValueError):
                            pass
            elif isinstance(res, pd.Series):
                v = res.iloc[-1]
                if v is not None and not np.isnan(v):
                    try:
                        results[prefix] = float(v)
                        count += 1
                    except (TypeError, ValueError):
                        pass
            elif isinstance(res, (int, float, np.number)):
                if not np.isnan(res):
                    results[prefix] = float(res)
                    count += 1
            elif isinstance(res, dict):
                for k, v in res.items():
                    if v is not None and isinstance(v, (int, float, np.number)) and not np.isnan(v):
                        try:
                            results[f"{prefix}.{k}"] = float(v)
                            count += 1
                        except (TypeError, ValueError):
                            pass
        except Exception:
            pass
        return count

    # Indicator yang CONFIRMED ada di pyindicators:
    # bollinger_bands, atr, nadaraya_watson_envelope, zero_lag_ema_envelope,
    # order_blocks, supertrend
    calls = [
        ("bollinger_bands", lambda: pi.bollinger_bands(d)),
        ("atr", lambda: pi.atr(d)),
        ("nadaraya_watson_envelope", lambda: pi.nadaraya_watson_envelope(d)),
        ("zero_lag_ema_envelope", lambda: pi.zero_lag_ema_envelope(d)),
        ("order_blocks", lambda: pi.order_blocks(d)),
        ("supertrend", lambda: pi.supertrend(d)),
    ]

    # RSI — butuh source arg — coba beberapa signature
    if hasattr(pi, "rsi"):
        for fn_attempt in [
            lambda: pi.rsi(d, source="close"),
            lambda: pi.rsi(d["close"]),
            lambda: pi.rsi(d),
        ]:
            try:
                res = fn_attempt()
                if res is not None:
                    _flat("PYIND.rsi", res)
                    break
            except Exception:
                continue

    # Indicator lain — cek apakah ada, skip kalau tidak
    for name in ["stochastic", "keltner_channels", "donchian_channels", "ichimoku"]:
        fn = getattr(pi, name, None)
        if fn is None:
            skipped += 1
            continue
        try:
            res = fn(d)
            _flat(f"PYIND.{name}", res)
        except Exception:
            skipped += 1

    if skipped:
        results["_skipped"] = skipped
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"pyindicators — {tk}"
    return results
