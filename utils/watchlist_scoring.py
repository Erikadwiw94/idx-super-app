"""Watchlist Scoring — composite score untuk semua ticker di watchlist.

Simplified scoring (bukan full compute_total_score) — cukup metrics kunci:
  - Technical 30% : RSI zone + MA alignment
  - Fundamental 20%: PE + PBV + ROE
  - Bandar 25%    : FZN bandar detect (signal=accumulation)
  - Seasonality 10%: current month avg return
  - RS 15%        : RS vs IHSG 3M

Dipakai dari: pages/100_All_In_One_Analyzer.py
"""
import numpy as np
import pandas as pd
import streamlit as st


def _score_technical(close_series):
    """Technical score 0-100: RSI zone + MA alignment."""
    score = 50
    if close_series is None or len(close_series) < 30:
        return 50, {}

    close = close_series.astype(float)
    last = float(close.iloc[-1])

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

    if rsi_val is not None:
        if 40 <= rsi_val <= 70:
            score += 20
        elif 30 <= rsi_val < 40:
            score += 10
        elif rsi_val > 70:
            score -= 15
        else:
            score += 5

    # MA alignment: price > SMA20 > SMA50 → uptrend
    try:
        sma20 = float(close.rolling(20).mean().iloc[-1])
        sma50 = float(close.rolling(50).mean().iloc[-1])
        if last > sma20 > sma50:
            score += 20
        elif last > sma20:
            score += 10
        elif last < sma20 < sma50:
            score -= 15
        elif last < sma20:
            score -= 5
    except Exception:
        sma20 = sma50 = None

    return max(0, min(100, score)), {
        "rsi": round(rsi_val, 1) if rsi_val else None,
        "ma_signal": (
            "uptrend" if (last > (sma20 or 0) > (sma50 or 0)) else
            "sideways" if (last > (sma20 or 0)) else
            "downtrend"
        ),
    }


def _score_fundamental(ticker):
    """Fundamental score 0-100: PE + PBV + ROE."""
    score = 50
    info = {}
    try:
        import yfinance as yf
        tk_jk = ticker if ticker.endswith(".JK") else f"{ticker}.JK"
        info = yf.Ticker(tk_jk).info or {}
    except Exception:
        return 50, {"pe": None, "pbv": None, "roe": None}

    pe = info.get("trailingPE")
    pbv = info.get("priceToBook")
    roe = info.get("returnOnEquity")

    if pe is not None and isinstance(pe, (int, float)) and pe > 0:
        if pe < 8:
            score += 20
        elif pe < 15:
            score += 10
        elif pe > 30:
            score -= 15

    if pbv is not None and isinstance(pbv, (int, float)) and pbv > 0:
        if pbv < 1:
            score += 15
        elif pbv < 2:
            score += 5
        elif pbv > 5:
            score -= 10

    if roe is not None and isinstance(roe, (int, float)):
        if roe > 0.20:
            score += 15
        elif roe > 0.10:
            score += 5
        elif roe < 0:
            score -= 10

    return max(0, min(100, score)), {
        "pe": round(pe, 2) if isinstance(pe, (int, float)) else None,
        "pbv": round(pbv, 2) if isinstance(pbv, (int, float)) else None,
        "roe_pct": round(roe * 100, 1) if isinstance(roe, (int, float)) else None,
    }


def _score_bandar(ticker):
    """Bandar score 0-100 dari FZN bandar detect."""
    try:
        from utils.analyzer.ext_fzn_idx import compute_fzn_bandar_detect
        r = compute_fzn_bandar_detect(ticker)
        if not r or r.get("_error"):
            return None, {"signal": None, "net_pct": None}

        signal = str(r.get("FZN.BANDAR.signal", "")).lower()
        net_pct = r.get("FZN.BANDAR.net_pct") or 0
        foreign_net = r.get("FZN.BANDAR.foreign_net_value") or 0

        score = 50
        if signal == "accumulation":
            score += 25
        elif signal == "distribution":
            score -= 25

        if net_pct >= 15:
            score += 20
        elif net_pct >= 5:
            score += 10
        elif net_pct <= -15:
            score -= 20
        elif net_pct <= -5:
            score -= 10

        if foreign_net > 0:
            score += 10
        elif foreign_net < 0:
            score -= 10

        return max(0, min(100, score)), {
            "signal": signal,
            "net_pct": round(net_pct, 2),
            "foreign_net_B": round(foreign_net / 1e9, 1) if foreign_net else 0,
        }
    except Exception:
        return None, {"signal": None, "net_pct": None}


def _score_seasonality(ticker):
    """Seasonality score 0-100: current month avg return."""
    try:
        from utils.analyzer.seasonality import compute_seasonality
        r = compute_seasonality(ticker + ".JK")
        if r.get("_error"):
            return 50, {"current_month_return": None}
        ret = r.get("SEASON.Current_Month_Return")
        if ret is None:
            return 50, {"current_month_return": None}
        if ret > 3:
            score = 80
        elif ret > 1:
            score = 65
        elif ret > 0:
            score = 55
        elif ret > -1:
            score = 45
        elif ret > -3:
            score = 35
        else:
            score = 20
        return score, {"current_month_return": round(ret, 2)}
    except Exception:
        return 50, {"current_month_return": None}


def _score_rs(ticker):
    """Relative Strength score 0-100: RS vs IHSG 3M."""
    try:
        from utils.analyzer.relative_strength import compute_relative_strength
        r = compute_relative_strength(ticker + ".JK")
        if r.get("_error"):
            return 50, {"rs_3m": None}
        rs3m = r.get("RS.3M.RS_%")
        if rs3m is None:
            return 50, {"rs_3m": None}
        if rs3m > 10:
            score = 90
        elif rs3m > 5:
            score = 75
        elif rs3m > 0:
            score = 60
        elif rs3m > -5:
            score = 45
        elif rs3m > -10:
            score = 30
        else:
            score = 15
        return score, {"rs_3m": round(rs3m, 2)}
    except Exception:
        return 50, {"rs_3m": None}


@st.cache_data(ttl=600, show_spinner=False)
def compute_watchlist_scores(watchlist_tickers):
    """Compute composite scores untuk semua ticker di watchlist.

    Args:
        watchlist_tickers: list ticker codes (dari watchlist.get_tickers())

    Returns:
        dict: {_rows: [...], _summary: {...}, _count}
    """
    if not watchlist_tickers:
        return {"_error": "Watchlist kosong", "_count": 0}

    from utils.analyzer.ext_pineta import fetch_prices_simple
    from utils.alerts import list_alerts
    from utils.alert_evaluator import evaluate_alerts

    # Ambil alert triggered status untuk highlight
    try:
        active_alerts = [a for a in list_alerts(active_only=True)]
        triggered_alerts = evaluate_alerts(active_alerts) if active_alerts else []
        triggered_tickers = {a["ticker"] for a in triggered_alerts if a["triggered_now"]}
    except Exception:
        triggered_tickers = set()

    rows = []
    for tk in watchlist_tickers:
        try:
            tk_jk = tk if tk.endswith(".JK") else f"{tk}.JK"
            df = fetch_prices_simple(tk_jk)
            if df is None or df.empty:
                rows.append({
                    "ticker": tk, "price": None, "score": None,
                    "error": "no data",
                    "tech_s": None, "fund_s": None, "bandar_s": None,
                    "season_s": None, "rs_s": None,
                })
                continue

            tech_s, tech_detail = _score_technical(df["Close"])
            fund_s, fund_detail = _score_fundamental(tk)
            bandar_s, bandar_detail = _score_bandar(tk)
            season_s, season_detail = _score_seasonality(tk)
            rs_s, rs_detail = _score_rs(tk)

            # Composite (weighted average, skip None)
            weights = {"tech": 0.30, "fund": 0.20, "bandar": 0.25,
                       "season": 0.10, "rs": 0.15}
            components = {
                "tech": tech_s, "fund": fund_s, "bandar": bandar_s,
                "season": season_s, "rs": rs_s,
            }
            available = {k: v for k, v in components.items() if v is not None}
            if available:
                total_weight = sum(weights[k] for k in available)
                composite = sum(
                    available[k] * weights[k] / total_weight
                    for k in available
                )
            else:
                composite = 50

            price = float(df["Close"].iloc[-1])
            rows.append({
                "ticker": tk,
                "price": round(price, 2),
                "score": round(composite, 1),
                "tech_s": round(tech_s, 0) if tech_s is not None else None,
                "fund_s": round(fund_s, 0) if fund_s is not None else None,
                "bandar_s": round(bandar_s, 0) if bandar_s is not None else None,
                "season_s": round(season_s, 0) if season_s is not None else None,
                "rs_s": round(rs_s, 0) if rs_s is not None else None,
                "rsi": tech_detail.get("rsi"),
                "ma_signal": tech_detail.get("ma_signal"),
                "pe": fund_detail.get("pe"),
                "pbv": fund_detail.get("pbv"),
                "roe_pct": fund_detail.get("roe_pct"),
                "bandar_signal": bandar_detail.get("signal"),
                "bandar_net_pct": bandar_detail.get("net_pct"),
                "season_ret": season_detail.get("current_month_return"),
                "rs_3m": rs_detail.get("rs_3m"),
                "alert_triggered": tk in triggered_tickers,
                "error": None,
            })
        except Exception as e:
            rows.append({
                "ticker": tk, "price": None, "score": None,
                "error": str(e)[:80],
                "tech_s": None, "fund_s": None, "bandar_s": None,
                "season_s": None, "rs_s": None,
            })

    # Sort by composite score (None last)
    rows.sort(key=lambda r: (r["score"] is None, -(r["score"] or 0)))

    # Summary
    valid = [r for r in rows if r["score"] is not None]
    summary = {
        "Total_Tickers": len(rows),
        "Valid_Scores": len(valid),
        "Avg_Score": round(np.mean([r["score"] for r in valid]), 1) if valid else 0,
        "Top_3": [r["ticker"] for r in valid[:3]],
        "Bottom_3": [r["ticker"] for r in valid[-3:]] if len(valid) >= 3 else [],
        "Alert_Triggered_Count": sum(1 for r in rows if r.get("alert_triggered")),
    }

    return {
        "_rows": rows,
        "_summary": summary,
        "_count": len(rows),
    }
