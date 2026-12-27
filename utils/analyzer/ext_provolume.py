"""Pro Volume Profile + TPO via pro-volume-profile engine."""
import numpy as np
import streamlit as st
from decimal import Decimal
from volume_profile.config import VolumeProfileConfig, DistributionModel
from volume_profile.orchestrator import VolumeProfileEngine


@st.cache_data(ttl=600, show_spinner=False)
def compute_provolume(tk):
    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 20:
        return {"_error": f"Data kurang: {tk}"}

    # 构建引擎配置
    try:
        cfg = VolumeProfileConfig(
            tick_size=Decimal("1"),          # IDX 股票 tick = Rp 1
            value_area_pct=Decimal("0.70"),
            distribution_model=DistributionModel.ADAPTIVE,
        )
        engine = VolumeProfileEngine(cfg)
    except Exception as e:
        return {"_error": f"Config: {str(e)[:100]}"}

    # Feed candles (OHLCV)
    try:
        for _, row in df.iterrows():
            engine.add_candle(
                open=float(row["Open"]),
                high=float(row["High"]),
                low=float(row["Low"]),
                close=float(row["Close"]),
                volume=float(row["Volume"]),
            )
        result = engine.get_result()
    except Exception as e:
        return {"_error": f"Engine: {str(e)[:100]}"}

    vp = result.volume_profile
    results = {
        "PROVP.POC": float(vp.poc) if vp and vp.poc else None,
        "PROVP.VAH": float(vp.vah) if vp and vp.vah else None,
        "PROVP.VAL": float(vp.val) if vp and vp.val else None,
    }

    # TPO ( jika tersedia )
    try:
        tpo = result.tpo_profile
        if tpo:
            results["PROVP.TPO_POC"] = float(tpo.poc) if tpo.poc else None
    except Exception:
        pass

    results = {k: v for k, v in results.items() if v is not None}
    results["_count"] = len(results)
    results["_source"] = f"pro-volume-profile — {tk}"
    return results
