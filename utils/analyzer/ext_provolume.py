"""Pro Volume Profile + TPO via pro-volume-profile v2.

WORKAROUND: library has type inconsistency bug — `price_bucket_engine.quantize`
mixes float (price from Candle) with Decimal (`_tick_size_inv`). Monkey-patch
`_tick_size_inv` to float after engine init.
"""
import numpy as np
import pandas as pd
from decimal import Decimal
import streamlit as st


def _find_candle_class():
    for mod_path, cls_name in [
        ("volume_profile.orchestrator", "Candle"),
        ("volume_profile.models.candle", "Candle"),
        ("volume_profile.models", "Candle"),
    ]:
        try:
            mod = __import__(mod_path, fromlist=[cls_name])
            cls = getattr(mod, cls_name, None)
            if cls is not None:
                return cls
        except ImportError:
            continue
    return None


def _patch_engine_for_float(engine):
    """WORKAROUND: library bug — convert _tick_size_inv & _tick_size to float."""
    patched = 0
    for attr_name in ["_bucket_engine", "_engine", "_profile_engine"]:
        sub = getattr(engine, attr_name, None)
        if sub is None:
            continue
        for sub_attr in ["_tick_size_inv", "_tick_size", "tick_size", "tick_size_inv"]:
            try:
                if hasattr(sub, sub_attr):
                    v = getattr(sub, sub_attr)
                    if isinstance(v, Decimal):
                        setattr(sub, sub_attr, float(v))
                        patched += 1
            except Exception:
                pass
    return patched


@st.cache_data(ttl=600, show_spinner=False)
def compute_provolume(tk):
    from utils.analyzer.ext_pineta import fetch_prices_simple
    df = fetch_prices_simple(tk)
    if df is None or df.empty or len(df) < 20:
        return {"_error": f"Data kurang: {tk}"}

    try:
        from volume_profile.config import VolumeProfileConfig, InstrumentConfig
        from volume_profile.orchestrator import VolumeProfileEngine
    except ImportError:
        return {"_error": "pip install pro-volume-profile"}

    Candle = _find_candle_class()
    if Candle is None:
        return {"_error": "Candle class tidak ditemukan"}

    # Try explicit InstrumentConfig with float tick_size
    engine = None
    cfg_error = None
    for cfg_attempt in [
        lambda: VolumeProfileConfig(
            instrument=InstrumentConfig(symbol=tk.replace(".JK", ""), tick_size=1.0),
            value_area_pct=0.7,
            auto_detect_tick_size=False,
        ),
        lambda: VolumeProfileConfig(value_area_pct=0.7, auto_detect_tick_size=True),
    ]:
        try:
            cfg = cfg_attempt()
            engine = VolumeProfileEngine(cfg)
            break
        except Exception as e:
            cfg_error = f"{type(e).__name__}: {str(e)[:80]}"
            continue

    if engine is None:
        return {"_error": f"Config: {cfg_error or 'unknown'}"}

    # WORKAROUND: monkey-patch _tick_size_inv to float
    patched = _patch_engine_for_float(engine)

    # Feed candles — all float
    fed_count = 0
    feed_error = None

    for idx, row in df.iterrows():
        ts = pd.Timestamp(idx)
        if ts.tz is not None:
            ts = ts.tz_localize(None)

        try:
            candle = Candle(
                timestamp=ts,
                open=float(row["Open"]),
                high=float(row["High"]),
                low=float(row["Low"]),
                close=float(row["Close"]),
                volume=float(row["Volume"]),
            )
            engine.process_candle(candle)
            fed_count += 1
        except Exception as e:
            feed_error = f"{type(e).__name__}: {str(e)[:120]}"
            break

    if fed_count == 0:
        return {"_error": f"process_candle gagal (patched={patched}): {feed_error or 'unknown'}"}

    # Get profile
    results = {"PROVP.Candles_Fed": fed_count, "PROVP.Patched_Attrs": patched}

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
