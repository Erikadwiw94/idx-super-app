"""Alert evaluator — cek setiap alert terhadap data terkini.

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import streamlit as st
import pandas as pd
import numpy as np


@st.cache_data(ttl=300, show_spinner=False)
def _get_quote_data(tk):
    """Ambil data terkini untuk evaluasi alert."""
    from utils.analyzer.ext_pineta import fetch_prices_simple
    tk_jk = tk if tk.endswith(".JK") else f"{tk}.JK"
    df = fetch_prices_simple(tk_jk)
    if df is None or df.empty or len(df) < 30:
        return None

    close = df["Close"].astype(float)
    last = float(close.iloc[-1])
    prev = float(close.iloc[-2]) if len(close) > 1 else last
    chg_pct = ((last - prev) / prev * 100) if prev else 0

    # RSI 14
    try:
        delta = close.diff()
        gain = delta.where(delta > 0, 0.0).rolling(14).mean()
        loss = -delta.where(delta < 0, 0.0).rolling(14).mean()
        rs = gain / loss.replace(0, np.nan)
        rsi = 100 - (100 / (1 + rs))
        rsi_val = float(rsi.iloc[-1]) if pd.notna(rsi.iloc[-1]) else None
    except Exception:
        rsi_val = None

    # PE (dari yfinance info)
    pe_val = None
    try:
        import yfinance as yf
        info = yf.Ticker(tk_jk).info or {}
        pe_val = info.get("trailingPE")
        if pe_val is None or pe_val == 0:
            pe_val = None
    except Exception:
        pass

    # Volume ratio
    vol = df["Volume"].astype(float)
    vol_ratio = None
    if len(vol) >= 20:
        avg20 = vol.rolling(20).mean().iloc[-1]
        vol_last = vol.iloc[-1]
        vol_ratio = float(vol_last / avg20) if avg20 > 0 else None

    return {
        "price": last,
        "change_pct": chg_pct,
        "rsi": rsi_val,
        "pe": pe_val,
        "volume_ratio": vol_ratio,
    }


@st.cache_data(ttl=300, show_spinner=False)
def _check_bandar_accum(tk):
    """Cek bandar signal untuk alert bandar_accumulation."""
    try:
        from utils.analyzer.ext_fzn_idx import compute_fzn_bandar_detect
        r = compute_fzn_bandar_detect(tk)
        if r and not r.get("_error"):
            return str(r.get("FZN.BANDAR.signal", "")).lower() == "accumulation"
    except Exception:
        pass
    return False


@st.cache_data(ttl=3600, show_spinner=False)
def _check_seasonality_good(tk):
    """Cek apakah bulan ini termasuk top 3 best month."""
    try:
        from utils.analyzer.seasonality import compute_seasonality
        r = compute_seasonality(tk + ".JK")
        if r.get("_error"):
            return False
        current_month_name = r.get("SEASON.Current_Month")
        current_month_ret = r.get("SEASON.Current_Month_Return", 0)

        # Cek apakah bulan ini avg return > 0 (positif)
        return current_month_ret > 0
    except Exception:
        return False


@st.cache_data(ttl=300, show_spinner=False)
def evaluate_alerts(alerts):
    """Evaluate semua alerts. Return list dengan status.

    Args:
        alerts: list of dict dari list_alerts(active_only=True)

    Returns:
        list of dict: {id, ticker, alert_type, alert_label, target_value,
                       current_value, triggered_now, was_triggered, status_icon}
    """
    if not alerts:
        return []

    # Group by ticker → satu fetch per ticker
    data_by_ticker = {}
    for a in alerts:
        tk = a["ticker"]
        if tk not in data_by_ticker:
            data_by_ticker[tk] = _get_quote_data(tk)

    results = []
    for a in alerts:
        tk = a["ticker"]
        data = data_by_ticker.get(tk)
        alert_type = a["alert_type"]
        target = a["value"]
        triggered_now = False
        current_val = None

        if data is None:
            current_val = None
        elif alert_type == "price_below":
            current_val = data["price"]
            triggered_now = current_val is not None and current_val < target
        elif alert_type == "price_above":
            current_val = data["price"]
            triggered_now = current_val is not None and current_val > target
        elif alert_type == "rsi_above":
            current_val = data["rsi"]
            triggered_now = current_val is not None and current_val > target
        elif alert_type == "rsi_below":
            current_val = data["rsi"]
            triggered_now = current_val is not None and current_val < target
        elif alert_type == "pe_below":
            current_val = data["pe"]
            triggered_now = current_val is not None and current_val < target
        elif alert_type == "change_pct_above":
            current_val = data["change_pct"]
            triggered_now = current_val is not None and current_val > target
        elif alert_type == "volume_ratio_above":
            current_val = data["volume_ratio"]
            triggered_now = current_val is not None and current_val > target
        elif alert_type == "bandar_accumulation":
            triggered_now = _check_bandar_accum(tk)
            current_val = "accumulation" if triggered_now else "not accumulation"
        elif alert_type == "seasonality_good":
            triggered_now = _check_seasonality_good(tk)
            current_val = "positive" if triggered_now else "negative"

        results.append({
            "id": a["id"],
            "ticker": tk,
            "alert_type": alert_type,
            "alert_label": a["alert_label"],
            "target_value": target,
            "current_value": current_val,
            "triggered_now": triggered_now,
            "was_triggered": a.get("triggered_at") is not None,
            "notes": a.get("notes", ""),
            "status_icon": "🔔 TRIGGERED" if triggered_now else "⏳ watching",
        })

    return results
