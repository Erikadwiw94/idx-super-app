"""candlekit — 用 scan_symbol_df，DataFrame 列名必须小写"""
import numpy as np
import pandas as pd
import streamlit as st
from candlekit import scan_symbol_df


@st.cache_data(ttl=600, show_spinner=False)
def compute_candlekit(tk):
    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    d = df.copy()
    d.columns = [str(c).lower() for c in d.columns]  # 必须小写

    results = {}
    try:
        res_df = scan_symbol_df(d)
        if res_df is not None and not res_df.empty:
            last_idx = len(d) - 1
            recent = res_df[res_df["index"] >= last_idx - 2]  # 最近 3 根
            results["CANDLE.Last3_Count"] = len(recent)
            for _, row in recent.iterrows():
                idx = int(row["index"])
                name = str(row["pattern_name"])
                sig = str(row["signal_type"])
                results[f"CANDLE.{idx}.{name}"] = sig
            results["CANDLE.Total_Bullish"] = int((res_df["signal_type"] == "bullish").sum())
            results["CANDLE.Total_Bearish"] = int((res_df["signal_type"] == "bearish").sum())
    except Exception as e:
        return {"_error": f"candlekit: {str(e)[:100]}"}

    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"candlekit — {tk}"
    return results
