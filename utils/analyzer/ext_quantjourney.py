"""quantjourney-ti — Numba-optimized TA library, 55 methods.

Signature defensif: coba multiple call pattern sampai berhasil.
Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import pandas as pd
import numpy as np
import streamlit as st


# (method_name, label, args_attempts)
# args_attempts = list of arg tuples to try in order
QJ_CALLS = [
    # Trend
    ("SMA",   "SMA_20",  [(20,)]),
    ("SMA",   "SMA_50",  [(50,)]),
    ("SMA",   "SMA_200", [(200,)]),
    ("EMA",   "EMA_20",  [(20,)]),
    ("EMA",   "EMA_50",  [(50,)]),
    ("DEMA",  "DEMA_20", [(20,)]),
    ("HULL_MA", "HMA_20", [(20,)]),
    ("ALMA",  "ALMA_20", [(20,)]),
    ("KAMA",  "KAMA_10", [(10,)]),
    # Momentum
    ("RSI",   "RSI_14",  [(14,)]),
    ("RSI",   "RSI_21",  [(21,)]),
    ("MACD",  "MACD",    [(), (12, 26, 9)]),
    ("CCI",   "CCI_14",  [(14,)]),
    ("CMO",   "CMO_14",  [(14,)]),
    ("MFI",   "MFI_14",  [(14,)]),
    ("KDJ",   "KDJ",     [(9, 3, 3), ()]),
    ("DPO",   "DPO_20",  [(20,)]),
    ("MOMENTUM_INDEX", "MOM_10", [(10,)]),
    # Volatility
    ("ATR",   "ATR_14",  [(14,)]),
    ("BB",    "BB",      [(20, 2), (20,), ()]),
    ("KELTNER", "KELTNER", [(20, 2), (20,), ()]),
    ("DONCHIAN", "DONCHIAN", [(20,)]),
    ("CHAIKIN_VOLATILITY", "CHAIKIN_VOL", [(10,)]),
    ("HISTORICAL_VOLATILITY", "HIST_VOL_30", [(30,)]),
    # Trend strength
    ("ADX",   "ADX_14",  [(14,)]),
    ("AROON", "AROON_14", [(14,)]),
    ("DI",    "DI_14",   [(14,)]),
    # Volume
    ("AD",    "AD",      [()]),
    ("ADOSC", "ADOSC",   [(), (3, 10)]),
    # Composite
    ("ICHIMOKU", "ICHIMOKU", [()]),
    ("ELDER_RAY", "ELDER_RAY", [(13,), ()]),
    ("LINEAR_REGRESSION_CHANNEL", "LR_CHANNEL", [(20,), ()]),
    ("HEIKEN_ASHI", "HEIKIN_ASHI", [()]),
]


def _to_result(obj):
    """Konversi output ke dict {suffix: float} atau float tunggal."""
    try:
        if obj is None:
            return None
        if isinstance(obj, pd.DataFrame):
            out = {}
            for col in obj.columns:
                try:
                    v = obj[col].iloc[-1]
                    out[f".{col}"] = None if pd.isna(v) else float(v)
                except Exception:
                    pass
            return out if out else None
        if isinstance(obj, pd.Series):
            v = obj.iloc[-1] if len(obj) > 0 else None
            return None if v is None or pd.isna(v) else float(v)
        if isinstance(obj, np.ndarray):
            v = obj[-1] if len(obj) > 0 else None
            return None if v is None or np.isnan(v) else float(v)
        if isinstance(obj, (int, float, np.number)):
            return float(obj)
        return None
    except Exception:
        return None


@st.cache_data(ttl=600, show_spinner=False)
def compute_quantjourney(tk):
    """Hitung indikator via quantjourney_ti (defensive multiple signatures)."""
    try:
        from quantjourney_ti import TechnicalIndicators
    except ImportError:
        return {"_error": "pip install quantjourney-ti"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    # Normalize kolom untuk qj (harus Title Case)
    df_qj = df.copy()
    # quantjourney_ti expects lowercase snake_case columns
    df_qj.columns = [str(c).strip().lower().replace(" ", "_") for c in df_qj.columns]

    ti = TechnicalIndicators(warmup=False)
    results = {}
    errors = []

    for method_name, label, args_attempts in QJ_CALLS:
        fn = getattr(ti, method_name, None)
        if fn is None:
            errors.append(f"{method_name}: tidak ada")
            continue

        got = False
        last_err = None

        # Coba berbagai call pattern
        for args in args_attempts:
            for target in (df_qj, df_qj.get("Close")):
                if target is None:
                    continue
                try:
                    res = fn(target, *args) if args else fn(target)
                    parsed = _to_result(res)
                    if parsed is None:
                        continue
                    if isinstance(parsed, dict):
                        for k, v in parsed.items():
                            results[f"QJ.{label}{k}"] = v
                    else:
                        results[f"QJ.{label}"] = parsed
                    got = True
                    break
                except Exception as e:
                    last_err = str(e)[:60]
                    continue
            if got:
                break

        if not got:
            errors.append(f"{method_name}: {last_err or 'semua signature gagal'}")

    if errors:
        results["_errors"] = errors[:20]
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"quantjourney-ti — {tk}"
    return results
