"""PyneCore — Pine Script runtime for Python.

Menjalankan Pine Script asli (dengan @pyne marker) via ScriptRunner.
Bisa menjalankan script dari scripts/pyne_scripts/.
"""
import numpy as np
import pandas as pd
import streamlit as st
from pathlib import Path


@st.cache_data(ttl=600, show_spinner=False)
def compute_pynecore_indicators(tk):
    """Run predefined Pine Script indicators via PyneCore."""
    try:
        from pynecore.core.script_runner import ScriptRunner
        from pynecore.core.syminfo import SymInfo
        from pynecore.types.ohlcv import OHLCV
    except ImportError:
        return {"_error": "pip install pynecore"}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 30:
        return {"_error": f"Data kurang: {tk}"}

    # Convert DataFrame → list of OHLCV objects (PyneCore format)
    candles = []
    for idx, row in df.iterrows():
        ts = int(pd.Timestamp(idx).timestamp() * 1000)  # milliseconds
        candles.append(OHLCV(
            timestamp=ts,
            open=float(row["Open"]),
            high=float(row["High"]),
            low=float(row["Low"]),
            close=float(row["Close"]),
            volume=float(row["Volume"]) if "Volume" in row else 0,
        ))

    # SymInfo untuk IDX stock
    tk_jk = tk if tk.endswith(".JK") else f"{tk}.JK"
    syminfo = SymInfo(
        prefix="IDX",
        ticker=tk.replace(".JK", "").upper(),
        currency="IDR",
        basecurrency=tk.replace(".JK", "").upper(),
        description=tk,
        period="1D",
        type="stock",
        mintick=1,
        pricescale=1,
        minmove=1,
        pointvalue=1.0,
        timezone="Asia/Jakarta",
        volumetype="base",
        # Tambahan untuk PyneCore 6.18+ — required fields
        mincontract=1,
        opening_hours="0930-1600",
        session_starts="0930",
        session_ends="1600",
    )

    results = {}
    scripts_dir = Path("/home/server/idx-super-app/scripts/pyne_scripts")

    # Daftar script yang akan dijalankan
    script_files = list(scripts_dir.glob("*.py")) if scripts_dir.exists() else []

    if not script_files:
        return {"_error": "Tidak ada script PyneCore di scripts/pyne_scripts/"}

    for script_path in script_files[:5]:  # max 5 script
        try:
            runner = ScriptRunner(
                script_path=script_path,
                ohlcv_iter=candles,
                syminfo=syminfo,
            )
            # Collect last bar's plot data
            last_data = {}
            for candle, plot_data in runner.run_iter():
                last_data = plot_data

            for key, value in last_data.items():
                if value is not None:
                    try:
                        results[f"PYNE.{key}"] = float(value)
                    except (TypeError, ValueError):
                        pass
        except Exception as e:
            continue

    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"PyneCore — {tk}"
    return results
