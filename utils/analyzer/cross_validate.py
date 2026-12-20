"""Cross-Validation Panel — bandingkan indicator dari 6 libraries.

Mendeteksi inkonsistensi antar library:
  - Kalau RSI pandas_ta = 55.68 tapi tulip = 58.2 → selisih 4.5% → warning
  - Kalau SMA20 pandas_ta = 5905 tapi pine_ta = 5905 → konsisten

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import pandas as pd
import numpy as np
import streamlit as st


# (label_display, key_patterns_by_library) — pattern adalah substring match
CROSS_INDICATORS = [
    ("RSI_14", {
        "pandas_ta": "MOM.RSI_14",
        "pine_ta": "PINE.RSI_14",
        "numta": "NUMTA.RSI_14",
        "tulip": "TULIP.RSI_14",
        "quantjourney": "QJ.RSI_14",
        "talipp": "TALIPP.RSI_14",
    }),
    ("MACD_Hist", {
        "pandas_ta": "MOM.MACDh",
        "pine_ta": "PINE.MACD_Hist",
        "numta": "NUMTA.MACD.2",
        "tulip": "TULIP.MACD.2",
        "quantjourney": "QJ.MACD.histogram",
        "talipp": "TALIPP.MACD_Hist",
    }),
    ("SMA_20", {
        "pandas_ta": "OVL.SMA_20",
        "pine_ta": "PINE.SMA_20",  # pine_ta tidak punya sma
        "numta": "NUMTA.SMA_20",
        "tulip": "TULIP.SMA_20",
        "quantjourney": "QJ.SMA_20",
        "talipp": "TALIPP.SMA_20",
    }),
    ("EMA_20", {
        "pandas_ta": "OVL.EMA_20",
        "pine_ta": "PINE.EMA_20",  # pine_ta tidak punya ema
        "numta": "NUMTA.EMA_20",
        "tulip": "TULIP.EMA_20",
        "quantjourney": "QJ.EMA_20",
        "talipp": "TALIPP.EMA_20",
    }),
    ("ATR_14", {
        "pandas_ta": "VOL.ATR_14",
        "pine_ta": "PINE.ATR_14",
        "numta": "NUMTA.ATR_14",
        "tulip": "TULIP.ATR_14",
        "quantjourney": "QJ.ATR_14",
        "talipp": "TALIPP.ATR_14",
    }),
    ("ADX_14", {
        "pandas_ta": "TRD.ADX_14",
        "pine_ta": "PINE.ADX_14",
        "numta": "NUMTA.ADX_14",
        "tulip": "TULIP.ADX_14",
        "quantjourney": "QJ.ADX_14",
        "talipp": "TALIPP.ADX_14",
    }),
]


def _find_value(data_dict, pattern):
    """Cari key yang mengandung pattern, return value."""
    if not data_dict or not pattern:
        return None
    for k, v in data_dict.items():
        if k.startswith("_"):
            continue
        if pattern in k:
            try:
                return float(v) if v is not None else None
            except (TypeError, ValueError):
                return None
    return None


@st.cache_data(ttl=300, show_spinner=False)
def build_cross_validation(tk):
    """Hitung consensus untuk 6 indikator kunci dari semua library yang tersedia."""
    sources = {}

    try:
        from utils.analyzer.ext_pineta import compute_pine_ta
        sources["pine_ta"] = compute_pine_ta(tk) or {}
    except Exception:
        sources["pine_ta"] = {}

    try:
        from utils.analyzer.ext_numta import compute_numta
        sources["numta"] = compute_numta(tk) or {}
    except Exception:
        sources["numta"] = {}

    try:
        from utils.analyzer.ext_tulip import compute_tulip_full
        sources["tulip"] = compute_tulip_full(tk) or {}
    except Exception:
        sources["tulip"] = {}

    try:
        from utils.analyzer.ext_quantjourney import compute_quantjourney
        sources["quantjourney"] = compute_quantjourney(tk) or {}
    except Exception:
        sources["quantjourney"] = {}

    try:
        from utils.analyzer.ext_talipp import compute_talipp
        sources["talipp"] = compute_talipp(tk) or {}
    except Exception:
        sources["talipp"] = {}

    # pandas_ta — ambil dari TA_CATALOG di page 100? tidak bisa langsung
    # Kita pakai fetch manual dengan pandas_ta_classic
    try:
        import pandas_ta_classic as ta
        from utils.analyzer.ext_pineta import fetch_prices_simple
        df = fetch_prices_simple(tk)
        if df is not None and not df.empty:
            _c = df["Close"]
            _h = df["High"]
            _l = df["Low"]
            pta = {}
            _rsi = ta.rsi(_c, length=14); pta["MOM.RSI_14"] = float(_rsi.iloc[-1]) if _rsi is not None and len(_rsi.dropna()) else None
            _macd = ta.macd(_c, fast=12, slow=26, signal=9)
            if _macd is not None and "MACDh_12_26_9" in _macd.columns:
                pta["MOM.MACDh"] = float(_macd["MACDh_12_26_9"].iloc[-1])
            _sma = ta.sma(_c, length=20); pta["OVL.SMA_20"] = float(_sma.iloc[-1]) if _sma is not None and len(_sma.dropna()) else None
            _ema = ta.ema(_c, length=20); pta["OVL.EMA_20"] = float(_ema.iloc[-1]) if _ema is not None and len(_ema.dropna()) else None
            _atr = ta.atr(_h, _l, _c, length=14); pta["VOL.ATR_14"] = float(_atr.iloc[-1]) if _atr is not None and len(_atr.dropna()) else None
            _adx = ta.adx(_h, _l, _c, length=14)
            if _adx is not None and "ADX_14" in _adx.columns:
                pta["TRD.ADX_14"] = float(_adx["ADX_14"].iloc[-1])
            sources["pandas_ta"] = pta
        else:
            sources["pandas_ta"] = {}
    except Exception:
        sources["pandas_ta"] = {}

    # Build table
    rows = []
    for ind_label, patterns in CROSS_INDICATORS:
        row = {"Indicator": ind_label}
        values = []

        for lib_name, pattern in patterns.items():
            val = _find_value(sources.get(lib_name, {}), pattern)
            row[lib_name] = val
            if val is not None:
                values.append(val)

        # Consensus metrics
        if len(values) >= 2:
            mean_v = sum(values) / len(values)
            # Max deviation from mean
            max_dev = max(abs(v - mean_v) / abs(mean_v) * 100 for v in values) if mean_v != 0 else 0
            # Count sources agreeing (within 2% of mean)
            agreeing = sum(1 for v in values if mean_v != 0 and abs(v - mean_v) / abs(mean_v) * 100 <= 2)
            row["Consensus"] = mean_v
            row["Max_Dev_%"] = max_dev
            row["Agree"] = f"{agreeing}/{len(values)}"
            row["Status"] = "✅" if max_dev <= 2 else ("⚠️" if max_dev <= 5 else "❌")
        else:
            row["Consensus"] = values[0] if values else None
            row["Max_Dev_%"] = None
            row["Agree"] = f"{len(values)}/1"
            row["Status"] = "🔒" if not values else "🟡"

        rows.append(row)

    return {"rows": rows, "sources_available": [k for k, v in sources.items() if v]}
