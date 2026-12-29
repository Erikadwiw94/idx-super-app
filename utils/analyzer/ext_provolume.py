"""Pro Volume Profile + TPO via pro-volume-profile (v2 API)."""
import numpy as np
import pandas as pd
import streamlit as st


def _find_candle_class():
    """Try multiple import paths for Candle class."""
    paths = [
        ("volume_profile.orchestrator", "Candle"),
        ("volume_profile.models.candle", "Candle"),
        ("volume_profile.models", "Candle"),
    ]
    for mod_path, cls_name in paths:
        try:
            mod = __import__(mod_path, fromlist=[cls_name])
            cls = getattr(mod, cls_name, None)
            if cls is not None:
                return cls
        except ImportError:
            continue
    return None


@st.cache_data(ttl=600, show_spinner=False)
def compute_provolume(tk):
    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 20:
        return {"_error": f"Data kurang: {tk}"}

    try:
        from volume_profile.config import VolumeProfileConfig
        from volume_profile.orchestrator import VolumeProfileEngine
    except ImportError:
        return {"_error": "pip install pro-volume-profile"}

    Candle = _find_candle_class()
    if Candle is None:
        return {"_error": "Candle class tidak ditemukan"}

    try:
        cfg = VolumeProfileConfig(value_area_pct=0.7, auto_detect_tick_size=True)
        engine = VolumeProfileEngine(cfg)
    except Exception as e:
        return {"_error": f"Config: {str(e)[:100]}"}

    # Feed candles — strip tz (yfinance returns tz-aware index)
    fed_count = 0
    feed_error = None

    for idx, row in df.iterrows():
        o = float(row["Open"])
        h = float(row["High"])
        l = float(row["Low"])
        c = float(row["Close"])
        v = float(row["Volume"])

        ts = pd.Timestamp(idx)
        # KEY FIX: strip tz — Candle/process_candle fails with tz-aware
        if ts.tz is not None:
            ts = ts.tz_localize(None)

        try:
            candle = Candle(timestamp=ts, open=o, high=h, low=l, close=c, volume=v)
            engine.process_candle(candle)
            fed_count += 1
        except Exception as e:
            feed_error = f"{type(e).__name__}: {str(e)[:100]}"
            break

    if fed_count == 0:
        return {"_error": f"process_candle gagal: {feed_error or 'unknown'}"}

    # Get profile
    results = {"PROVP.Candles_Fed": fed_count}

    try:
        profile = engine.get_profile()
        if profile is not None:
            def _get(obj, *keys):
                for k in keys:
                    if hasattr(obj, k):
                        v_ = getattr(obj, k)
                        if v_ is not None:
                            return v_
                    if isinstance(obj, dict) and k in obj:
                        v_ = obj[k]
                        if v_ is not None:
                            return v_
                return None

            for key, aliases in [
                ("POC", ["poc", "POC", "point_of_control", "poc_price"]),
                ("VAH", ["vah", "VAH", "value_area_high", "va_high"]),
                ("VAL", ["val", "VAL", "value_area_low", "va_low"]),
            ]:
                v_ = _get(profile, *aliases)
                if v_ is not None:
                    try:
                        results[f"PROVP.{key}"] = float(v_)
                    except Exception:
                        pass
    except Exception as e:
        results["PROVP.Profile_Error"] = str(e)[:80]

    # Diagnostic if no POC
    if "PROVP.POC" not in results:
        try:
            profile = engine.get_profile()
            if profile is not None:
                results["PROVP.Profile_Type"] = type(profile).__name__
                if hasattr(profile, "__dict__"):
                    keys = list(profile.__dict__.keys())[:15]
                    results["PROVP.Profile_Keys"] = ",".join(keys)[:100]
        except Exception:
            pass

    results["_count"] = len([k for k in results if not k.startswith("_")])
    results["_source"] = f"pro-volume-profile — {tk}"
    return results
