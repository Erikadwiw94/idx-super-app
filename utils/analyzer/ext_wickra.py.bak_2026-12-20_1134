"""wickra — streaming-first TA library, 514 indicators across 24 families.

Fitur unik vs library lain:
  - Harmonic Patterns (AB=CD, Gartley, Butterfly, Bat, Crab, Shark, Cypher)
  - Market Profile (POC, VAH, VAL, TPO, HVN/LVN, Composite Profile)
  - Microstructure (Order-Book Imbalance, Microprice, VPIN, Kyle's Lambda, Footprint)
  - Market Breadth (Advance/Decline, McClellan, TRIN, Breadth Thrust)
  - Chart Patterns (Double Top/Bottom, H&S, Triangle, Wedge, Flag, Cup & Handle)
  - Alt-Chart Bars (Renko, Kagi, Point & Figure, Range, Tick, Volume)
  - Candlestick Patterns (lengkap — 60+ pola)
  - Derivatives (Funding Rate, OI Delta, Long/Short Ratio, Liquidation)
  - Risk/Performance (Sharpe, Sortino, Calmar, Omega, VaR, CVaR, Kelly)

API: import wickra as ta; rsi = ta.RSI(14); values = rsi.batch(prices)
Streaming: rsi.update(price) — O(1) per tick.

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import numpy as np
import pandas as pd
import streamlit as st


# Daftar indikator wickra yang akan dipanggil (~100 dari 514)
# Format: (nama_indikator, param_1, param_2, label)
WICKRA_CALLS = [
    # --- Moving Averages ---
    ("SMA", 20, None, "SMA_20"),
    ("SMA", 50, None, "SMA_50"),
    ("SMA", 200, None, "SMA_200"),
    ("EMA", 20, None, "EMA_20"),
    ("EMA", 50, None, "EMA_50"),
    ("WMA", 20, None, "WMA_20"),
    ("HMA", 20, None, "HMA_20"),
    ("DEMA", 20, None, "DEMA_20"),
    ("TEMA", 20, None, "TEMA_20"),
    ("KAMA", 10, None, "KAMA_10"),
    ("TRIX", 15, None, "TRIX_15"),
    # --- Momentum ---
    ("RSI", 14, None, "RSI_14"),
    ("RSI", 21, None, "RSI_21"),
    ("MACD", 12, 26, "MACD"),
    ("STOCH", 14, 3, "STOCH"),
    ("STOCHRSI", 14, None, "STOCHRSI_14"),
    ("CCI", 14, None, "CCI_14"),
    ("MFI", 14, None, "MFI_14"),
    ("ROC", 10, None, "ROC_10"),
    ("MOM", 10, None, "MOM_10"),
    ("CMO", 14, None, "CMO_14"),
    ("WILLR", 14, None, "WILLR_14"),
    ("TSI", 25, None, "TSI_25"),
    ("PPO", 12, 26, "PPO"),
    ("APO", 12, 26, "APO"),
    ("BOP", None, None, "BOP"),
    # --- Volatility ---
    ("ATR", 14, None, "ATR_14"),
    ("NATR", 14, None, "NATR_14"),
    ("BBANDS", 20, 2, "BBANDS"),
    ("KELTNER", 20, 2, "KELTNER"),
    ("DONCHIAN", 20, None, "DONCHIAN"),
    ("SUPERTREND", 10, 3, "SUPERTREND"),
    ("PSAR", 0.02, 0.2, "PSAR"),
    # --- Volume ---
    ("OBV", None, None, "OBV"),
    ("AD", None, None, "AD"),
    ("ADOSC", 3, 10, "ADOSC"),
    ("CMF", 20, None, "CMF_20"),
    ("VWAP", None, None, "VWAP"),
    ("EOM", 14, None, "EOM_14"),
    ("FI", 13, None, "FI_13"),
    ("KVO", 34, 55, "KVO"),
    ("PVT", None, None, "PVT"),
    # --- Trend Strength ---
    ("ADX", 14, None, "ADX_14"),
    ("ADXR", 14, None, "ADXR_14"),
    ("AROON", 14, None, "AROON_14"),
    ("AROONOSC", 14, None, "AROONOSC_14"),
    ("DX", 14, None, "DX_14"),
    ("VHF", 28, None, "VHF_28"),
    # --- Statistical ---
    ("STDDEV", 20, None, "STDDEV_20"),
    ("VAR", 20, None, "VAR_20"),
    ("ZSCORE", 20, None, "ZSCORE_20"),
    ("LINREG", 14, None, "LINREG_14"),
    ("LINREG_SLOPE", 14, None, "LINREG_SLOPE_14"),
    ("CORRELATION", 20, None, "CORR_20"),
    # --- Cycle ---
    ("HILBERT_TRANSFORM", None, None, "HILBERT"),
    ("DOMINANT_CYCLE", None, None, "DOMINANT_CYCLE"),
]


def _safe_last(arr):
    """Ambil nilai terakhir dari array/Series, return None kalau NaN."""
    try:
        if arr is None:
            return None
        if isinstance(arr, (list, tuple)):
            arr = arr[-1] if arr else None
            if arr is None:
                return None
        if hasattr(arr, "__len__") and len(arr) > 0:
            v = arr[-1]
            if v is None or (isinstance(v, float) and np.isnan(v)):
                return None
            return float(v)
        return float(arr) if arr is not None else None
    except Exception:
        return None


def _parse_result(res):
    """Parse output wickra → dict {suffix: value} atau float."""
    if res is None:
        return None
    if isinstance(res, (tuple, list)):
        out = {}
        for i, item in enumerate(res):
            v = _safe_last(item)
            if v is not None:
                out[f".{i}"] = v
        return out if out else None
    return _safe_last(res)


@st.cache_data(ttl=600, show_spinner=False)
def compute_wickra(tk):
    """Hitung indikator via wickra (514 tersedia, ~55 dipanggil di sini)."""
    try:
        import wickra as ta
    except ImportError:
        return {"_error": "pip install wickra"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    close = df["Close"].astype(float).to_numpy()
    high = df["High"].astype(float).to_numpy()
    low = df["Low"].astype(float).to_numpy()
    volume = df["Volume"].astype(float).to_numpy()

    results = {}
    errors = []

    for ind_name, p1, p2, label in WICKRA_CALLS:
        cls = getattr(ta, ind_name, None)
        if cls is None:
            errors.append(f"{ind_name}: tidak ada di wickra")
            continue

        # Bangun instance: coba beberapa pola
        try:
            if p1 is not None and p2 is not None:
                ind = cls(p1, p2)
            elif p1 is not None:
                ind = cls(p1)
            else:
                ind = cls()
        except Exception as e:
            errors.append(f"{ind_name}: {str(e)[:50]}")
            continue

        # Panggil batch — coba beberapa signature input
        res = None
        for inputs in [
            (close,),              # hanya close
            (high, low, close),    # HLC
            (high, low, close, volume),  # HLCV
        ]:
            try:
                res = ind.batch(*inputs)
                break
            except Exception:
                continue

        if res is None:
            errors.append(f"{ind_name}: batch gagal semua signature")
            continue

        parsed = _parse_result(res)
        if parsed is None:
            errors.append(f"{ind_name}: output kosong")
            continue

        if isinstance(parsed, dict):
            for k, v in parsed.items():
                results[f"WICKRA.{label}{k}"] = v
        else:
            results[f"WICKRA.{label}"] = parsed

    if errors:
        results["_errors"] = errors[:30]
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"wickra — {tk}"
    return results
