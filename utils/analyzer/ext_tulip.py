"""tulip-rs — Rust-based TA library, 95 indicators + candlestick.

API: tulip_rs.indicators.<name>.indicator([inputs], [params]) → [output_array, count]

Input types:
  "close"       → [close]
  "hlc"         → [high, low, close]
  "hlcv"        → [high, low, close, volume]
  "ohlc"        → [open, high, low, close]
  "ohlcv"       → [open, high, low, close, volume]
  "close_volume"→ [close, volume]
  "hl"          → [high, low]

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import pandas as pd
import numpy as np
import streamlit as st


# (name, input_type, params, output_label) — output_label bisa None untuk auto
TULIP_CALLS = [
    # Trend / MA
    ("sma", "close", [20], "SMA_20"),
    ("sma", "close", [50], "SMA_50"),
    ("sma", "close", [200], "SMA_200"),
    ("ema", "close", [20], "EMA_20"),
    ("ema", "close", [50], "EMA_50"),
    ("wma", "close", [20], "WMA_20"),
    ("dema", "close", [20], "DEMA_20"),
    ("tema", "close", [20], "TEMA_20"),
    ("trima", "close", [20], "TRIMA_20"),
    ("kama", "close", [10], "KAMA_10"),
    ("hma", "close", [20], "HMA_20"),
    # Momentum
    ("rsi", "close", [14], "RSI_14"),
    ("rsi", "close", [21], "RSI_21"),
    ("macd", "close", [12, 26, 9], "MACD"),
    ("ppo", "close", [12, 26], "PPO"),
    ("apo", "close", [12, 26], "APO"),
    ("cmo", "close", [14], "CMO_14"),
    ("roc", "close", [10], "ROC_10"),
    ("rocr", "close", [10], "ROCR_10"),
    ("mom", "close", [10], "MOM_10"),
    ("trix", "close", [15], "TRIX_15"),
    ("dpo", "close", [20], "DPO_20"),
    # Volatility / bands
    ("bbands", "close", [20, 2], "BBANDS"),
    ("atr", "hlc", [14], "ATR_14"),
    ("natr", "hlc", [14], "NATR_14"),
    ("tr", "hlc", [], "TR"),
    ("psar", "hl", [0.02, 0.2], "PSAR"),
    ("massi", "hlc", [25], "MASSI_25"),
    # Trend strength
    ("adx", "hlc", [14], "ADX_14"),
    ("adxr", "hlc", [14], "ADXR_14"),
    ("dx", "hlc", [14], "DX_14"),
    ("di", "hlc", [14], "DI"),
    ("dm", "hlc", [14], "DM"),
    ("aroon", "hl", [14], "AROON"),
    ("aroonosc", "hl", [14], "AROONOSC_14"),
    # Oscillators
    ("cci", "hlc", [14], "CCI_14"),
    ("willr", "hlc", [14], "WILLR_14"),
    ("stoch", "hlc", [14, 3, 3], "STOCH"),
    ("stochrsi", "hlc", [14], "STOCHRSI_14"),
    ("ultimate", "hlc", [7, 14, 28], "ULTIMATE"),
    # Volume
    ("mfi", "hlcv", [14], "MFI_14"),
    ("ad", "hlcv", [], "AD"),
    ("adosc", "hlcv", [3, 10], "ADOSC"),
    ("obv", "close_volume", [], "OBV"),
    ("fi", "close_volume", [13], "FI_13"),
    ("pvt", "close_volume", [], "PVT"),
    ("vosc", "close_volume", [14, 28], "VOSC"),
    ("vzo", "close_volume", [14], "VZO_14"),
    ("nvi", "close_volume", [], "NVI"),
    ("pvi", "close_volume", [], "PVI"),
    ("eom", "hlcv", [14], "EOM_14"),
    ("cmf", "hlcv", [20], "CMF_20"),
    ("kvo", "hlcv", [34, 55], "KVO"),
    ("marketfi", "hlcv", [14], "MARKETFI_14"),
    # Statistical
    ("linreg", "close", [14], "LINREG_14"),
    ("linregslope", "close", [14], "LINREG_SLOPE_14"),
    ("tsf", "close", [14], "TSF_14"),
    ("stddev", "close", [5], "STDDEV_5"),
    ("var", "close", [5], "VAR_5"),
    ("zscore", "close", [14], "ZSCORE_14"),
    ("md", "close", [14], "MD_14"),
    ("skew", "close", [14], "SKEW"),
    ("kurt", "close", [14], "KURT"),
    # Price averages
    ("avgprice", "hlc", [], "AVGPRICE"),
    ("medprice", "hlc", [], "MEDPRICE"),
    ("typprice", "hlc", [], "TYPPRICE"),
    ("wcprice", "hlc", [], "WCPRICE"),
    # Other
    ("bop", "ohlc", [], "BOP"),
    ("vhf", "close", [28], "VHF_28"),
    ("rvi", "hlc", [14], "RVI_14"),
    ("fisher", "hl", [10], "FISHER"),
    ("cybercycle", "close", [14], "CYBERCYCLE_14"),
    ("cog", "close", [10], "COG_10"),
]


def _safe_last(arr):
    """Ambil nilai terakhir dari array/Series, return None kalau NaN/kosong."""
    try:
        if arr is None or len(arr) == 0:
            return None
        v = arr[-1]
        if v is None or (isinstance(v, float) and np.isnan(v)):
            return None
        return float(v)
    except Exception:
        return None


def _build_inputs(input_type, close, high, low, open_, volume):
    """Susun input array sesuai tipe yang diminta tulip_rs."""
    if input_type == "close":
        return [close]
    if input_type == "hlc":
        return [high, low, close]
    if input_type == "hlcv":
        return [high, low, close, volume]
    if input_type == "ohlc":
        return [open_, high, low, close]
    if input_type == "ohlcv":
        return [open_, high, low, close, volume]
    if input_type == "close_volume":
        return [close, volume]
    if input_type == "hl":
        return [high, low]
    return [close]


@st.cache_data(ttl=600, show_spinner=False)
def compute_tulip_full(tk):
    """Hitung ~70 indikator dari tulip_rs (Rust-based, cepat)."""
    try:
        import tulip_rs
    except ImportError:
        return {"_error": "pip install tulip-rs"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    close = df["Close"].astype(float).to_numpy()
    high = df["High"].astype(float).to_numpy()
    low = df["Low"].astype(float).to_numpy()
    open_ = df["Open"].astype(float).to_numpy() if "Open" in df.columns else close
    volume = df["Volume"].astype(float).to_numpy() if "Volume" in df.columns else np.zeros_like(close)

    results = {}
    errors = []

    for name, input_type, params, label in TULIP_CALLS:
        fn = getattr(tulip_rs.indicators, name, None)
        if fn is None:
            errors.append(f"{name}: tidak ada di tulip_rs")
            continue

        inputs = _build_inputs(input_type, close, high, low, open_, volume)
        try:
            result = fn.indicator(inputs, params)
        except Exception as e:
            errors.append(f"{name}: {str(e)[:60]}")
            continue

        if result is None or len(result) == 0:
            errors.append(f"{name}: output kosong")
            continue

        output = result[0]

        # Multi-output indicators (bbands, stoch, aroon, di, dm, fisher)
        if isinstance(output, (list, tuple)) and len(output) > 1:
            for i, sub in enumerate(output):
                if isinstance(sub, np.ndarray) and len(sub) > 0:
                    results[f"TULIP.{label}.{i}"] = _safe_last(sub)
        elif hasattr(output, "__len__") and not isinstance(output, str):
            # Single array output
            results[f"TULIP.{label}"] = _safe_last(output)
        else:
            # Scalar
            try:
                results[f"TULIP.{label}"] = float(output)
            except Exception:
                results[f"TULIP.{label}"] = None

    if errors:
        results["_errors"] = errors[:20]
    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"tulip-rs — {tk}"
    return results
