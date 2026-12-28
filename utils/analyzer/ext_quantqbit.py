"""quantqbit-patterns — 47 chart patterns + 38 candlestick + 8 harmonic + market structure."""
import numpy as np
import pandas as pd
import streamlit as st
from quantqbit_patterns import scan


@st.cache_data(ttl=600, show_spinner=False)
def compute_quantqbit_patterns(tk):
    """Scan chart patterns, candlestick patterns, harmonic patterns, market structure."""
    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    # Convert DataFrame → list of dict (quantqbit format)
    candles = []
    for idx, row in df.iterrows():
        candles.append({
            "time": int(pd.Timestamp(idx).timestamp()),
            "open": float(row["Open"]),
            "high": float(row["High"]),
            "low": float(row["Low"]),
            "close": float(row["Close"]),
            "volume": float(row["Volume"]) if "Volume" in row else 0,
        })

    try:
        report = scan(
            candles,
            chart=True,
            candlestick=True,
            structure=True,
            lookback=50,
            tolerance=0.02,
            include_harmonics=True,
            swing_lookback=5,
        )
    except Exception as e:
        return {"_error": f"quantqbit: {str(e)[:100]}"}

    results = {}

    # Chart patterns
    chart_patterns = report.get("chart_patterns", [])
    results["QQ.Chart_Patterns_Count"] = len(chart_patterns)
    for i, p in enumerate(chart_patterns[:10]):
        name = p.get("name", "?")
        signal = p.get("signal", "?")
        status = p.get("status", "?")
        confidence = p.get("confidence", 0)
        results[f"QQ.Chart.{i}.{name}"] = f"{signal} ({status}, conf={confidence:.2f})"
        results[f"QQ.Chart.{i}.Support"] = p.get("support")
        results[f"QQ.Chart.{i}.Resistance"] = p.get("resistance")

    # Candlestick patterns (last few)
    candle_patterns = report.get("candle_patterns", [])
    results["QQ.Candle_Patterns_Count"] = len(candle_patterns)
    for i, p in enumerate(candle_patterns[-5:]):
        name = p.get("name", "?")
        ptype = p.get("type", "?")
        results[f"QQ.Candle.{i}.{name}"] = ptype

    # Harmonic patterns
    harmonic_patterns = report.get("harmonic_patterns", [])
    results["QQ.Harmonic_Count"] = len(harmonic_patterns)
    for i, p in enumerate(harmonic_patterns[:5]):
        name = p.get("name", "?")
        signal = p.get("signal", "?")
        results[f"QQ.Harmonic.{i}.{name}"] = signal

    # Market structure
    structure = report.get("structure", {})
    if structure:
        results["QQ.Structure_BOS"] = structure.get("break_of_structure", "?")
        results["QQ.Structure_Trendline"] = structure.get("trendline", "?")
        results["QQ.Structure_Support"] = str(structure.get("support", []))[:100]
        results["QQ.Structure_Resistance"] = str(structure.get("resistance", []))[:100]

    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"quantqbit-patterns — {tk}"
    return results
